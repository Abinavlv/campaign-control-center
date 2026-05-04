from fastapi import APIRouter, Depends
from typing import List
from models.schemas import TicketStub, ExecutionPlan, GenerateTicketsRequest
from services.ticket_service import generate_tickets_from_plan
from sqlalchemy.ext.asyncio import AsyncSession
from core.dependencies import get_db_session

router = APIRouter(prefix="/tickets", tags=["Ticket Management"])

@router.post("/generate-tickets", response_model=List[TicketStub])
async def generate_tickets(
    request: GenerateTicketsRequest,
    db: AsyncSession = Depends(get_db_session)
):
    """
    Convert an execution plan into Jira-style ticket stubs.
    """
    print("Generating tickets from plan")
    print("Strictness level:", request.strictness)
    tickets = generate_tickets_from_plan(request.plan, request.strictness)
    return tickets
