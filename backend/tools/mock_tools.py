import json
from typing import List, Dict, Any

MOCK_DEALS_DB = [
    {
        "id": "D001",
        "name": "Luxury Noise-Cancelling Headphones",
        "price": 329.99,
        "features": ["ANC", "30-hr battery", "Warranty: 2 Years"],
        "vendor": "AudioMax",
        "avg_review_score": 4.8,
        "layover_constraint": None
    },
    {
        "id": "D002",
        "name": "The Great European Rail Journey",
        "price": 1100.00,
        "features": ["First Class", "3 Cities", "Warranty: 0 Years"],
        "vendor": "EuroTravel",
        "avg_review_score": 4.1,
        "layover_issue": "14-hour layover in Paris" 
    },
    {
        "id": "D003",
        "name": "Budget Wired Earbuds",
        "price": 25.00,
        "features": ["Wired", "No ANC"],
        "vendor": "EconoAudio",
        "avg_review_score": 3.5,
        "layover_constraint": None
    },
]

def search_deals_mock(search_query: str, filters: Dict[str, Any]) -> List[Dict[str, Any]]:
    print(f"--- TOOL CALL: Searching for '{search_query}' with filters: {filters} ---")
    results = []    
    query_lower = search_query.lower()
    
    if "headphones" in query_lower:
        results.append(MOCK_DEALS_DB[0])
    elif "travel" in query_lower or "trip" in query_lower:
        results.append(MOCK_DEALS_DB[1])
    
    return results

def get_detailed_reviews_mock(deal_id: str) -> Dict[str, Any]:
    print(f"--- TOOL CALL: Fetching detailed reviews for {deal_id} ---")
    if deal_id == "D001":
        return {
            "top_positive_review": "Unbeatable ANC and fits my 2-year warranty requirement.",
            "warranty_check_passed": True
        }
    elif deal_id == "D002":
        return {
            "top_positive_review": "Beautiful views, but beware the long layover.",
            "warranty_check_passed": False
        }
    return {}