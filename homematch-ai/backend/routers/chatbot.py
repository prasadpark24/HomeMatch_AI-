"""
routers/chatbot.py — Ollama-powered RAG chatbot for HomeMatch AI.

Pipeline per message:
  1. Extract entities (budget, bedrooms, area, property_type, salary) via regex
  2. Query MongoDB with extracted entities → get REAL property data
  3. Build grounding context from: search results + user profile + current property
  4. Send context + user message to local Ollama (llama3.2) → natural LLM response
  5. Log unanswered/fallback queries to MongoDB for dataset improvement

Interview explanation:
  "This is a RAG pattern (Retrieval Augmented Generation). Instead of letting
  the LLM hallucinate property details, we first query MongoDB with the user's
  intent, inject the real results into the LLM prompt as grounding facts, then
  ask the LLM to explain them conversationally. The LLM's job is natural language
  generation, not knowledge retrieval — that's MongoDB's job."
"""

import logging
import os
from datetime import datetime, timezone
from fastapi import APIRouter
from bson import ObjectId

from models import ChatRequest, ChatResponse
from db import users_col, properties_col, db
from ml.entity_extractor import extract_entities
from ml.ollama_engine import generate_response
router = APIRouter(prefix="/chatbot", tags=["Chatbot"])
logger = logging.getLogger(__name__)
DEBUG  = os.getenv("DEBUG", "true").lower() == "true"

unanswered_col = db["unanswered_queries"]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_user(user_id) -> dict | None:
    if not user_id:
        return None
    try:
        return users_col.find_one({"_id": ObjectId(str(user_id))})
    except Exception:
        return None


def _get_property(property_id) -> dict | None:
    if not property_id:
        return None
    try:
        return properties_col.find_one({"_id": ObjectId(str(property_id))})
    except Exception:
        return None


def _search_properties(entities: dict) -> tuple[list, int]:
    """
    Build a MongoDB query from extracted entities and return matching properties.
    Only filters that were actually extracted are applied.
    Returns (docs_list, total_count).
    """
    mongo_filter: dict = {}

    if entities.get("bedrooms") is not None:
        mongo_filter["bedrooms"] = entities["bedrooms"]

    if entities.get("budget_max") is not None:
        mongo_filter["price"] = {"$lte": entities["budget_max"]}

    if entities.get("area"):
        mongo_filter["$or"] = [
            {"area":     {"$regex": entities["area"], "$options": "i"}},
            {"city":     {"$regex": entities["area"], "$options": "i"}},
            {"location": {"$regex": entities["area"], "$options": "i"}},
        ]

    if entities.get("property_type"):
        mongo_filter["property_type"] = {
            "$regex": f"^{entities['property_type']}$",
            "$options": "i"
        }

    if DEBUG:
        print(f"[chatbot] MongoDB filter: {mongo_filter}")

    total = properties_col.count_documents(mongo_filter) if mongo_filter else 0
    docs  = list(properties_col.find(mongo_filter).limit(5)) if mongo_filter else []

    return docs, total


def _broad_search(message: str) -> list:
    """
    Fallback keyword search across title/area when no specific entities found.
    Picks the longest word ≥ 4 chars as the search term.
    """
    words = [w for w in message.lower().split() if len(w) >= 4]
    if not words:
        return []
    keyword = max(words, key=len)
    return list(properties_col.find({
        "$or": [
            {"title": {"$regex": keyword, "$options": "i"}},
            {"area":  {"$regex": keyword, "$options": "i"}},
        ]
    }).limit(5))


# ── Main endpoint ─────────────────────────────────────────────────────────────

@router.post("", response_model=ChatResponse)
async def chat(body: ChatRequest):
    """
    Ollama RAG chatbot — async endpoint so LLM wait doesn't block other requests.
    """
    message = body.message.strip()
    if DEBUG:
        print(f"\n[chatbot] ─── New message: '{message}'")

    # Step 1 — Extract entities
    entities = extract_entities(message)
    if DEBUG:
        print(f"[chatbot] entities: {entities}")

    # Step 2 — Query MongoDB
    search_results, total_count = _search_properties(entities)
    if not search_results:
        search_results = _broad_search(message)
        total_count = len(search_results)

    if DEBUG:
        print(f"[chatbot] search: {total_count} results, passing {len(search_results)} to LLM")

    # Step 3 — Load context objects
    user = _get_user(body.user_id)
    prop = _get_property(body.property_id)

    # Step 4 — Generate LLM response (async — doesn't block event loop)
    try:
        reply = await generate_response(
            user_message=message,
            search_results=search_results,
            user=user,
            prop=prop,
            entities=entities,
            conversation_history=body.history or [],
        )
        intent = "llm_response"

        if DEBUG:
            print(f"[chatbot] reply ({len(reply)} chars): {reply[:100]}...")

    except Exception as e:
        logger.error(f"[chatbot] LLM failed: {e}", exc_info=True)
        print(f"[chatbot] LLM error: {e}")
        unanswered_col.insert_one({
            "message":   message,
            "error":     str(e),
            "timestamp": datetime.now(timezone.utc),
        })
        reply  = "I'm having trouble connecting to Ollama. Ensure it's running with `ollama serve`."
        intent = "error"

    return ChatResponse(
        reply=reply,
        intent=intent,
        confidence=1.0,
        matched_keyword=intent,
    )
