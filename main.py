from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="MySukuSuku API")

# 允许前端跨域访问（极其重要，否则你的网页连不上后端）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # 允许所有来源访问
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# 2. 核心数据库 (针对“幸存者偏差”修正蛋白含量为生重数据，并调高缩水率)
db = {
    "Breakfast": {
        "2只大号水煮蛋 (Telur Rebus)": {"p": 13, "c": 1, "cal": 155, "price": 1.2},
        "希腊酸奶 + 坚果 (Yogurt)": {"p": 15, "c": 8, "cal": 180, "price": 4.5},
        "全麦面包 + 花生酱 (Roti)": {"p": 9, "c": 22, "cal": 240, "price": 1.5},
        "蛋白粉奶昔 (Whey Shake)": {"p": 24, "c": 3, "cal": 120, "price": 3.5}
    },
    "Protein": {
        # 修正：100g 生鸡胸肉蛋白约 22-24g。raw_ratio 调至 1.4 (考虑到大马冷冻肉水分)
        "Chicken Breast (鸡胸)": {"p": 23, "c": 0, "cal": 110, "price": 2.2, "raw_ratio": 1.4},
        # 甘榜鱼生重蛋白约 18g，raw_ratio 维持 1.15
        "Ikan Kembung (甘榜鱼)": {"p": 18, "c": 0, "cal": 125, "price": 1.8, "raw_ratio": 1.15},
        # 三文鱼生重蛋白约 20g
        "Salmon (三文鱼)": {"p": 20, "c": 0, "cal": 208, "price": 8.5, "raw_ratio": 1.1},
        # 虾仁水分极高，raw_ratio 调高至 1.3
        "Frozen Prawns (虾仁)": {"p": 18, "c": 0.2, "cal": 90, "price": 4.5, "raw_ratio": 1.3}
    },
    "Healthy Fats": {
        "Extra Virgin Olive Oil (橄榄油)": {"p": 0, "f": 14, "cal": 120, "price": 0.5, "unit": "10ml"},
        "Avocado (牛油果)": {"p": 2, "f": 15, "cal": 160, "price": 5.0, "unit": "0.5个"},
        "Mixed Nuts (混合坚果)": {"p": 5, "f": 14, "cal": 170, "price": 3.0, "unit": "30g"},
        "No Extra Fat": {"p": 0, "f": 0, "cal": 0, "price": 0, "unit": "-"}
    },
    "Carbs": {
        "Brown Rice (糙米)": {"p": 2.6, "c": 23, "cal": 111, "price": 0.5},
        "Sweet Potato (红薯)": {"p": 1.6, "c": 20, "cal": 86, "price": 0.8},
        "Pumpkin (南瓜)": {"p": 1, "c": 6.5, "cal": 26, "price": 0.6},
        "Baby Potatoes (土豆)": {"p": 2, "c": 17, "cal": 77, "price": 1.2}
    },
    "Veggies": {
    # --- 深色叶菜 (微量元素之王) ---
    "Spinach (菠菜 - 高镁钾)": {"p": 2.9, "cal": 23, "price": 2.5, "type": "leafy"},
    "Choy Sum (菜心 - 本地推荐)": {"p": 1.5, "cal": 13, "type": "leafy"},
    "Kale (羽衣甘蓝 - 深度减脂)": {"p": 4.3, "cal": 49, "price": 8.5, "type": "leafy"},
    # --- 十字花科与根茎类 ---
    "Broccoli (西兰花)": {"p": 2.8, "cal": 34, "price": 1.5, "type": "cruciferous"},
    "Okra (羊角豆)": {"p": 1.9, "cal": 33, "price": 1.0, "type": "fiber"},
    "Cabbage (包菜)": {"p": 1.3, "cal": 25, "price": 0.3, "type": "fiber"},
    "Purple Cabbage (紫甘蓝)": {"p": 1.4, "cal": 31, "price": 1.2, "type": "antioxidant"}
    },
    "Sauces": {
        "Sambal (No Sugar)": {"p": 0.5, "cal": 20, "price": 0.2},
        "Teriyaki Sauce": {"p": 0.5, "cal": 25, "price": 0.3},
        "Thai Chili": {"p": 0.1, "cal": 25, "price": 0.2},
        "Black Pepper": {"p": 0.2, "cal": 22, "price": 0.3},
        "No Sauce (Dry)": {"p": 0, "cal": 0, "price": 0}
    }
}
# 2. 定义前端传过来的身体数据格式
class BodyData(BaseModel):
    weight: float
    height: float
    age: int
    gender: str
    activity: str
    goal: str

# 3. 创建第一个 API 接口：计算 TDEE 和目标
@app.post("/api/calculate_tdee")
def calculate_tdee(data: BodyData):
    # 你的 BMR 公式
    if data.gender == "男":
        bmr = 10 * data.weight + 6.25 * data.height - 5 * data.age + 5
    else:
        bmr = 10 * data.weight + 6.25 * data.height - 5 * data.age - 161
        
    activity_factors = {
        "久坐 (办公室/交易员)": 1.2, 
        "轻度活动 (每周运动1-2天)": 1.375, 
        "中度活动 (每周运动3-5天)": 1.55, 
        "高度活动 (每天高强度运动)": 1.725
    }
    # 防止前端传过来的文字不完全匹配，做一个安全的 fallback
    factor = activity_factors.get(data.activity, 1.2) 
    tdee = bmr * factor

    # 目标计算
    if data.goal == "减脂 (Cut)":
        target_cal, target_p, target_f = tdee - 500, data.weight * 1.6, data.weight * 0.7
    elif data.goal == "增肌 (Bulk)":
        target_cal, target_p, target_f = tdee + 300, data.weight * 1.8, data.weight * 0.8
    else:
        target_cal, target_p, target_f = tdee, data.weight * 1.2, data.weight * 0.8

    # 返回给前端的数据
    return {
        "tdee": int(tdee),
        "target_cal": int(target_cal),
        "target_p": int(target_p),
        "target_f": int(target_f),
        "target_c": int((target_cal - target_p*4 - target_f*9)/4)
    }

# 4. 创建第二个 API 接口：获取所有的食物选项给前端的下拉菜单
@app.get("/api/get_database")
def get_database():
    return db