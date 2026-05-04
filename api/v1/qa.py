import json
from fastapi import APIRouter, Depends
from models.schemas import QAAuditResult, ExecutionPlan, QAChatRequest, QAChatResponse, QAAnswerRequest, QAAuditRequest
from core.dependencies import get_redis
from services.llm_service import qa_audit_execution_plan, qa_chat

router = APIRouter(prefix="/qa", tags=["QA & Audit"])

@router.post("/qa-audit", response_model=QAAuditResult)
async def qa_audit(request: QAAuditRequest):
    """
    Perform a QA audit on a generated execution plan using enriched context.
    """
    print("Calling LLM for QA audit with enriched context")
    result = await qa_audit_execution_plan(request.plan, request.context)
    return result

@router.post("/qa-chat", response_model=QAChatResponse)
async def qa_chat_endpoint(request: QAChatRequest):
    """
    Ask follow-up questions on the generated campaign plan.
    """
    answer = await qa_chat(request.plan, request.question, request.context)
    return QAChatResponse(answer=answer)

@router.post("/qa-answer")
async def qa_answer(request: QAAnswerRequest, redis = Depends(get_redis)):
    """
    Store the user's answer to a clarifying question in Redis.
    """
    key = f"session:{request.session_id}:qa_answers"
    
    # Fetch existing
    existing = await redis.get(key)
    answers = json.loads(existing) if existing else {}
    
    # Update and save
    answers[request.question] = request.answer
    await redis.set(key, json.dumps(answers), ex=86400) # 24h expiry
    
    return {"status": "success", "message": "Answer recorded"}
