from ...app.graph.travel_graph import graph
from fastapi import APIRouter
from pydantic import BaseModel

class PlanRequest(BaseModel):
    user_input: str

router = APIRouter()

@router.post("/plan")
def generate_plan(request: PlanRequest):

    result = graph.invoke({
        "user_input": request.user_input
    })

    return result["final_plan"]