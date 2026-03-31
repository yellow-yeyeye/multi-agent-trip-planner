from fastapi import APIRouter
from typing import List
from ...optimizer import Attraction, PlanOptions, optimize_plan

router = APIRouter()


@router.post("/optimize")
def optimize(
        attractions: List[Attraction],
        options: PlanOptions
):
    result = optimize_plan(attractions, options)
    return {
        "status": "success",
        "data": result
    }
