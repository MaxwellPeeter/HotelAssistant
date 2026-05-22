import collections


class LoopDetector:
    def __init__(self, window_size: int = 5):
        self._window = collections.deque(maxlen=window_size)

    def check(self, tool_call_signature: str) -> bool:
        self._window.append(tool_call_signature)
        recent = list(self._window)
        for sig in set(recent):
            if recent.count(sig) >= 3:
                return True
        return False

    def reset(self):
        self._window.clear()
