from pathlib import Path

BASE_DIR=Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
DATABASE_URL = f"sqlite:///{BASE_DIR / 'photo-solver.db'}"

JWT_SECRET = "photo-solver-secret-change-me"
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_DAYS = 7

UPLOAD_DIR.mkdir(exist_ok=True)
