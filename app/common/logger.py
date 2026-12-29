import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ],
)

# Windows 控制台默认 GBK，日志里出现 ² / emoji 等字符会报 UnicodeEncodeError；统一改为 UTF-8 并容错
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

logger = logging.getLogger("photo-solver")


def setup_logging(level: str = "INFO") -> None:
    logging.getLogger().setLevel(
        getattr(logging, level.upper(), logging.INFO)
    )
