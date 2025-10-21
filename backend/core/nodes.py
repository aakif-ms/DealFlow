from langchain_core.messages import HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field
from typing import List, Any, Dict, Optional, Literal
from dotenv import load_dotenv

from .agent_state import AgentState
from ..tools.mock_tools import search_deals_mock, get_detailed_reviews_mock

load_dotenv()

class Criteria(BaseModel):
    query: str = Field(description="The primary item or service being sought (e.g., 'noise-cancelling headphones', 'trip to Italy'")
    max_price: Optional[float] = Field(description="The maximum price acceptable")
    min_review_score: Optional[float] = Field(description="Minimum average customer review score")
    must_have_waranty_years: Optional[int] = Field(description="Minimum waranty duration in years")
    soft_constraints: List[str] = Field(description="Other non-technical constraints, e.g., 'must avoid long layovers'")

model = ChatOpenAI(model="gpt-5-nano")

def criteria_parser_node(state: AgentState) -> Dict[str, Any]:
    last_message = next((m.content for m in reversed(state["messages"]) if isinstance(m, HumanMessage)))
    
    print(f"\n--- NODE: Criteria Parser --- Parsing: '{last_message}'")

    try:
        parser = model.with_structured_output(Criteria)
        criteria = parser.invoke(f"Parse the following user request into structured criteria: {last_message}")

        status_message = f"Criteria parser successfully. Searching for: **{criteria.query}** (Constraints: {len(criteria.soft_constrainst)} soft constraints)."
        
        return {
            "search_criteria": criteria.dict(),
            "messages": state["messages"] + [AIMessage(content=status_message)]
        }
        
    except Exception as e:
        print(f"Error parsing criteria: {e}. Falling back to basic query")
        fallback_criteria = Criteria(query=last_message, soft_constraints=[])
        return {"search_criteria": fallback_criteria.model_dump()}
    
def discovery_agent_node(state: AgentState) -> Dict[str, Any]:
    criteria = state["search_criteria"]
    print(f"\n--- NODE: Discovery Agent --- Executing search.")

    filters = {
        "max_price": criteria.get("max_price"),
        "min_review_score": criteria.get("min_review_score"),
    }
    
    found_deals = search_deals_mock(criteria["query"], filters)
    
    if found_deals:
        status_message = f"Found {len(found_deals)} potential deal(s). Vetting the top result..."
        state["messages"].append(AIMessage(content=status_message))
        return {
            "found_deals": found_deals, 
            "recommended_deal": found_deals[0],
            "messages": state["messages"] 
        }
    else:
        status_message = "No deals found matching the initial search criteria."
        state["messages"].append(AIMessage(content=status_message))
        return {
            "found_deals": [],
            "recommended_deal": None,
            "messages": state["messages"] 
        }
        
def vetting_agent_node(state: AgentState) -> Dict[str, Any]:
    recommended_deal = state.get("recommended_deal")
    criteria = state.get("search_criteria")
    
    failure_reason = None
    
    print(f"\n--- NODE: Vetting Agent --- Vetting deal {recommended_deal["id"] if recommended_deal else 'None'}")

    if not recommended_deal:
        return {"failure reason": None}

    deal_id = recommended_deal["id"]
    vetting_data = get_detailed_reviews_mock(deal_id)
    
    if "must avoid long layovers" in criteria["soft_constraints"] and recommended_deal.get("layover_issue"):
        failure_reason = f"Soft constraint failed: Must avoid long layovers, but the deal includes: {recommended_deal['layover_issue']}"
    elif criteria.get("must_have_warranty_years") is not None:
        if not vetting_data.get("warranty_check_passed"):
            failure_reason = f"Hard constraint failed: Requires {criteria['must_have_warranty_years']} years warranty, but failed the warranty check."

    if failure_reason:
        print(f"VETTING FAILED: {failure_reason}")
        state["messages"].append(AIMessage(content=f"Vetting failed: {failure_reason}"))
        return {"failure_reason": failure_reason, "messages": state["messages"]}
    else:
        print("VETTING PASSED: Deal meets all criteria.")
        state["messages"].append(AIMessage(content=f"Vetting passed! The deal is a Perfect Match."))
        return {"failure_reason": None, "messages": state["messages"]}
    
def router_node(state: AgentState) -> Literal["perfect_match", "near_match", "no_match"]:
    print(f"\n--- NODE: Router Node --- Determining Path...")
    
    if state["recommended_deal"] and state["failure_reason"]:
        print("Path chosen: near match (will loop)")
        return "near_match"
    elif state["recomended_deal"] and not state["failure_reason"]:
        print("Path chosen: perfect match (will need approval)")
        return "perfect_match"
    else:
        print("Path chosen: no match (will set alert)")
        return "no_match"
    
def action_execution_node(state: AgentState) -> Dict[str, Any]:
    print(f"\n---NODE: Action Executed ---")

    if state.get("human_approved"):
        deal = state["recomended_deal"]
        final_message = f"Action Completed! Purchase link for {deal['name']} sent successfully"
        action = "Finalizing purchase link"
        return {
            "final_action_plan": action,
            "messages": state["messages"] + [AIMessage(content=final_message)]    
        }
    elif state.get("recomended_deal") and state.get("failure_reason"):
        reason = state.get("failure_reason")

        new_query = f"I need you to re-search. The previous deal was '{state["recomended_deal"]["name"]} but it failed because of {reason}. **Modify your search and strictly avoid this constraint."
        
        state["messages"].append(HumanMessage(content=new_query))
        final_message = f"Vetting failed. Adjusting search parameters based on failure reason. Searching again..."
        action = "Re-searching with modified constraint"

        return {
            "final_action_plan": action,
            "messages": state["messages"] + [AIMessage(content=final_message)]
        }
    else:
        final_message = f"No suitable deal found after multiple attempts. I have set a smart alert for the query '{state['search_criteria']['query']}' and will notify once it appears"
        action = "Set persistence alert."

        return {
            "final_action_plan": action,
            "messages": state["messages"] + [AIMessage(content=final_message)]
        }
        
def human_approval_node(state: AgentState) -> Dict[str, Any]:
    print(f"\n--- NODE: Human Approval (HITL) --- **INTERRUPT PENDING**")
    return state