from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from models.schemas import EnrichedCampaignContext, ExecutionPlan
from core.dependencies import get_db_session
from services.llm_service import generate_execution_plan

router = APIRouter(prefix="/plan", tags=["Plan Generation"])

@router.post("/generate-plan", response_model=ExecutionPlan)
async def generate_plan(
    context: EnrichedCampaignContext,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Generate an execution plan for a campaign using enriched context.
    """
    print("Calling LLM for execution plan with enriched context")
    plan = await generate_execution_plan(context)
    return plan
