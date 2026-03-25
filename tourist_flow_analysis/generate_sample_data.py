# -*- coding: utf-8 -*-
"""
文旅景区客流分析 - 示例数据生成器
生成模拟的景区客流数据用于测试分析脚本
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import os

# 设置随机种子确保可重复性
np.random.seed(42)
random.seed(42)

# 配置参数
TOTAL_RECORDS = 5000  # 总记录数
START_DATE = datetime(2024, 1, 1)
END_DATE = datetime(2024, 3, 31)

# 景区景点列表
ATTRACTIONS = [
    "入口广场", "游客中心", "古建筑群", "山水画廊", "观景台",
    "民俗文化村", "水上乐园", "动物园", "植物园", "玻璃栈道",
    "缆车索道", "山顶寺庙", "瀑布景区", "溶洞奇观", "露营基地"
]

# 来源省份（按旅游热度加权）
PROVINCES = [
    ("广东", 12), ("江苏", 10), ("浙江", 9), ("山东", 8), ("河南", 7),
    ("四川", 7), ("湖北", 6), ("湖南", 6), ("河北", 5), ("福建", 5),
    ("上海", 5), ("北京", 5), ("安徽", 4), ("辽宁", 4), ("陕西", 4),
    ("江西", 3), ("重庆", 3), ("广西", 3), ("山西", 3), ("云南", 3),
    ("黑龙江", 2), ("吉林", 2), ("贵州", 2), ("新疆", 2), ("甘肃", 2),
    ("海南", 2), ("内蒙古", 2), ("宁夏", 1), ("青海", 1), ("西藏", 1)
]

# 节假日定义（2024年）
HOLIDAYS = [
    datetime(2024, 1, 1),   # 元旦
    datetime(2024, 2, 10), datetime(2024, 2, 11), datetime(2024, 2, 12),  # 春节
    datetime(2024, 2, 13), datetime(2024, 2, 14), datetime(2024, 2, 15),
    datetime(2024, 2, 16), datetime(2024, 2, 17),
    datetime(2024, 4, 4), datetime(2024, 4, 5), datetime(2024, 4, 6),  # 清明（部分在范围内）
]


def generate_visitor_id(index):
    """生成游客ID"""
    return f"V{datetime.now().strftime('%Y%m%d')}{index:06d}"


def generate_date():
    """生成入园日期（带节假日权重）"""
    days_range = (END_DATE - START_DATE).days
    
    # 70%概率生成普通日期，30%概率生成节假日
    if random.random() < 0.3:
        # 选择节假日
        holiday = random.choice(HOLIDAYS)
        if START_DATE <= holiday <= END_DATE:
            return holiday
    
    # 随机日期
    random_days = random.randint(0, days_range)
    return START_DATE + timedelta(days=random_days)


def generate_time_slot():
    """生成入园时段（带高峰偏好）"""
    # 定义时段权重（模拟实际客流分布）
    time_slots = [
        ("08:00-09:00", 8),   # 早高峰
        ("09:00-10:00", 15),  # 上午高峰
        ("10:00-11:00", 18),  # 上午最高峰
        ("11:00-12:00", 12),  # 上午
        ("12:00-13:00", 8),   # 午餐
        ("13:00-14:00", 10),  # 下午开始
        ("14:00-15:00", 12),  # 下午高峰
        ("15:00-16:00", 10),  # 下午
        ("16:00-17:00", 5),   # 傍晚
        ("17:00-18:00", 2),   # 晚间
    ]
    
    slots, weights = zip(*time_slots)
    return random.choices(slots, weights=weights, k=1)[0]


def generate_gender():
    """生成性别"""
    return random.choices(["男", "女"], weights=[48, 52], k=1)[0]


def generate_age():
    """生成年龄（正态分布）"""
    age = int(np.random.normal(35, 15))
    return max(18, min(75, age))


def generate_province():
    """生成来源省份"""
    provinces, weights = zip(*PROVINCES)
    return random.choices(provinces, weights=weights, k=1)[0]


def generate_visit_duration():
    """生成游玩时长（分钟）"""
    # 正态分布，平均4小时，标准差2小时
    duration = int(np.random.normal(240, 120))
    # 添加一些异常值（<10分钟）
    if random.random() < 0.02:
        duration = random.randint(3, 9)
    return max(5, duration)


def generate_consumption(age, duration):
    """生成消费金额（与年龄和时长相关）"""
    base = 50
    age_factor = age * 2
    duration_factor = duration * 0.5
    noise = np.random.normal(0, 30)
    
    consumption = base + age_factor + duration_factor + noise
    
    # 添加一些异常值（负数）
    if random.random() < 0.01:
        consumption = random.randint(-50, -5)
    
    return round(max(0, consumption), 2)


def generate_attractions(duration):
    """生成景点打卡列表（与游玩时长相关）"""
    # 游玩时长越长，打卡景点越多
    max_attractions = min(len(ATTRACTIONS), max(1, duration // 60))
    num_attractions = random.randint(1, max_attractions)
    
    # 热门景点有更高概率被选中
    attraction_weights = [15, 12, 10, 10, 8, 8, 7, 6, 6, 5, 5, 4, 4, 3, 3]
    selected = random.choices(ATTRACTIONS, weights=attraction_weights, k=num_attractions)
    return "|".join(list(dict.fromkeys(selected)))  # 去重保持顺序


def generate_satisfaction(duration, consumption):
    """生成满意度评分（与游玩时长和消费相关）"""
    base = 3.5
    duration_factor = min(duration / 300, 1.0) * 1.0
    consumption_factor = min(consumption / 300, 1.0) * 0.5
    noise = np.random.normal(0, 0.5)
    
    satisfaction = base + duration_factor + consumption_factor + noise
    return round(max(1, min(5, satisfaction)), 1)


def generate_sample_data(output_path="data/sample_visitor_data.csv"):
    """生成完整的示例数据"""
    print("=" * 50)
    print("正在生成景区客流示例数据...")
    print("=" * 50)
    
    data = []
    for i in range(TOTAL_RECORDS):
        visitor_id = generate_visitor_id(i + 1)
        visit_date = generate_date()
        time_slot = generate_time_slot()
        gender = generate_gender()
        age = generate_age()
        province = generate_province()
        duration = generate_visit_duration()
        consumption = generate_consumption(age, duration)
        attractions = generate_attractions(duration)
        satisfaction = generate_satisfaction(duration, consumption)
        
        data.append({
            "游客ID": visitor_id,
            "入园日期": visit_date.strftime("%Y-%m-%d"),
            "入园时段": time_slot,
            "性别": gender,
            "年龄": age,
            "来源省份": province,
            "游玩时长": duration,
            "消费金额": consumption,
            "景点打卡": attractions,
            "满意度评分": satisfaction
        })
        
        if (i + 1) % 1000 == 0:
            print(f"  已生成 {i + 1} / {TOTAL_RECORDS} 条记录...")
    
    # 创建DataFrame
    df = pd.DataFrame(data)
    
    # 确保输出目录存在
    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)
    
    # 保存为CSV
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    
    print(f"\n数据生成完成！")
    print(f"  - 总记录数: {len(df)}")
    print(f"  - 日期范围: {df['入园日期'].min()} 至 {df['入园日期'].max()}")
    print(f"  - 输出文件: {output_path}")
    print("\n数据预览:")
    print(df.head(10).to_string())
    print("\n数据统计:")
    print(f"  - 平均游玩时长: {df['游玩时长'].mean():.1f} 分钟")
    print(f"  - 平均消费金额: {df['消费金额'].mean():.2f} 元")
    print(f"  - 平均满意度: {df['满意度评分'].mean():.2f} 分")
    print(f"  - 游玩时长<10分钟记录数: {len(df[df['游玩时长'] < 10])}")
    print(f"  - 消费金额<0记录数: {len(df[df['消费金额'] < 0])}")
    
    return df


if __name__ == "__main__":
    # 获取脚本所在目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    output_file = os.path.join(script_dir, "data", "sample_visitor_data.csv")
    
    generate_sample_data(output_file)
