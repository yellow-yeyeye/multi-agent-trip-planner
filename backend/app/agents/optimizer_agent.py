from app.graph.state import TravelState
from app.optimizer import optimize_plan, PlanOptions

def optimizer_agent(state: TravelState):

    # 1️⃣ 构造 options
    options = PlanOptions(
        maxBudget=state["parsed_intent"].get("budget", 1000),
        maxDistance=state["parsed_intent"].get("maxDistance", 50)
    )

    weights = state.get("weights", None)

    # 2️⃣ 调用优化
    optimized = optimize_plan(
        attractions=state["filtered_attractions"],
        options=options,
        days=state["parsed_intent"]["days"],
        weights=weights
    )

    # 3️⃣ 写回 state
    state["final_plan"] = optimized

    return state
