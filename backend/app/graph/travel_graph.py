from langgraph.graph import StateGraph
from app.graph.state import TravelState
from app.agents.intent_agent import intent_agent
from app.agents.attraction_agent import attraction_agent
from app.agents.budget_agent import budget_agent
from app.agents.schedule_agent import schedule_agent
from app.agents.optimizer_agent import optimizer_agent

builder = StateGraph(TravelState)

builder.add_node("intent", intent_agent)
builder.add_node("attraction", attraction_agent)
builder.add_node("budget", budget_agent)
builder.add_node("schedule", schedule_agent)
builder.add_node("optimizer", optimizer_agent)

builder.set_entry_point("intent")

builder.add_edge("intent", "attraction")
builder.add_edge("attraction", "budget")
builder.add_edge("budget", "schedule")
builder.add_edge("schedule", "optimizer")

builder.set_finish_point("optimizer")

graph = builder.compile()
