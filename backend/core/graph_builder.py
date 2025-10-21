from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite import SqliteSaver
from typing import Literal

from .agent_state import AgentState
from .nodes import criteria_parser_node, discovery_agent_node, action_execution_node, vetting_agent_node, router_node, human_approval_node

memory = SqliteSaver.from_conn_string("./sqlite_checkpointer.db")

def get_graph() -> StateGraph:
    workflow = StateGraph(AgentState)

    workflow.add_node("criteria_parser", criteria_parser_node)
    workflow.add_node("discovery_agent", discovery_agent_node)
    workflow.add_node("vetting_agent", vetting_agent_node)
    workflow.add_node("action_execution", action_execution_node)
    workflow.add_node("human_approval_node", human_approval_node)

    workflow.set_entry_point("criteria_parser")

    workflow.add_edge("criteria_parser", "discovery_agent")
    workflow.add_edge("discovery_agent", "vetting_agent")
    
    workflow.add_conditional_edges(
        "vetting_agent",
        router_node,
        {
            "perfect_match": "human_approval_node",
            "near_node": "action_execution",
            "no_match": "action_execution"
        },
    )
    
    def check_action_outcome(state: AgentState) -> Literal["loop_back", "end_flow"]:
        if state.get("failure_reason") and not state.get("human_approved"):
            return "loop_back"
        return "end_flow"
    
    workflow.add_conditional_edges(
        "action_execution",
        check_action_outcome,
        {
            "loop_back": "criteria_parser",
            "end_flow": END
        }
    )
    workflow.add_edge("human_approval_node", "action_execution")
    
    graph = workflow.compile(checkpointer=memory)
    
    return graph