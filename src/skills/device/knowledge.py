DEVICE_CAPABILITIES = {
    "light": {
        "actions": ["on", "off", "dim", "brighten", "set_color", "set_color_temp"],
        "colors": ["red", "orange", "green", "cyan", "blue", "purple", "yellow", "white"],
        "color_temps": ["warm", "cool"],
    },
    "ac": {
        "actions": ["on", "off", "set_temp", "set_mode", "set_fan_speed", "set_wind_dir"],
        "modes": ["auto", "manual"],
        "temp_range": (10, 30),
    },
    "curtain": {
        "actions": ["open", "close", "set_position"],
        "position_range": (0, 100),
    },
    "tv": {
        "actions": ["on", "off", "set_volume", "set_channel", "mute", "unmute"],
        "volume_range": (0, 100),
    },
    "fan": {
        "actions": ["on", "off", "set_speed", "set_mode"],
        "speeds": ["low", "mid", "high"],
        "modes": ["forward", "reverse", "oscillate", "natural", "sleep", "normal"],
    },
    "speaker": {
        "actions": ["on", "off", "screen_on", "screen_off", "set_speaker_vol",
                    "set_music_vol", "play", "pause", "stop", "prev", "next", "mute"],
    },
    "fan_light": {
        "actions": ["on", "off", "set_fan_gear", "set_fan_mode",
                    "light_on", "light_off", "set_brightness", "set_color_temp"],
        "fan_gears": (1, 6),
    },
    "projector": {
        "actions": ["up", "down"],
    },
}

SCENE_TRIGGERS = {
    "night_mode": {
        "keywords_zh": ["晚安", "我要睡了", "全关了", "把一切都关了", "睡觉", "睡了"],
        "keywords_en": ["good night", "goodnight", "sleep", "going to bed"],
        "keywords_yue": ["早唞", "我瞓覺啦", "我瞓先", "瞓覺"],
        "description": "关闭所有设备，营造入睡环境",
    },
    "all_on": {
        "keywords_zh": ["全开", "全开模式", "全部打开"],
        "keywords_en": ["all on", "turn everything on"],
        "description": "激活全开预设",
    },
    "all_off": {
        "keywords_zh": ["全关", "全关模式", "全部关掉"],
        "keywords_en": ["all off", "turn everything off"],
        "description": "激活全关预设",
    },
    "work_mode": {
        "keywords_zh": ["我要工作了", "工作模式"],
        "keywords_en": ["work mode", "working"],
        "description": "调整为适合工作的照明氛围",
    },
    "relax_mode": {
        "keywords_zh": ["我想放松", "放松模式"],
        "keywords_en": ["relax mode", "relax", "chill"],
        "description": "调整为轻松舒适的氛围",
    },
}

ROOM_MODE_TRIGGERS = {
    "do_not_disturb_on": {
        "keywords_zh": ["请勿打扰", "打开勿扰", "勿扰模式"],
        "keywords_en": ["do not disturb", "dnd on"],
    },
    "do_not_disturb_off": {
        "keywords_zh": ["关掉勿扰", "关闭勿扰", "取消勿扰"],
        "keywords_en": ["turn off dnd", "dnd off"],
    },
    "cleaning_on": {
        "keywords_zh": ["打扫房间", "客房清洁", "清洁服务"],
        "keywords_en": ["cleaning", "housekeeping", "clean room"],
    },
    "cleaning_off": {
        "keywords_zh": ["取消清扫", "不用打扫"],
        "keywords_en": ["cancel cleaning"],
    },
}
