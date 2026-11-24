"""上海迪士尼配置"""

PARK_NAME = "上海迪士尼乐园"
PARK_CODE = "disneyland_sh"

# 园区区域
ZONES = [
    {
        "id": "mickey_avenue",
        "name": "米奇大街",
        "attractions": ["上海迪士尼乐团", "米奇妙游童话书"],
        "position": {"x": 0, "y": 0},
    },
    {
        "id": "gardens",
        "name": "奇想花园",
        "attractions": ["旋转木马", "小飞象", "漫威总部"],
        "position": {"x": 100, "y": 50},
    },
    {
        "id": "fantasyland",
        "name": "梦幻世界",
        "attractions": ["七个小矮人矿山车", "小飞侠", "晶彩奇航", "小熊维尼", "旋转疯蜜罐"],
        "position": {"x": 200, "y": 100},
    },
    {
        "id": "adventure",
        "name": "探险岛",
        "attractions": ["飞跃地平线", "雷鸣山漂流", "绳索挑战道"],
        "position": {"x": 300, "y": 50},
    },
    {
        "id": "treasure_cove",
        "name": "宝藏湾",
        "attractions": ["加勒比海盗", "探险家独木舟"],
        "position": {"x": 250, "y": -50},
    },
    {
        "id": "tomorrowland",
        "name": "明日世界",
        "attractions": ["创极速光轮", "巴斯光年", "喷气背包", "史迪奇"],
        "position": {"x": 50, "y": -100},
    },
    {
        "id": "toy_story",
        "name": "迪士尼·皮克斯玩具总动员",
        "attractions": ["抱抱龙冲天赛车", "弹簧狗", "胡迪牛仔嘉年华"],
        "position": {"x": -50, "y": -50},
    },
]

# 游乐设施详情
ATTRACTIONS = {
    "飞跃地平线": {
        "type": "flying_theater",
        "capacity": 1600,
        "duration": 5,
        "thrill_level": 3,
        "genie_plus": True,
        "individual_ll": True,
        "zone": "adventure",
    },
    "雷鸣山漂流": {
        "type": "water_ride",
        "capacity": 1400,
        "duration": 4,
        "thrill_level": 4,
        "genie_plus": True,
        "individual_ll": False,
        "zone": "adventure",
    },
    "七个小矮人矿山车": {
        "type": "coaster",
        "capacity": 1600,
        "duration": 3,
        "thrill_level": 3,
        "genie_plus": True,
        "individual_ll": True,
        "zone": "fantasyland",
    },
    "创极速光轮": {
        "type": "coaster",
        "capacity": 1200,
        "duration": 2,
        "thrill_level": 5,
        "genie_plus": True,
        "individual_ll": True,
        "zone": "tomorrowland",
    },
    "加勒比海盗": {
        "type": "dark_ride",
        "capacity": 2400,
        "duration": 8,
        "thrill_level": 2,
        "genie_plus": True,
        "individual_ll": False,
        "zone": "treasure_cove",
    },
    "小飞侠": {
        "type": "dark_ride",
        "capacity": 1000,
        "duration": 3,
        "thrill_level": 1,
        "genie_plus": True,
        "individual_ll": False,
        "zone": "fantasyland",
    },
    "巴斯光年": {
        "type": "shooter",
        "capacity": 1200,
        "duration": 4,
        "thrill_level": 1,
        "genie_plus": True,
        "individual_ll": False,
        "zone": "tomorrowland",
    },
    "抱抱龙冲天赛车": {
        "type": "thrill",
        "capacity": 600,
        "duration": 2,
        "thrill_level": 5,
        "genie_plus": True,
        "individual_ll": False,
        "zone": "toy_story",
    },
    "旋转木马": {
        "type": "carousel",
        "capacity": 800,
        "duration": 2,
        "thrill_level": 1,
        "genie_plus": False,
        "individual_ll": False,
        "zone": "gardens",
    },
    "晶彩奇航": {
        "type": "water_ride",
        "capacity": 1200,
        "duration": 10,
        "thrill_level": 1,
        "genie_plus": True,
        "individual_ll": False,
        "zone": "fantasyland",
    },
}

# 表演项目
SHOWS = {
    "花车巡游": {
        "duration": 30,
        "route_length": 1200,
        "schedule": ["12:15", "15:45"],
        "zones": ["mickey_avenue", "gardens", "fantasyland"],
    },
    "烟花秀": {
        "duration": 20,
        "capacity": 50000,
        "schedule": ["20:00"],
        "zone": "gardens",
    },
    "米奇妙游童话书": {
        "duration": 28,
        "capacity": 1200,
        "schedule": ["10:00", "11:15", "12:30", "13:45", "15:00", "16:15"],
        "zone": "mickey_avenue",
    },
}

# 运营规则
OPERATION_RULES = {
    "open_time": "08:30",
    "close_time": "21:30",
    "max_capacity": 60000,
    "genie_plus_enabled": True,
    "individual_lightning_lane": True,
    "early_entry": True,
    "early_entry_time": "07:30",
    "early_entry_zones": ["fantasyland", "tomorrowland"],
}

# 连接关系（区域间步行时间，分钟）
ZONE_CONNECTIONS = [
    ("mickey_avenue", "gardens", 2),
    ("mickey_avenue", "tomorrowland", 4),
    ("mickey_avenue", "toy_story", 5),
    ("gardens", "fantasyland", 3),
    ("gardens", "adventure", 4),
    ("fantasyland", "adventure", 3),
    ("fantasyland", "treasure_cove", 4),
    ("adventure", "treasure_cove", 3),
    ("tomorrowland", "toy_story", 4),
]
