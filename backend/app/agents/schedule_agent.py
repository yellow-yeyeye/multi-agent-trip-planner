from app.graph.state import TravelState
def schedule_agent(state: TravelState):
    # 简单分天
    attractions = state["filtered_attractions"]

    days = state["parsed_intent"]["days"]

    per_day = max(1, len(attractions)//days)

    schedule = []
    for i in range(days):
        schedule.append({
            "day": i+1,
            "schedule": attractions[i*per_day:(i+1)*per_day]
        })

    state["draft_schedule"] = schedule
    return state
