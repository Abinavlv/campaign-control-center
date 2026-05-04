import json
import logging
import httpx
import re
from models.schemas import CampaignBriefInput, InterrogatorResponse, ExecutionPlan, QAAuditResult, EnrichedCampaignContext
from core.config import settings

logger = logging.getLogger(__name__)

async def analyze_brief_with_llm(input: CampaignBriefInput) -> InterrogatorResponse:
    """
    Analyzes a campaign brief using Azure OpenAI via direct HTTP call 
    and returns structured interrogation feedback.
    """
    
    # TODO: Prompt improvements: Add few-shot examples or specific persona instructions
    schema_example = InterrogatorResponse.model_json_schema()
    system_prompt = (
        "You are a senior performance marketing strategist advising a growth team.\n"
        "Analyze the provided campaign brief carefully.\n"
        "1. Identify any key missing information necessary to execute the campaign.\n"
        "2. List any assumptions you are making based on the provided details.\n"
        "3. Generate 3 to 5 highly strategic, insight-driven clarifying questions.\n\n"
        "QUESTION PHILOSOPHY & CONSTRAINTS:\n"
        "- Questions should NOT be blocking, resolve conflicts, or validate input correctness.\n"
        "- DO NOT ask budget validation, 'confirm X or Y', duplicate/conflict resolution, or basic restating questions.\n"
        "- Questions MUST improve campaign quality, uncover hidden opportunities, identify optimization gaps, or align with best practices.\n"
        "- Questions MUST fall into at least 2-3 of these categories:\n"
        "  A. Strategy Improvement (positioning, messaging, differentiation)\n"
        "  B. Performance Optimization (CPI, targeting efficiency, conversion)\n"
        "  C. Audience Depth (sub-segments, behavior patterns)\n"
        "  D. Channel Efficiency (platform-specific optimization)\n"
        "  E. Conversion Funnel Gaps (install to activation to retention)\n\n"
        "For each clarifying question, assign an impact_level:\n"
        "- HIGH: strongly improves campaign performance or targeting\n"
        "- MEDIUM: improves efficiency or clarity\n"
        "- LOW: optional optimization insight\n\n"
        "Where information is missing, make reasonable assumptions and clearly list them.\n"
        "Return ONLY valid JSON. Do not include explanations, markdown, or extra text.\n"
        "Return your response strictly as a JSON object matching this schema:\n"
        f"{json.dumps(schema_example, indent=2)}\n"
        "Example:\n"
        "{\n"
        '  "clarifying_questions": [\n'
        '    {"question": "Strategic question 1", "impact_level": "HIGH", "reason": "Uncovers positioning depth"},\n'
        '    {"question": "Strategic question 2", "impact_level": "MEDIUM", "reason": "Improves conversion efficiency"}\n'
        '  ],\n'
        '  "missing_information": ["missing info 1", "missing info 2"],\n'
        '  "assumptions": ["assumption 1", "assumption 2"]\n'
        "}"
    )

    print("Additional Context:", input.additional_context)
    
    user_prompt = f"Objective: {input.objective}\n"
    
    if input.target_audience:
        user_prompt += f"Target Audience: {input.target_audience}\n"
    else:
        user_prompt += "Target Audience: Target audience is broad/undefined — assume general consumer segmentation.\n"
        
    if input.budget is None or input.budget == 0:
        user_prompt += "Budget: Budget is not specified. Assume a practical, optimized strategy without strict cost constraints, but avoid unrealistic scaling.\n"
    else:
        user_prompt += f"Budget: {input.budget}\n"
        
    if input.channels:
        user_prompt += f"Channels: {', '.join(input.channels)}\n"
    else:
        user_prompt += "Channels: Select optimal marketing channels based on objective.\n"
        
    if input.timeline:
        user_prompt += f"Timeline: {input.timeline}\n"
    
    if input.additional_context:
        user_prompt += f"\n\nAdditional Context from user:\n{input.additional_context}"

    # Format the direct Azure OpenAI URL
    endpoint = settings.AZURE_OPENAI_ENDPOINT.rstrip('/')
    deployment = settings.AZURE_OPENAI_DEPLOYMENT
    api_version = settings.AZURE_OPENAI_API_VERSION
    
    full_url = f"{endpoint}/openai/deployments/{deployment}/chat/completions?api-version={api_version}"
    
    # Debug print as requested
    print("Azure request URL:", full_url)

    headers = {
        "api-key": settings.AZURE_OPENAI_API_KEY,
        "Content-Type": "application/json"
    }
    
    payload = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.7,
        "response_format": {"type": "json_object"}
    }

    try:
        # Direct HTTP request using httpx
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(full_url, headers=headers, json=payload)
            response.raise_for_status()
            
            data = response.json()
            raw_json = data["choices"][0]["message"]["content"]
            
            logger.info(f"Raw LLM response: {raw_json}")
            
            try:
                parsed_data = json.loads(raw_json)
            except json.JSONDecodeError as json_err:
                logger.warning(f"Initial JSON parsing failed: {json_err}. Attempting regex fallback.")
                # Extract JSON substring using regex
                match = re.search(r'\{.*\}', raw_json, re.DOTALL)
                if match:
                    extracted_json = match.group(0)
                    parsed_data = json.loads(extracted_json)
                else:
                    raise ValueError("No JSON object found in response")
            
            return InterrogatorResponse(**parsed_data)

    except Exception as e:
        logger.error(f"Failed to process Azure LLM response: {str(e)}")
        if isinstance(e, httpx.HTTPStatusError):
            logger.error(f"Response body: {e.response.text}")
            
        # Fallback structure if parsing, validation, or network fails
        return InterrogatorResponse(
            clarifying_questions=[{"question": "LLM failed to generate insights.", "impact_level": "HIGH", "reason": "System fallback"}],
            missing_information=[],
            assumptions=[]
        )

async def generate_execution_plan(context: EnrichedCampaignContext) -> ExecutionPlan:
    """
    Generates an actionable execution plan based on the campaign brief and memory context using Azure OpenAI.
    """
    schema_example = ExecutionPlan.model_json_schema()
    system_prompt = (
        "You are an expert marketing strategist.\n"
        "Create a highly practical and actionable campaign execution plan based on the brief and QA context.\n"
        "Focus on real marketing execution steps.\n"
        "Tailor the plan strictly to the provided budget, channels, and resolved questions.\n"
        "Avoid generic advice.\n"
        "Return ONLY valid JSON. Do not include explanations, markdown, or extra text.\n"
        "Return your response strictly as a JSON object matching this schema:\n"
        f"{json.dumps(schema_example, indent=2)}\n"
    )

    brief = context.original_brief
    print("Additional Context:", brief.additional_context)
    
    user_prompt = (
        f"Objective: {brief.objective}\n"
        f"Target Audience: {brief.target_audience}\n"
        f"Budget: {brief.budget}\n"
        f"Channels: {', '.join(brief.channels) if brief.channels else ''}\n"
        f"Timeline: {brief.timeline}"
    )
    
    if brief.additional_context:
        user_prompt += f"\n\nAdditional Context from user:\n{brief.additional_context}"
        
    if context.qa_pairs:
        user_prompt += "\n\nResolved Clarifying Questions:\n"
        for qa in context.qa_pairs:
            user_prompt += f"Q: {qa.question}\nA: {qa.answer or 'N/A'}\n"
            
    if context.system_assumptions:
        user_prompt += "\n\nSystem Assumptions (Please abide by these):\n"
        for asm in context.system_assumptions:
            user_prompt += f"- {asm}\n"

    endpoint = settings.AZURE_OPENAI_ENDPOINT.rstrip('/')
    deployment = settings.AZURE_OPENAI_DEPLOYMENT
    api_version = settings.AZURE_OPENAI_API_VERSION
    
    full_url = f"{endpoint}/openai/deployments/{deployment}/chat/completions?api-version={api_version}"
    
    headers = {
        "api-key": settings.AZURE_OPENAI_API_KEY,
        "Content-Type": "application/json"
    }
    
    payload = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.7,
        "response_format": {"type": "json_object"}
    }

    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            response = await client.post(full_url, headers=headers, json=payload)
            response.raise_for_status()
            
            data = response.json()
            raw_json = data["choices"][0]["message"]["content"]
            
            logger.info(f"Raw LLM response (Plan): {raw_json}")
            
            try:
                parsed_data = json.loads(raw_json)
            except json.JSONDecodeError as json_err:
                logger.warning(f"Initial JSON parsing failed: {json_err}. Attempting regex fallback.")
                match = re.search(r'\{.*\}', raw_json, re.DOTALL)
                if match:
                    extracted_json = match.group(0)
                    parsed_data = json.loads(extracted_json)
                else:
                    raise ValueError("No JSON object found in response")
            
            return ExecutionPlan(**parsed_data)

    except Exception as e:
        logger.error(f"Failed to generate Execution Plan: {str(e)}")
        if isinstance(e, httpx.HTTPStatusError):
            logger.error(f"Response body: {e.response.text}")
            
        return ExecutionPlan(
            campaign_name="Fallback Plan",
            strategy_summary="LLM parsing failed or network error occurred.",
            steps=[],
            estimated_budget_split={}
        )

async def qa_audit_execution_plan(plan: ExecutionPlan, context: EnrichedCampaignContext) -> QAAuditResult:
    """
    Performs a QA audit on the generated execution plan using Azure OpenAI, considering historical context.
    """
    schema_example = QAAuditResult.model_json_schema()
    system_prompt = (
        "You are an expert marketing QA auditor.\n"
        "Critically evaluate the provided campaign execution plan like a marketing expert.\n"
        "Identify:\n"
        "- missing strategy elements\n"
        "- budget inefficiencies\n"
        "- weak targeting or messaging\n"
        "- execution risks\n"
        "Be specific, not generic.\n"
        "Return ONLY valid JSON. Do not include explanations, markdown, or extra text.\n"
        "Return your response strictly as a JSON object matching this schema:\n"
        f"{json.dumps(schema_example, indent=2)}\n"
    )

    user_prompt = (
        f"Campaign Name: {plan.campaign_name}\n"
        f"Strategy Summary: {plan.strategy_summary}\n"
        f"Steps: {json.dumps(plan.steps, indent=2)}\n"
        f"Budget Split: {json.dumps(plan.estimated_budget_split, indent=2)}"
    )

    if context.qa_pairs:
        user_prompt += "\n\nContextual QA History:\n"
        for qa in context.qa_pairs:
            user_prompt += f"Q: {qa.question}\nA: {qa.answer or 'N/A'}\n"
            
    if context.system_assumptions:
        user_prompt += "\n\nSystem Assumptions to consider:\n"
        for asm in context.system_assumptions:
            user_prompt += f"- {asm}\n"

    endpoint = settings.AZURE_OPENAI_ENDPOINT.rstrip('/')
    deployment = settings.AZURE_OPENAI_DEPLOYMENT
    api_version = settings.AZURE_OPENAI_API_VERSION
    
    full_url = f"{endpoint}/openai/deployments/{deployment}/chat/completions?api-version={api_version}"
    
    headers = {
        "api-key": settings.AZURE_OPENAI_API_KEY,
        "Content-Type": "application/json"
    }
    
    payload = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.5,
        "response_format": {"type": "json_object"}
    }

    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            response = await client.post(full_url, headers=headers, json=payload)
            response.raise_for_status()
            
            data = response.json()
            raw_json = data["choices"][0]["message"]["content"]
            
            logger.info(f"Raw LLM response (QA Audit): {raw_json}")
            
            try:
                parsed_data = json.loads(raw_json)
            except json.JSONDecodeError as json_err:
                logger.warning(f"Initial JSON parsing failed: {json_err}. Attempting regex fallback.")
                match = re.search(r'\{.*\}', raw_json, re.DOTALL)
                if match:
                    extracted_json = match.group(0)
                    parsed_data = json.loads(extracted_json)
                else:
                    raise ValueError("No JSON object found in response")
            
            return QAAuditResult(**parsed_data)

    except Exception as e:
        logger.error(f"Failed to generate QA Audit: {str(e)}")
        if isinstance(e, httpx.HTTPStatusError):
            logger.error(f"Response body: {e.response.text}")
            
        return QAAuditResult(
            risks=["QA failed"],
            gaps=[],
            recommendations=[]
        )

# Keep placeholders for other components that might rely on them temporarily
async def analyze_text(text: str) -> str:
    return "Analyzed: " + text

async def generate_qa_questions(brief_content: str) -> list[str]:
    return ["What is the primary KPI for this campaign?", "Are there any specific brand guidelines to follow?"]

async def qa_chat(plan: ExecutionPlan, user_question: str, context: EnrichedCampaignContext) -> str:
    """
    Allows a user to ask follow-up questions regarding the generated campaign plan, with full context.
    """
    print("QA Chat question:", user_question)
    
    system_prompt = (
        "You are a senior marketing strategist reviewing a campaign plan.\n"
        "Answer ONLY based on the given plan and contextual history.\n"
        "Be concise but insightful.\n"
        "Provide reasoning.\n"
        "If the question is unclear, ask for clarification."
    )

    user_prompt = (
        f"Campaign Name: {plan.campaign_name}\n"
        f"Strategy Summary: {plan.strategy_summary}\n"
        f"Steps: {json.dumps(plan.steps, indent=2)}\n"
        f"Budget Split: {json.dumps(plan.estimated_budget_split, indent=2)}\n"
    )

    if context.qa_pairs:
        user_prompt += "\nContextual QA History:\n"
        for qa in context.qa_pairs:
            user_prompt += f"Q: {qa.question}\nA: {qa.answer or 'N/A'}\n"
            
    if context.system_assumptions:
        user_prompt += "\nSystem Assumptions:\n"
        for asm in context.system_assumptions:
            user_prompt += f"- {asm}\n"

    user_prompt += f"\nUser Question: {user_question}"

    endpoint = settings.AZURE_OPENAI_ENDPOINT.rstrip('/')
    deployment = settings.AZURE_OPENAI_DEPLOYMENT
    api_version = settings.AZURE_OPENAI_API_VERSION
    
    full_url = f"{endpoint}/openai/deployments/{deployment}/chat/completions?api-version={api_version}"
    
    headers = {
        "api-key": settings.AZURE_OPENAI_API_KEY,
        "Content-Type": "application/json"
    }
    
    payload = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.7
    }

    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            response = await client.post(full_url, headers=headers, json=payload)
            response.raise_for_status()
            
            data = response.json()
            answer = data["choices"][0]["message"]["content"]
            
            return answer

    except Exception as e:
        logger.error(f"Failed to generate QA Chat answer: {str(e)}")
        if isinstance(e, httpx.HTTPStatusError):
            logger.error(f"Response body: {e.response.text}")
            
        return "I'm sorry, I was unable to process your question at this time. Please try again."
