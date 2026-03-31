from app.graph.state import TravelState
from app.services.llm_service import get_llm
def intent_agent(state: TravelState):
    user_input = state["user_input"]
    llm = get_llm()
    # 用 LLM 解析需求
    response = llm.invoke(
        f"请解析用户旅行需求：{user_input}，输出JSON：城市、天数、预算"
    )

    state["parsed_intent"] = response
    return state
