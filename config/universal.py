"""北京环球影城配置"""

PARK_NAME = "北京环球影城"
PARK_CODE = "universal_bj"

# 园区区域
ZONES = [
    {
        "id": "hollywood",
        "name": "好莱坞",
        " attractions": ["灯光摄像开拍", "环球辉煌剧院"],
        "position": {"x": 0, "y": 0},
    },
    {
        "id": "transformers",
        "name": "变形金刚基地",
        "attractions": ["火种源争夺战", "霸天虎过山车", "大黄蜂回旋机"],
        "position": {"x": 200, "y": 100},
    },
    {
        "id": "kungfu",
        "name": "功夫熊猫盖世之地",
        "attractions": ["神龙大侠之旅", "灯影传奇", "炫转武侠"],
        "position": {"x": 400, "y": 150},
    },
    {
        "id": "harry_potter",
        "name": "哈利波特的魔法世界",
        "attractions": ["禁忌之旅", "鹰马飞行", "奥利凡德"],
        "position": {"x": 600, "y": 50},
    },
    {
        "id": "jurassic",
        "name": "侏罗纪世界努布拉岛",
        "attractions": ["侏罗纪世界大冒险", "飞跃侏罗纪", "奇遇迅猛龙"],
        "position": {"x": 400, "y": -100},
    },
    {
        "id": "minion",
        "name": "小黄人乐园",
        "attractions": ["小黄人闹翻天", "萌转过山车", "超萌漩漩涡"],
        "position": {"x": 200, "y": -150},
    },
    {
        "id": "future",
        "name": "未来水世界",
        "attractions": ["未来水世界表演"],
        "position": {"x": 100, "y": -50},
    },
]

# 游乐设施详情
ATTRACTIONS = {
    "火种源争夺战": {
        "type": "dark_ride",
        "capacity": 1200,
        "duration": 5,
        "thrill_level": 4,
        "express_pass": True,
        "zone": "transformers",
    },
    "霸天虎过山车": {
        "type": "coaster",
        "capacity": 1600,
        "duration": 3,
        "thrill_level": 5,
        "express_pass": True,
        "zone": "transformers",
    },
    "大黄蜂回旋机": {
        "type": "spinner",
        "capacity": 600,
        "duration": 2,
        "thrill_level": 2,
        "express_pass": False,
        "zone": "transformers",
    },
    "禁忌之旅": {
        "type": "dark_ride",
        "capacity": 1800,
        "duration": 5,
        "thrill_level": 4,
        "express_pass": True,
        "zone": "harry_potter",
    },
    "鹰马飞行": {
        "type": "coaster",
        "capacity": 800,
        "duration": 2,
        "thrill_level": 3,
        "express_pass": True,
        "zone": "harry_potter",
    },
    "侏罗纪世界大冒险": {
        "type": "dark_ride",
        "capacity": 1400,
        "duration": 4,
        "thrill_level": 3,
        "express_pass": True,
        "zone": "jurassic",
    },
    "飞跃侏罗纪": {
        "type": "coaster",
        "capacity": 1000,
        "duration": 3,
        "thrill_level": 4,
        "express_pass": True,
        "zone": "jurassic",
    },
    "小黄人闹翻天": {
        "type": "theater",
        "capacity": 2000,
        "duration": 15,
        "thrill_level": 1,
        "express_pass": True,
        "zone": "minion",
    },
    "萌转过山车": {
        "type": "coaster",
        "capacity": 800,
        "duration": 2,
        "thrill_level": 2,
        "express_pass": False,
        "zone": "minion",
    },
    "神龙大侠之旅": {
        "type": "water_ride",
        "capacity": 1200,
        "duration": 5,
        "thrill_level": 2,
        "express_pass": True,
        "zone": "kungfu",
    },
}

# 表演项目
SHOWS = {
    "未来水世界表演": {
        "duration": 20,
        "capacity": 3000,
        "schedule": ["11:00", "13:00", "15:00", "17:00"],
        "zone": "future",
    },
    "环球辉煌剧院": {
        "duration": 30,
        "capacity": 1500,
        "schedule": ["12:00", "14:00", "16:00", "18:00"],
        "zone": "hollywood",
    },
}

# 运营规则
OPERATION_RULES = {
    "open_time": "09:00",
    "close_time": "21:00",
    "max_capacity": 40000,
    "express_pass_types": ["单程", "3项", "5项", "全项"],
    "early_entry": True,
    "early_entry_time": "08:00",
    "early_entry_zones": ["harry_potter", "minion"],
}

# 连接关系（区域间步行时间，分钟）
ZONE_CONNECTIONS = [
    ("hollywood", "transformers", 3),
    ("hollywood", "future", 5),
    ("hollywood", "minion", 4),
    ("transformers", "kungfu", 4),
    ("transformers", "jurassic", 6),
    ("kungfu", "harry_potter", 5),
    ("kungfu", "jurassic", 3),
    ("jurassic", "minion", 4),
    ("minion", "future", 3),
]
