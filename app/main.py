import os
import sys

# 直接运行 `python app/main.py` 或在 PyCharm 中右键运行 main.py 时，
# 保证项目根目录在 sys.path 中，才能 `import app.xxx`
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import auth, chat, oss
from app.common.logger import setup_logging
from app.config import UPLOAD_DIR
from app.models.database import Base, engine
from app.models import user, message, favorite

# 初始化日志配置
setup_logging()

# 自动创建数据库表
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Personal Chief API",
    description="拍照识题 Agent API",
    version="0.1.0"
)

# 1. 配置跨域资源共享
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "*",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. 挂载 API 路由
# auth.py 内部前缀：/auth
# chat.py 内部前缀：/chat
# oss.py 内部前缀：/oss
app.include_router(auth.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(oss.router, prefix="/api/v1")

# 3. 挂载上传文件目录（与 oss.py 的本地回退保存目录保持一致）
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

# 4. 挂载前端静态资源
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


# 5. 前端 SPA fallback
@app.get("/{path:path}", include_in_schema=False)
async def serve_frontend(path: str):
    # API、上传文件、静态资源路径不进入前端 fallback
    if (
        path.startswith("api/")
        or path.startswith("uploads/")
        or path.startswith("static/")
        or path.startswith("docs")
        or path.startswith("openapi.json")
    ):
        return JSONResponse({"detail": "Not Found"}, status_code=404)

    file_path = os.path.join(static_dir, path)
    if os.path.isfile(file_path):
        return FileResponse(file_path)

    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)

    return {"message": "拍照识题 Agent API 已启动", "status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
    )
