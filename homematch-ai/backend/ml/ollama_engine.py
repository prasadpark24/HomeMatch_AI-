"""
ml/ollama_engine.py — Ollama LLM integration for the HomeMatch AI chatbot.

Architecture:
  1. Entity extractor pulls structured data (budget, area, bedrooms) from the query
  2. MongoDB is queried FIRST with those entities → real property data is injected
     into the LLM context as grounding facts
  3. llama3.2 generates a natural, conversational response using that real data
  4. The LLM never hallucinates property prices/details because the actual data
     is in the system prompt context

Interview explanation:
  "We use a RAG-like pattern (Retrieval Augmented Generation) — the LLM doesn't
  guess at property details, it's given the actual MongoDB results and asked to
  explain them conversationally. This keeps answers accurate and grounded."
"""

import os
import json
import logging
import httpx
from typing import Optional

logger = logging.getLogger(__name__)

OLLAMA_BASE    = os.getenv("OLLAMA_URL", "http://localhost:11434")
DEFAULT_MODEL  = os.getenv("OLLAMA_MODEL", "llama3.2")
FALLBACK_MODEL = "llama3"
TIMEOUT        = 120


# ── Bank loan schemes data (grounding knowledge) ─────────────────────────────
BANK_SCHEMES = """
HOME LOAN SCHEMES (India, 2024-25):
1. SBI MaxGain: 8.50-9.65% p.a., 30yr tenure, overdraft facility
2. HDFC Home Loan: 8.70-9.95% p.a., 30yr tenure
3. Bank of Baroda: 8.40-10.60% p.a., no prepayment penalty
4. Canara Bank: 8.40-11.25% p.a., good for plot+construction
5. LIC Housing: 8.50-10.75% p.a., Griha Suvidha for women (0.05% off)
6. PMAY Subsidy (first-time buyers only):
   - EWS/LIG (income<6L/yr): 6.5% subsidy on first Rs.6L loan
   - MIG-I (6-12L/yr): 4% subsidy on first Rs.9L loan
   - MIG-II (12-18L/yr): 3% subsidy on first Rs.12L loan
Eligibility: 750+ CIBIL=best rates, 650+=most banks approve, max EMI=40-50% salary
"""


# ── System prompt ─────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are HomeMatch AI — a real estate assistant for Puducherry properties.

RULES:
1. Use ONLY the property data provided in context — never invent prices or details
2. For EMI: use formula EMI = P×r×(1+r)^n/((1+r)^n-1), r=monthly rate, n=months
3. Mention PMAY subsidy when relevant (first-time buyers)
4. Be concise — use bullet points, keep responses under 250 words
5. End with ONE specific next step
6. Indian format: Rs.50,00,000 = Rs.50 Lakhs

Answer questions about: property search, loan eligibility, EMI, bank schemes, 
affordability, investment potential, legal documents, and stamp duty.
"""


# ── Context builder ───────────────────────────────────────────────────────────

def _build_context(
    properties: list,
    user: dict | None,
    prop: dict | None,
    entities: dict,
) -> str:
    """
    Build the grounding context injected into the LLM prompt.
    This is the RAG step — real data from MongoDB becomes LLM context.
    """
    parts = []

    # Current property context (if user is on a property detail page)
    if prop:
        area  = prop.get("area") or prop.get("location", "Puducherry")
        parts.append(f"""
CURRENT PROPERTY BEING VIEWED:
- Title: {prop.get('title', 'N/A')}
- Price: Rs.{prop.get('price', 0):,.0f} ({_lakhs(prop.get('price', 0))})
- Location: {area}, {prop.get('city', 'Puducherry')}
- Type: {prop.get('property_type', 'N/A')}
- Size: {prop.get('size_sqft', 'N/A')} sqft
- Bedrooms: {prop.get('bedrooms', 'N/A')} BHK
- Bathrooms: {prop.get('bathrooms', 'N/A')}
- Age: {prop.get('age_years', 0)} years old
- Furnished: {'Yes' if prop.get('furnished') else 'No'}
- Amenities: {', '.join(prop.get('amenities', [])) or 'None listed'}
- Neighborhood Score: {prop.get('neighborhood_score', 'N/A')}/100
- Seller ID: {str(prop.get('seller_id', 'Not available'))}
""")

    # User profile (for personalized loan/affordability answers)
    if user:
        parts.append(f"""
LOGGED-IN USER PROFILE:
- Name: {user.get('name', 'N/A')}
- Monthly Salary: Rs.{user.get('salary', 0):,.0f}
- Savings: Rs.{user.get('savings', 0):,.0f}
- Existing EMI obligations: Rs.{user.get('existing_loan_emi', 0):,.0f}/month
- Credit Score: {user.get('credit_score', 'N/A')}
- Role: {user.get('role', 'buyer')}
""")

    # Search results (if property search was performed)
    if properties:
        total = len(properties)
        prop_lines = []
        for i, p in enumerate(properties[:5], 1):
            area  = p.get("area") or p.get("location", "Puducherry")
            price = p.get("price", 0)
            prop_lines.append(
                f"  {i}. {p.get('title', 'Property')} in {area} — "
                f"Rs.{price:,.0f} ({_lakhs(price)}) | "
                f"{p.get('size_sqft', '?')} sqft | "
                f"Amenities: {', '.join(p.get('amenities', [])[:3]) or 'None'}"
            )
        parts.append(
            f"\nDATABASE SEARCH RESULTS ({total} total matches):\n"
            + "\n".join(prop_lines)
            + (f"\n  ... and {total - 5} more. Visit Search page for full list." if total > 5 else "")
        )

    # Extracted entities (what the user is asking about)
    entity_parts = []
    if entities.get("budget_max"):    entity_parts.append(f"Budget: Rs.{entities['budget_max']:,.0f} ({_lakhs(entities['budget_max'])})")
    if entities.get("bedrooms"):      entity_parts.append(f"Bedrooms: {entities['bedrooms']} BHK")
    if entities.get("area"):          entity_parts.append(f"Area: {entities['area']}")
    if entities.get("property_type"): entity_parts.append(f"Property type: {entities['property_type']}")
    if entities.get("salary"):        entity_parts.append(f"Mentioned salary: Rs.{entities['salary']:,.0f}")
    if entity_parts:
        parts.append("\nEXTRACTED FROM USER QUERY:\n" + "\n".join(f"  - {e}" for e in entity_parts))

    return "\n".join(parts)


def _lakhs(amount: float) -> str:
    """Convert raw INR to readable lakhs/crore."""
    if amount >= 10_000_000:
        return f"Rs.{amount/10_000_000:.2f} Cr"
    if amount >= 100_000:
        return f"Rs.{amount/100_000:.1f} L"
    return f"Rs.{amount:,.0f}"


# ── Ollama API call ───────────────────────────────────────────────────────────

async def call_ollama_async(
    user_message: str,
    context: str,
    model: str = DEFAULT_MODEL,
    conversation_history: list | None = None,
) -> str:
    """
    Async Ollama API call using httpx — does not block FastAPI's event loop.
    Llama3.2 on CPU takes 30-90s; async ensures other requests stay responsive.
    """
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT + "\n\n" + BANK_SCHEMES + "\n\n" + context
        }
    ]

    if conversation_history:
        messages.extend(conversation_history[-4:])  # last 2 turns only

    messages.append({"role": "user", "content": user_message})

    payload = {
        "model":   model,
        "messages": messages,
        "stream":  False,
        "options": {
            "temperature":  0.3,
            "top_p":        0.9,
            "num_predict":  350,
        }
    }

    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.post(
                f"{OLLAMA_BASE}/api/chat",
                json=payload,
            )
            response.raise_for_status()
            result = response.json()
            return result["message"]["content"].strip()

    except httpx.TimeoutException:
        logger.error(f"[Ollama] Timeout after {TIMEOUT}s for model={model}")
        return (
            "I'm taking a bit long — Llama 3.2 is processing on CPU. "
            "Try a shorter question, or use the Finance Calculator for instant EMI/loan results."
        )
    except Exception as e:
        logger.error(f"[Ollama] Error: {e}")
        return "I encountered an issue. Please try again."


# Keep sync version for compatibility
def call_ollama(user_message, context, model=DEFAULT_MODEL, conversation_history=None):
    import asyncio
    return asyncio.run(call_ollama_async(user_message, context, model, conversation_history))


# ── Main entry point ──────────────────────────────────────────────────────────

async def generate_response(
    user_message: str,
    search_results: list,
    user: dict | None,
    prop: dict | None,
    entities: dict,
    conversation_history: list | None = None,
) -> str:
    """
    Build full context from real data and call the LLM asynchronously.
    RAG pattern: Retrieve (MongoDB) → Augment (inject context) → Generate (LLM)
    """
    context = _build_context(search_results, user, prop, entities)

    if os.getenv("DEBUG", "true").lower() == "true":
        print(f"[ollama] Calling {DEFAULT_MODEL}, context={len(context)} chars")

    return await call_ollama_async(
        user_message=user_message,
        context=context,
        model=DEFAULT_MODEL,
        conversation_history=conversation_history,
    )
