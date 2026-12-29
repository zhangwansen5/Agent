import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
APP_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# 加载 .env（优先项目根目录，其次 app 目录）；未安装 python-dotenv 时忽略
try:
    from dotenv import load_dotenv

    for _env_file in (BASE_DIR / ".env", APP_DIR / ".env"):
        if _env_file.exists():
            load_dotenv(_env_file, override=False)
except ImportError:  # pragma: no cover
    pass

DATABASE_URL = f"sqlite:///{BASE_DIR / 'photo-solver.db'}"

JWT_SECRET = os.getenv("JWT_SECRET", "photo-solver-secret-change-me")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_DAYS = int(os.getenv("JWT_EXPIRE_DAYS", "7"))

# ---------- 大模型配置（不配置时后端自动降级为本地规则演示） ----------
# 支持三种方式（任选其一）：
#   1) DASHSCOPE_API_KEY  + 可选 DASHSCOPE_BASE_URL / LLM_MODEL / VISION_MODEL（默认 qwen-plus / qwen-vl-max）
#   2) DEEPSEEK_API_KEY   + 可选 LLM_MODEL（默认 deepseek-chat）
#   3) OPENAI_API_KEY     + 可选 OPENAI_BASE_URL / LLM_MODEL（默认 gpt-4o-mini）
#   4) 通用：LLM_API_KEY + LLM_BASE_URL + LLM_MODEL
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "").strip()
DASHSCOPE_BASE_URL = os.getenv(
    "DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"
).strip()
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "").strip()
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1").strip()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "").strip()
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "").strip()
VISION_MODEL = os.getenv("VISION_MODEL", "").strip()
