import os
import pytest
from src.logging_setup import setup_logging


def test_setup_logging_creates_logger():
    logger = setup_logging()
    assert logger.name == "hotel"
    assert logger.level == 20  # INFO


def test_setup_logging_respects_env_level():
    os.environ["HA_LOG_LEVEL"] = "DEBUG"
    logger = setup_logging()
    assert logger.level == 10  # DEBUG
    del os.environ["HA_LOG_LEVEL"]


def test_setup_logging_rejects_invalid_level():
    os.environ["HA_LOG_LEVEL"] = "VERBOSE"
    with pytest.raises(ValueError, match="HA_LOG_LEVEL"):
        setup_logging()
    del os.environ["HA_LOG_LEVEL"]


def test_setup_logging_adds_handler():
    logger = setup_logging()
    assert len(logger.handlers) > 0
    from logging.handlers import TimedRotatingFileHandler
    assert isinstance(logger.handlers[0], TimedRotatingFileHandler)


def test_setup_logging_warn_level():
    os.environ["HA_LOG_LEVEL"] = "WARN"
    logger = setup_logging()
    assert logger.level == 30  # WARN
    del os.environ["HA_LOG_LEVEL"]


def test_setup_logging_error_level():
    os.environ["HA_LOG_LEVEL"] = "ERROR"
    logger = setup_logging()
    assert logger.level == 40  # ERROR
    del os.environ["HA_LOG_LEVEL"]
