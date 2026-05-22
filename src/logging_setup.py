import logging
import os
from logging.handlers import TimedRotatingFileHandler


def setup_logging() -> logging.Logger:
    level_name = os.getenv("HA_LOG_LEVEL", "INFO").upper()
    valid = {"DEBUG", "INFO", "WARN", "ERROR"}
    if level_name not in valid:
        raise ValueError(f"HA_LOG_LEVEL must be one of {valid}, got '{level_name}'")

    level = getattr(logging, level_name)

    os.makedirs("logs", exist_ok=True)

    root = logging.getLogger("hotel")
    root.setLevel(level)

    if not root.handlers:
        handler = TimedRotatingFileHandler(
            filename="logs/hotel-assistant.log",
            when="midnight",
            interval=1,
            backupCount=30,
            encoding="utf-8",
        )
        handler.setFormatter(logging.Formatter(
            fmt="%(asctime)s.%(msecs)03d  %(levelname)-5s  [%(module)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        ))
        root.addHandler(handler)

    return root
