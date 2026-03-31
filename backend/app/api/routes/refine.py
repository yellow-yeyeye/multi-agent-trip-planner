from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any
from ...optimizer import optimize_plan, Attraction, PlanOptions

router = APIRouter()

# 新增：匹配前端传入的嵌套结构
class CurrentPlanData(BaseModel):
    plan: List[Dict[str, Any]]  # 明确值为任意类型，兼容更多场景
    candidates: List[Dict[str, Any]]

class RefineRequest(BaseModel):
    currentPlan: CurrentPlanData  # 接收前端的嵌套对象
    feedback: str

@router.post("/refine")
def refine_plan(request: RefineRequest):
    try:
        feedback = request.feedback

        # ✅ 从嵌套的 plan 数组中解析景点数据（核心修改）
        all_attractions = []
        # 遍历 plan 中的每一天，再遍历每一天的景点
        for day_plan in request.currentPlan.plan:
            # 兼容前端可能的字段名（比如 attractions/schedule 等）
            attractions = day_plan.get("attractions", day_plan.get("schedule", []))
            for a in attractions:
                try:
                    all_attractions.append(Attraction(**a))
                except Exception as e:
                    # 跳过解析失败的景点，避免整体报错
                    print(f"⚠️ 景点解析失败: {a}, 错误: {e}")
                    continue

        # 如果没有有效景点，直接返回空计划（避免后续逻辑报错）
        if not all_attractions:
            return {"plan": [], "candidates": []}

        # 初始化优化选项
        options = PlanOptions(
            maxBudget=1000,
            maxDistance=10
        )

        # 根据用户反馈调整优化参数
        if "轻松" in feedback:
            options.maxDistance = 3
        if "省钱" in feedback:
            options.maxBudget = 100

        # 调用优化函数生成新计划
        new_plan = optimize_plan(
            attractions=all_attractions,
            options=options,
            days=2
        )

        return new_plan

    except Exception as e:
        # 捕获所有异常，返回友好的 400 错误
        print(f"❌ 微调接口报错: {e}")
        raise HTTPException(
            status_code=400,
            detail=f"微调失败: {str(e)}"
        )
