import collections
import logging

from src.config import settings

logger = logging.getLogger("hotel.loop_detector")


class LoopDetector:
    def __init__(self, window_size=None):
        if window_size is None:
            window_size = settings.loop_window_size
        self._window = collections.deque(maxlen=window_size)

    def check(self, tool_call_signature: str) -> bool:
        self._window.append(tool_call_signature)
        recent = list(self._window)
        for sig in set(recent):
            if recent.count(sig) >= 3:
                logger.warning("loop_detected | signature=%s | count=%d | window_size=%d",
                              sig, recent.count(sig), len(self._window))
                return True
        return False

    def reset(self):
        self._window.clear()
