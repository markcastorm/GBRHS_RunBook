# logger_setup.py
# Logging configuration with timestamped folders

import os
import logging
from datetime import datetime
import config


def setup_logging():
    """Set up logging with both console and file handlers."""

    os.makedirs(config.LOG_DIR, exist_ok=True)

    log_filename = config.LOG_FILE_PATTERN.format(timestamp=config.RUN_TIMESTAMP)
    log_file_path = os.path.join(config.LOG_DIR, log_filename)

    logger = logging.getLogger()
    logger.setLevel(getattr(logging, config.LOG_LEVEL))

    logger.handlers = []

    formatter = logging.Formatter(
        config.LOG_FORMAT,
        datefmt=config.LOG_DATE_FORMAT
    )

    if config.LOG_TO_CONSOLE:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(getattr(logging, config.LOG_LEVEL))
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    if config.LOG_TO_FILE:
        file_handler = logging.FileHandler(log_file_path, encoding='utf-8')
        file_handler.setLevel(getattr(logging, config.LOG_LEVEL))
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    logging.getLogger('selenium').setLevel(logging.WARNING)
    logging.getLogger('selenium.webdriver').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('urllib3.connectionpool').setLevel(logging.WARNING)

    logger.info("=" * 60)
    logger.info("Logging initialized")
    logger.info(f"Log file: {log_file_path}")
    logger.info(f"Log level: {config.LOG_LEVEL}")
    logger.info(f"Run timestamp: {config.RUN_TIMESTAMP}")
    logger.info("=" * 60)

    return logger
