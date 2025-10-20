from typing import TypedDict, List, Dict, Any, Optional
from langchain_core.messages import BaseMessage

class AgentState(TypedDict):
    messages: List[BaseMessage]
    search_criteria: Optional[Dict[str, Any]]
    found_deals: List[Dict[str, Any]]
    recomended_deal: Optional[Dict[str, Any]]
    failure_reason: Optional[str]
    final_action: Optional[str]
    human_approved: Optional[str]