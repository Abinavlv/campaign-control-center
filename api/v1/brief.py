from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from models.schemas import CampaignBriefInput, InterrogatorResponse
from core.dependencies import get_db_session, get_redis
from services.llm_service import analyze_brief_with_llm

router = APIRouter(prefix="/brief", tags=["Brief Management"])

@router.post("/analyze-brief", response_model=InterrogatorResponse)
async def analyze_brief(
    brief: CampaignBriefInput,
    db: AsyncSession = Depends(get_db_session),
    redis = Depends(get_redis)
):
    """
    Ingest a marketing brief and use LLM to interrogate it.
    """
    print("Inside /analyze-brief endpoint")
    # TODO: Save brief to DB, update cache
    result = await analyze_brief_with_llm(brief)
    return result
from pydantic import BaseModel
from sqlalchemy import select
from models.db_models import CampaignBrief

class TestDBInput(BaseModel):
    raw_text: str

@router.post("/test-db")
async def test_db(
    data: TestDBInput,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Test DB connection by inserting a simple string and fetching it back.
    """
    # Insert record
    new_brief = CampaignBrief(raw_text=data.raw_text)
    db.add(new_brief)
    
    # Proper async DB usage
    await db.commit()
    await db.refresh(new_brief)
    
    # Fetch record to verify
    stmt = select(CampaignBrief).where(CampaignBrief.id == new_brief.id)
    result = await db.execute(stmt)
    fetched_brief = result.scalar_one_or_none()
    
    if fetched_brief:
        return {
            "id": fetched_brief.id, 
            "raw_text": fetched_brief.raw_text, 
            "created_at": fetched_brief.created_at
        }
    return {"error": "Could not fetch record"}
