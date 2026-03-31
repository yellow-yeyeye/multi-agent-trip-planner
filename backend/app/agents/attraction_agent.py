from app.graph.state import TravelState
from app.services.llm_service import get_llm

def attraction_agent(state: TravelState):
    intent = state["parsed_intent"]
    llm = get_llm()
    response = llm.invoke(
        f"""
        根据以下旅行需求生成 10 个不同的候选景点，
        必须包含 score、distance、cost 字段。

        用户需求：
        {intent}

        输出 JSON 数组格式。
        """
    )

    state["candidate_attractions"] = response
    return state
