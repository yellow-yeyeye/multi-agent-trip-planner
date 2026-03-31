from app.graph.state import TravelState
def budget_agent(state: TravelState):
    budget = state["parsed_intent"]["budget"]

    filtered = [
        a for a in state["candidate_attractions"]
        if a["cost"] <= budget
    ]

    state["filtered_attractions"] = filtered
    return state
