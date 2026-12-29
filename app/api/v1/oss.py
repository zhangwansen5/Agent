import os
import uuid
from datetime import timedelta
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Query

import alibabacloud_oss_v2 as oss

router = APIRouter(prefix="/oss", tags=["OSS"])

# 从环境变量读取 OSS 配置
OSS_ACCESS_KEY_ID = os.getenv("OSS_ACCESS_KEY_ID")
OSS_ACCESS_KEY_SECRET = os.getenv("OSS_ACCESS_KEY_SECRET")
OSS_BUCKET = os.getenv("OSS_BUCKET")
OSS_ENDPOINT = os.getenv("OSS_ENDPOINT")
OSS_REGION = os.getenv("OSS_REGION", "cn-beijing")

if not all([
    OSS_ACCESS_KEY_ID,
    OSS_ACCESS_KEY_SECRET,
    OSS_BUCKET,
    OSS_ENDPOINT,
]):
    raise RuntimeError(
        "缺少 OSS 环境变量："
        "OSS_ACCESS_KEY_ID、OSS_ACCESS_KEY_SECRET、OSS_BUCKET、OSS_ENDPOINT"
    )

# 初始化 OSS 客户端
credentials_provider = oss.credentials.EnvironmentVariableCredentialsProvider()

cfg = oss.config.load_default()
cfg.credentials_provider = credentials_provider
cfg.region = OSS_REGION
cfg.endpoint = OSS_ENDPOINT

client = oss.Client(cfg)


def build_object_key(filename: str) -> str:
    """生成 OSS 对象键，避免文件名重复和中文路径问题。"""
    ext = os.path.splitext(filename)[1].lower()
    return f"uploads/{uuid.uuid4().hex}{ext}"


def build_access_url(object_key: str) -> str:
    """生成可访问的 OSS URL。"""
    endpoint = OSS_ENDPOINT.rstrip("/")
    return f"https://{OSS_BUCKET}.{endpoint}/{quote(object_key)}"


@router.get("/presign")
def get_presigned_upload_url(
    filename: str = Query(..., description="原始文件名")
):
    """
    生成前端直传 OSS 的 PUT 预签名地址。
    """
    object_key = build_object_key(filename)

    try:
        result = client.presign(
            oss.PutObjectRequest(
                bucket=OSS_BUCKET,
                key=object_key,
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
        "accessUrl": build_access_url(object_key),
        "objectKey": object_key,
        "expiresIn": 3600,
    }
