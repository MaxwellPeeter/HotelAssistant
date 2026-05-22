import os
import pytest
from src.logging_setup import setup_logging


def test_setup_logging_creates_logger():
    logger = setup_logging()
    assert logger.name == "hotel"
    assert logger.level == 20


def test_setup_logging_respects_params():
    logger = setup_logging(level_name="DEBUG", log_path="logs/test.log", retention_days=7)
    assert logger.level == 10
    handler = logger.handlers[0]
    from logging.handlers import TimedRotatingFileHandler
    assert isinstance(handler, TimedRotatingFileHandler)
    assert handler.backupCount == 7


def test_setup_logging_rejects_invalid_level():
    with pytest.raises(ValueError, match="HA_LOG_LEVEL"):
        setup_logging(level_name="VERBOSE")


def test_setup_logging_warn_level():
    logger = setup_logging(level_name="WARN")
    assert logger.level == 30


def test_setup_logging_error_level():
    logger = setup_logging(level_name="ERROR")
    assert logger.level == 40


def test_setup_logging_adds_handler():
    logger = setup_logging()
    assert len(logger.handlers) > 0
    from logging.handlers import TimedRotatingFileHandler
    assert isinstance(logger.handlers[0], TimedRotatingFileHandler)
