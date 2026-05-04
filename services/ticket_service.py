import re
import math
from typing import List
from models.schemas import ExecutionPlan, TicketStub

def generate_tickets_from_plan(plan: ExecutionPlan, strictness: float = 0.5) -> List[TicketStub]:
    """
    Converts an ExecutionPlan into actionable tickets using pure Python logic.
    Adjusts timelines and priorities based on strictness (0.0 to 1.0).
    """
    tickets = []
    
    for step in plan.steps:
        # Extract fields safely from the dictionary
        title = step.get("title", "Untitled Task")
        description = step.get("description", "No description provided.")
        channel = step.get("channel", "")
        original_timeline = step.get("timeline", "")
        
        # Adjust timeline based on strictness
        timeline = original_timeline
        if strictness is not None:
            if strictness > 0.7:
                # Compress timeline by ~30%
                def compress(match):
                    num = int(match.group(0))
                    return str(max(1, math.ceil(num * 0.7)))
                timeline = re.sub(r'\d+', compress, original_timeline)
            elif strictness < 0.3:
                # Expand timeline by ~30%
                def expand(match):
                    num = int(match.group(0))
                    return str(max(1, math.ceil(num * 1.3)))
                timeline = re.sub(r'\d+', expand, original_timeline)
            
        # Derive priority based on strictness and timeline
        timeline_lower = timeline.lower()
        strict_val = strictness if strictness is not None else 0.5
        
        if strict_val > 0.7:
            # Strict mode: more tasks are high priority
            if "day" in timeline_lower or "week 1" in timeline_lower:
                priority = "high"
            else:
                priority = "medium"
        elif strict_val < 0.3:
            # Relaxed mode: fewer tasks are high priority
            if "day 1" in timeline_lower and "days 1" in timeline_lower:
                priority = "medium"
            else:
                priority = "low"
        else:
            # Default mode
            if "day 1" in timeline_lower or "days 1" in timeline_lower:
                priority = "high"
            else:
                priority = "medium"
                
        ticket = TicketStub(
            title=title,
            description=description,
            channel=channel,
            timeline=timeline,
            priority=priority,
            status="pending",
            owner=None
        )
        tickets.append(ticket)
        
    return tickets
