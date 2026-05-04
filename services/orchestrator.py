from models.schemas import CampaignBriefInput, InterrogatorResponse, ExecutionPlan
from services.llm_service import generate_qa_questions
from services.rag_service import get_historical_context

async def process_brief(brief: CampaignBriefInput) -> InterrogatorResponse:
    """
    High-level workflow: Combine LLM analysis with RAG to process the brief.
    """
    # TODO: 1. Retrieve historical context via RAG
    # TODO: 2. Send brief + context to LLM for interrogation
    
    questions = await generate_qa_questions(brief.objective)
    
    return InterrogatorResponse(
        clarifying_questions=questions,
        missing_information=[],
        status="NEEDS_INFO"
    )

async def create_execution_plan(brief: CampaignBriefInput) -> ExecutionPlan:
    """
    Workflow to generate an execution plan from a fully processed brief.
    """
    # TODO: Orchestrate plan generation using LLM
    return ExecutionPlan(
        phases=["Phase 1: Research", "Phase 2: Execution", "Phase 3: Review"],
        estimated_timeline="3 weeks"
    )
