from typing import List
from models.schemas import CampaignBriefInput, QuestionAnswerPair, EnrichedCampaignContext

def build_campaign_context(
    base_brief: CampaignBriefInput,
    qa_pairs: List[QuestionAnswerPair]
) -> EnrichedCampaignContext:
    """
    Builds the enriched campaign context by parsing QA pairs, locking in valid answers,
    and generating fallback assumptions for missing or uncertain answers.
    """
    assumptions = []
    enriched_pairs = []
    
    uncertain_phrases = ["not sure", "unknown", "i don't know", "tbd", "n/a", ""]
    
    for pair in qa_pairs:
        ans = (pair.answer or "").strip().lower()
        
        # Check if the answer exists and is not an uncertain phrase
        if ans and ans not in uncertain_phrases:
            enriched_pairs.append(pair)
        else:
            # Generate fallback assumption
            fallback = f"ASSUMPTION (system generated): Assuming standard industry best practice for '{pair.question}'"
            pair.fallback_assumption = fallback
            assumptions.append(fallback)
            enriched_pairs.append(pair)
            
    return EnrichedCampaignContext(
        original_brief=base_brief,
        qa_pairs=enriched_pairs,
        system_assumptions=assumptions
    )
