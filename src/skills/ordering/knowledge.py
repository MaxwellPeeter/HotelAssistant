MENU_EXPRESS = {
    "hainanese_chicken_rice": {"name_zh": "海南鸡饭", "name_en": "Hainanese Chicken Rice", "category": "本地美食/Local"},
    "singapore_laksa": {"name_zh": "新加坡叻沙", "name_en": "Singapore Laksa", "category": "本地美食/Local"},
    "beef_hor_fun": {"name_zh": "干炒河粉", "name_en": "Beef Hor Fun", "category": "本地美食/Local"},
    "satay_12": {"name_zh": "沙爹（12串）", "name_en": "Satay (12 skewers)", "category": "本地美食/Local"},
    "caesar_salad": {"name_zh": "经典凯撒沙拉", "name_en": "Classic Caesar Salad", "category": "沙拉/Salad"},
    "cheese_burger": {"name_zh": "芝士牛肉堡", "name_en": "Cheese Burger", "category": "汉堡/Burger"},
    "club_sandwich": {"name_zh": "会所三明治", "name_en": "Club Sandwich", "category": "三明治/Sandwich"},
    "chicken_biryani": {"name_zh": "鸡肉香料饭", "name_en": "Chicken Biryani", "category": "主食/Mains"},
    "mini_beef_burger": {"name_zh": "迷你牛肉堡", "name_en": "Mini Beef Burger", "category": "儿童餐/Kids"},
    "mango_cheesecake": {"name_zh": "芒果芝士蛋糕", "name_en": "Mango Cheesecake", "category": "甜品/Dessert"},
    "ondeh_ondeh": {"name_zh": "椰糖糕", "name_en": "Ondeh Ondeh", "category": "甜品/Dessert"},
    "truffle_fries": {"name_zh": "松露薯条", "name_en": "Truffle Fries", "category": "小食/Snacks"},
}

MENU_BEVERAGE = {
    "fresh_orange_juice": {"name_zh": "鲜榨橙汁", "name_en": "Fresh Orange Juice"},
    "fresh_grapefruit_juice": {"name_zh": "鲜榨西柚汁", "name_en": "Fresh Grapefruit Juice"},
    "novotel_iced_tea": {"name_zh": "诺沃特调冰茶", "name_en": "Novotel Iced Tea"},
    "espresso_martini": {"name_zh": "浓缩咖啡马天尼", "name_en": "Espresso Martini"},
    "french_75": {"name_zh": "法式75", "name_en": "French 75"},
    "glenfiddich_12": {"name_zh": "格兰菲迪12年", "name_en": "Glenfiddich 12 Year"},
    "italian_mineral": {"name_zh": "意大利矿泉水", "name_en": "Italian Mineral Water"},
    "taittinger": {"name_zh": "泰亭哲干型香槟", "name_en": "Taittinger Brut"},
    "monkey_47": {"name_zh": "猴子47琴酒", "name_en": "Monkey 47 Gin"},
    "hennessy_vsop": {"name_zh": "轩尼诗VSOP", "name_en": "Hennessy VSOP"},
    "english_breakfast_tea": {"name_zh": "英式早餐茶", "name_en": "English Breakfast Tea"},
    "cappuccino": {"name_zh": "卡布奇诺", "name_en": "Cappuccino"},
}

BREAKFAST_SETS = {
    "continental": {
        "name_zh": "欧式早餐", "name_en": "Continental Breakfast", "price": "SGD 28",
        "options": [
            {"step": "cereal", "label_zh": "谷物碗", "label_en": "Cereal Bowl",
             "choices": ["什锦早餐/Muesli", "玉米片/Corn Flakes", "可可脆片/Cocoa Crispies", "全麸麦片/All Bran", "Special K"]},
            {"step": "milk", "label_zh": "牛奶", "label_en": "Milk",
             "choices": ["鲜牛奶/Fresh Milk", "脱脂牛奶/Skim Milk", "豆奶/Soy Milk"]},
            {"step": "juice", "label_zh": "果汁", "label_en": "Juice",
             "choices": ["橙汁/Orange Juice", "葡萄柚汁/Grapefruit Juice", "西瓜汁/Watermelon Juice"]},
            {"step": "drink", "label_zh": "饮品", "label_en": "Drink",
             "choices": ["咖啡/Coffee", "茶/Tea"]},
        ],
    },
    "local": {
        "name_zh": "本地早餐", "name_en": "Local Breakfast", "price": "SGD 28",
        "options": [
            {"step": "porridge", "label_zh": "粥品", "label_en": "Porridge",
             "choices": ["白粥/Plain Porridge", "鸡肉粥/Chicken Porridge"]},
            {"step": "juice", "label_zh": "果汁", "label_en": "Juice",
             "choices": ["橙汁/Orange Juice", "葡萄柚汁/Grapefruit Juice", "西瓜汁/Watermelon Juice"]},
            {"step": "drink", "label_zh": "饮品", "label_en": "Drink",
             "choices": ["咖啡/Coffee", "茶/Tea"]},
        ],
    },
    "vitality": {
        "name_zh": "活力早餐", "name_en": "Vitality Breakfast", "price": "SGD 34",
        "options": [
            {"step": "juice", "label_zh": "果汁", "label_en": "Juice",
             "choices": ["橙汁/Orange Juice", "葡萄柚汁/Grapefruit Juice", "西瓜汁/Watermelon Juice"]},
            {"step": "drink", "label_zh": "饮品", "label_en": "Drink",
             "choices": ["咖啡/Coffee", "茶/Tea"]},
        ],
    },
}
