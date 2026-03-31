from typing import List
from pydantic import BaseModel
from datetime import datetime, timedelta

# =============================
# 数据模型
# =============================
print("🔥 attraction_agent 被调用了")

class Attraction(BaseModel):
    id: str
    name: str
    score: float
    distance: float
    cost: float
    lat: float
    lng: float


class PlanOptions(BaseModel):
    maxBudget: float
    maxDistance: float


# =============================
# 评分函数（核心算法）
# =============================
def evaluate(attraction: dict) -> float:
    """
    综合评分函数：
    分数越高越好
    """
    return (
            attraction["score"] * 0.6
            - attraction["distance"] * 0.2
            - attraction["cost"] * 0.2
    )


# =============================
# 贪心算法
# =============================
def greedy_plan(attractions: List[dict], options: PlanOptions) -> List[dict]:
    """
    第一步：贪心选择初始方案
    """
    # 预算 + 距离过滤
    filtered = [
        a for a in attractions
        if a["cost"] <= options.maxBudget
           and a["distance"] <= options.maxDistance
    ]

    # 按评分排序
    sorted_list = sorted(filtered, key=evaluate, reverse=True)

    # 选前5个
    return sorted_list[:5]


# =============================
# 局部搜索优化（交换优化）
# =============================
def local_search(plan: List[dict], all_attractions: List[dict]) -> List[dict]:
    """
    局部搜索：单点替换优化
    """
    max_iter = 50
    iteration = 0

    old_score = sum(evaluate(a) for a in plan)
    improved = True

    while improved and iteration < max_iter:
        iteration += 1
        improved = False

        for i in range(len(plan)):
            for candidate in all_attractions:
                # 避免重复
                if any(p["id"] == candidate["id"] for p in plan):
                    continue

                new_plan = plan.copy()
                new_plan[i] = candidate

                new_score = sum(evaluate(a) for a in new_plan)

                if new_score > old_score:
                    plan = new_plan
                    old_score = new_score
                    improved = True
                    break   # 找到更优立即跳出当前层

        if improved:
            break

    return plan


# =============================
# 综合优化入口函数
# =============================
def optimize_plan(
        attractions: List[Attraction],
        options: PlanOptions,
        days: int = 2
) -> dict:  # 修改返回类型为dict，方便包含candidates字段
    """
    完整优化流程：
    1. 贪心初始化
    2. 局部搜索优化
    """
    # 转成 dict
    attraction_dicts = [a.dict() for a in attractions]

    # 贪心
    initial_plan = greedy_plan(attraction_dicts, options)

    # 局部搜索
    optimized_plan = local_search(initial_plan, attraction_dicts)

    # 构建完整多天结构
    full_plan = build_full_plan(optimized_plan, days)
    print("候选数量：", len(attraction_dicts))

    # 核心修改：返回包含plan和candidates的字典
    return {
        "plan": full_plan,
        "candidates": attraction_dicts  # structured_attractions对应这里的全部景点
    }


def build_full_plan(
        optimized_spots: List[dict],
        days: int = 2
) -> List[dict]:
    """
    把优化后的景点分配成多天结构
    """
    result = []
    per_day = max(1, len(optimized_spots) // days)

    start_date = datetime.now()

    for i in range(days):
        day_spots = optimized_spots[i * per_day:(i + 1) * per_day]

        result.append({
            "day": i + 1,
            "date": (start_date + timedelta(days=i)).strftime("%Y-%m-%d"),
            "schedule": day_spots
        })

    return result