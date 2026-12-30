"""
Tool 4: search_policies
Gives the agent access to the BM25 policy retriever so it can answer
policy questions with inline citations and detect unanswerable questions.
"""

import json

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from app.policies.retriever import get_retriever


class PolicySearchInput(BaseModel):
    query: str = Field(description="The policy question to search for, e.g. 'restocking fee after 14 days'")


@tool(args_schema=PolicySearchInput)
def search_policies(query: str) -> str:
    """
    Search the policy knowledge base and return relevant sections with citations.
    Use this for ANY question about policy rules, timelines, fees, or procedures.
    Returns the most relevant sections and a flag indicating whether the topic
    is covered (should_escalate=True means no relevant policy found).
    """
    retriever = get_retriever()
    results, should_escalate = retriever.search_with_threshold(query, k=4)

    if should_escalate or not results:
        return json.dumps({
            "found": False,
            "should_escalate": True,
            "message": (
                "No relevant policy document found for this query. "
                "The agent should say 'I don't know' and escalate to Tier-2."
            ),
            "results": [],
        })

    return json.dumps({
        "found": True,
        "should_escalate": False,
        "results": [
            {
                "citation": r.citation,
                "doc_id": r.chunk.doc_id,
                "section": r.chunk.section,
                "score": round(r.score, 2),
                "text": r.chunk.text[:600],
            }
            for r in results
        ],
    })
