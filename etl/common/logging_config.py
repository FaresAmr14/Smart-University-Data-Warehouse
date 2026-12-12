import logging
from pathlib import Path
from datetime import datetime

from etl.common.config import BASE_DIR


# ============================================================
# LOGGING CONFIGURATION
# ============================================================

LOG_DIR = BASE_DIR / "logs"


def get_logger(name="SmartUniversityDW"):
    """
    Create or retrieve a centralized ETL logger.

    Logs are written to a daily rotating-by-name file.
    """

    LOG_DIR.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    logger.propagate = False

    timestamp = datetime.now().strftime("%Y%m%d")

    log_file = LOG_DIR / f"etl_{timestamp}.log"

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    file_handler = logging.FileHandler(
        log_file,
        encoding="utf-8"
    )

    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


def log_pipeline_start(logger, pipeline_name, batch_id=None):
    logger.info(
        "PIPELINE STARTED | Pipeline=%s | BatchID=%s",
        pipeline_name,
        batch_id
    )


def log_pipeline_success(logger, pipeline_name, batch_id=None):
    logger.info(
        "PIPELINE COMPLETED | Pipeline=%s | BatchID=%s",
        pipeline_name,
        batch_id
    )


def log_pipeline_failure(logger, pipeline_name, error, batch_id=None):
    logger.exception(
        "PIPELINE FAILED | Pipeline=%s | BatchID=%s | Error=%s",
        pipeline_name,
        batch_id,
        error
    )
