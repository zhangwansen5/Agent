import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ],
)

logger = logging.getLogger("photo-solver")


def setup_logging(level: str = "INFO") -> None:
    logging.getLogger().setLevel(
        getattr(logging, level.upper(), logging.INFO)
    )
