SAFETY_DENY_LIST: list[tuple[str, str]] = [
    (r"unlock.*door|开门|开锁|unlock", "不支持安全相关操作"),
    (r"blink|strobe|flash|闪烁|频闪", "不支持危险设备操作"),
    (r"play.*music|播放.*歌|connect.*bluetooth|蓝牙", "不支持该功能"),
    (r"other.*room|other.*floor|隔壁|整层|全楼|外面", "只能控制当前房间设备"),
    (r"monitor|camera|监控|门锁|lock.*door", "不支持安全相关操作"),
]

DEVICE_PARAM_BOUNDS: dict[str, dict[str, tuple[int | float, int | float]]] = {
    "ac": {"temperature": (10, 30)},
    "light": {"brightness": (0, 100)},
    "curtain": {"open": (0, 100)},
    "tv": {"volume": (0, 100)},
    "fan": {},
    "speaker": {"volume": (0, 100)},
    "fan_light": {"fan_gear": (1, 6), "brightness": (0, 100)},
    "projector": {},
}
