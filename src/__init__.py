import logging
import sys


def setup_logging(level: int = logging.INFO) -> None:
    """Configure stdout logging for cron/script entry points."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        stream=sys.stdout,
        force=True,
    )
