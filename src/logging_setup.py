import logging
import os
from logging.handlers import TimedRotatingFileHandler


def setup_logging(level_name: str = "INFO", log_path: str = "logs/hotel-assistant.log",
                  retention_days: int = 30) -> logging.Logger:
    level_name = level_name.upper()
    valid = {"DEBUG", "INFO", "WARN", "ERROR"}
    if level_name not in valid:
        raise ValueError(f"HA_LOG_LEVEL must be one of {valid}, got '{level_name}'")

    level = getattr(logging, level_name)

    log_dir = os.path.dirname(log_path)
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)

    root = logging.getLogger("hotel")
    root.setLevel(level)

    # Replace handlers to ensure params from the most recent call take effect
    for h in list(root.handlers):
        root.removeHandler(h)
        h.close()
    handler = TimedRotatingFileHandler(
        filename=log_path,
        when="midnight",
        interval=1,
        backupCount=retention_days,
        encoding="utf-8",
    )
    handler.setFormatter(logging.Formatter(
        fmt="%(asctime)s.%(msecs)03d  %(levelname)-5s  [%(module)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    ))
    root.addHandler(handler)

    return root
