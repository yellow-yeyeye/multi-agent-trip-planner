from typing import TypedDict, List, Dict

class TravelState(TypedDict):
    user_input: str
    parsed_intent: Dict
    candidate_attractions: List[Dict]
    filtered_attractions: List[Dict]
    draft_schedule: List[Dict]
    final_plan: List[Dict]
