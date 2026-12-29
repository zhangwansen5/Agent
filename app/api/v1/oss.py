import hashlib
import hmac
import os
import time
from datetime import timedelta
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.config import JWT_SECRET, UPLOAD_DIR
from app.deps import get_current_user

router = APIRouter(prefix="/oss", tags=["OSS"])

# 从环境变量读取 OSS 配置（未配置时使用本地 /uploads 直传回退，保证项目可以本地直接运行）
OSS_ACCESS_KEY_ID = os.getenv("OSS_ACCESS_KEY_ID", "").strip()
OSS_ACCESS_KEY_SECRET = os.getenv("OSS_ACCESS_KEY_SECRET", "").strip()
OSS_BUCKET = os.getenv("OSS_BUCKET", "").strip()
OSS_ENDPOINT = os.getenv("OSS_ENDPOINT", "").strip()
OSS_REGION = os.getenv("OSS_REGION", "cn-beijing").strip()
OSS_ENABLED = all(
    [OSS_ACCESS_KEY_ID, OSS_ACCESS_KEY_SECRET, OSS_BUCKET, OSS_ENDPOINT]
)

CONTENT_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".bmp": "image/bmp",
}

MAX_UPLOAD_BYTES = 10 * 1024 * 1024

_client = None
if OSS_ENABLED:
    import alibabacloud_oss_v2 as oss

    _credentials_provider = oss.credentials.StaticCredentialsProvider(
        OSS_ACCESS_KEY_ID, OSS_ACCESS_KEY_SECRET
    )
    _cfg = oss.config.load_default()
    _cfg.credentials_provider = _credentials_provider
    _cfg.region = OSS_REGION
    _cfg.endpoint = OSS_ENDPOINT
    _client = oss.Client(_cfg)


def _content_type_for(key: str) -> str:
    ext = os.path.splitext(key)[1].lower()
    return CONTENT_TYPES.get(ext, "application/octet-stream")


def _normalize_object_key(filename: str) -> str:
    """把前端传入的 filename 规整为安全的 OSS / 本地对象键。"""
    key = (filename or "").replace("\\", "/").strip().lstrip("/")
    parts = [p for p in key.split("/") if p not in ("", ".", "..")]
    key = "/".join(parts)
    if not key:
        key = f"photo-solver/{int(time.time())}.png"
    elif not key.startswith("photo-solver/"):
        key = f"photo-solver/{key}"
    return key


def _build_access_url(object_key: str) -> str:
    endpoint = OSS_ENDPOINT.rstrip("/")
    if endpoint.startswith("http://") or endpoint.startswith("https://"):
        scheme, host = endpoint.split("://", 1)
        return f"{scheme}://{OSS_BUCKET}.{host}/{quote(object_key)}"
    return f"https://{OSS_BUCKET}.{endpoint}/{quote(object_key)}"


# ---------- 本地回退上传的签名 token（浏览器直传 PUT 时不会带 JWT） ----------
def _make_upload_token(object_key: str, expires_in: int = 3600) -> str:
    exp = int(time.time()) + expires_in
    msg = f"{object_key}:{exp}".encode("utf-8")
    sig = hmac.new(JWT_SECRET.encode("utf-8"), msg, hashlib.sha256).hexdigest()
    return f"{exp}.{sig}"


def _verify_upload_token(object_key: str, token: str) -> bool:
    try:
        exp_str, sig = token.split(".", 1)
        exp = int(exp_str)
    except (ValueError, AttributeError):
        return False
    if exp < int(time.time()):
        return False
    expected = hmac.new(
        JWT_SECRET.encode("utf-8"),
        f"{object_key}:{exp}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, sig)


@router.get("/presign")
def get_presigned_upload_url(
    filename: str = Query(..., description="原始文件名（含 photo-solver/ 前缀）"),
    user=Depends(get_current_user),
):
    """生成前端直传上传地址：配置了 OSS 走 OSS 预签名，否则走本地 /uploads 回退。"""
    object_key = _normalize_object_key(filename)
    content_type = _content_type_for(object_key)

    if OSS_ENABLED and _client is not None:
        try:
            result = _client.presign(
                oss.PutObjectRequest(
                    bucket=OSS_BUCKET,
                    key=object_key,
                    content_type=content_type,
                ),
                expires=timedelta(seconds=3600),
            )
        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail=f"生成 OSS 预签名地址失败：{exc}",
            )
        return {
            "uploadUrl": result.url,
            "contentType": content_type,
            "accessUrl": _build_access_url(object_key),
            "objectKey": object_key,
            "expiresIn": 3600,
        }

    # 本地回退：PUT /api/v1/oss/upload?key=...&token=...，文件保存在 uploads/ 下
    token = _make_upload_token(object_key)
    upload_url = (
        f"/api/v1/oss/upload?key={quote(object_key, safe='')}"
        f"&token={quote(token, safe='')}"
    )
    return {
        "uploadUrl": upload_url,
        "contentType": content_type,
        "accessUrl": f"/uploads/{quote(object_key, safe='/')}",
        "objectKey": object_key,
        "expiresIn": 3600,
    }


@router.put("/upload")
async def local_upload(
    request: Request,
    key: str = Query(...),
    token: str = Query(...),
):
    """本地回退上传接口：前端拿到 presign 后直接 PUT 到这里。"""
    if OSS_ENABLED:
        raise HTTPException(status_code=404, detail="Not Found")
    if not _verify_upload_token(key, token):
        raise HTTPException(status_code=403, detail="上传地址无效或已过期")

    object_key = _normalize_object_key(key)
    body = await request.body()
    if not body:
        raise HTTPException(status_code=400, detail="上传内容为空")
    if len(body) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="图片大小不能超过 10MB")

    target = (UPLOAD_DIR / object_key).resolve()
    if UPLOAD_DIR.resolve() not in target.parents:
        raise HTTPException(status_code=400, detail="非法文件名")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(body)
    return {"ok": True, "key": object_key}
