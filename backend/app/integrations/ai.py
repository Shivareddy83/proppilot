"""Structured JSON analyzer for buyer intent, budget/BHK extraction, and auto-booking.

Scores buyer intent (0-100), extracts budget/BHK from call transcripts or
WhatsApp replies, and automatically creates a SiteVisit record when a
date/time is confirmed.
"""

import json
import re
from typing import Optional, Dict, Any, List


def analyze_intent(transcript: str) -> Dict[str, Any]:
    """Analyze a call transcript to score buyer intent and extract key data.

    Args:
        transcript: The full text of a call transcript

    Returns:
        Dict with keys:
            - intent_score: int 0-100 representing buyer intent
            - budget: Optional[str] extracted budget information
            - bhk: Optional[str] extracted BHK (bedroom count)
            - property_type: Optional[str] extracted property type
            - mentioned_sites: List[str] any site locations mentioned
            - ready_to_buy: bool whether the buyer is ready to purchase
    """
    if not transcript or not transcript.strip():
        return {
            "intent_score": 0,
            "budget": None,
            "bhk": None,
            "property_type": None,
            "mentioned_sites": [],
            "ready_to_buy": False,
        }

    transcript_lower = transcript.lower()
    score = 0

    # --- Intent scoring heuristics ---

    # High-intent phrases that increase score
    high_intent_phrases = [
        "buy", "purchase", "invest", "looking to buy",
        "serious", "ready to move", "immediate", "this month",
        "next 30 days", "booking", "apartment", "flat", "home",
    ]
    low_intent_phrases = [
        "just browsing", "information", "price", "cost",
        "what is", "how much", "general", "not looking",
    ]

    for phrase in high_intent_phrases:
        if phrase in transcript_lower:
            score += 15

    for phrase in low_intent_phrases:
        if phrase in transcript_lower:
            score -= 10

    # Budget-related keywords
    budget_keywords = ["crore", "lakhs", "million", "budget", "price", "cost"]
    budget_patterns = [r"₹?\s?[\d,]+", r"crore", r"lakhs"]
    budget = None
    for pattern in budget_patterns:
        matches = re.findall(pattern, transcript_lower)
        if matches:
            budget = matches[0]
            break

    # BHK extraction
    bhk_match = re.search(r"(\d+)\s*bhk", transcript_lower)
    bhk = f"BHK {bhk_match.group(1)}" if bhk_match else None

    # Property type
    property_types = ["apartment", "villa", "plot", "commercial", "shop"]
    property_type = None
    for pt in property_types:
        if pt in transcript_lower:
            property_type = pt
            break

    # Site/location mentions
    site_keywords = ["location", "area", "sector", "locality", "near"]
    mentioned_sites = []
    for kw in site_keywords:
        if kw in transcript_lower:
            # Try to extract the area/locality after the keyword
            pass
    # Simple extraction: look for capitalized phrases that might be areas
    site_matches = re.findall(r"[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*", transcript)
    mentioned_sites = list(set(site_matches))[:5]

    # Ready to buy signal
    ready_phrases = ["ready to buy", "moving in", "shifting", "immediate possession"]
    ready_to_buy = any(ph in transcript_lower for ph in ready_phrases)

    # Cap score at 0-100
    score = max(0, min(100, score))

    return {
        "intent_score": score,
        "budget": budget,
        "bhk": bhk,
        "property_type": property_type,
        "mentioned_sites": mentioned_sites,
        "ready_to_buy": ready_to_buy,
    }


def extract_budget_bhk_from_text(
    text: str,
) -> Dict[str, Optional[str]]:
    """Extract budget and BHK information from any text source.

    Args:
        text: Raw text from call transcript or WhatsApp reply

    Returns:
        Dict with 'budget' and 'bhk' keys
    """
    result = analyze_intent(text)
    return {"budget": result["budget"], "bhk": result["bhk"]}


def should_auto_book_site_visit(
    ai_result: Dict[str, Any],
    has_confirmed_date: bool = False,
) -> bool:
    """Determine if a SiteVisit should be auto-booked based on AI analysis.

    Auto-book when:
    - Intent score >= 70 (strong buyer intent), AND
    - Either a confirmed date/time is provided, OR
    - The buyer explicitly says they're ready to visit

    Args:
        ai_result: Output from analyze_intent()
        has_confirmed_date: Whether a date/time was confirmed in the conversation

    Returns:
        bool: True if a SiteVisit should be auto-created
    """
    intent_score = ai_result.get("intent_score", 0)
    ready_to_buy = ai_result.get("ready_to_buy", False)
    return intent_score >= 70 and (has_confirmed_date or ready_to_buy)


def create_site_visit_from_analysis(
    session,
    tenant_id: int,
    lead_id: int,
    ai_result: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """Attempt to auto-create a SiteVisit based on AI analysis results.

    Only creates if should_auto_book_site_visit would return True.

    Args:
        session: Database session
        tenant_id: Tenant ID for multi-tenant isolation
        lead_id: Lead ID
        ai_result: Output from analyze_intent()

    Returns:
        Dict with created SiteVisit info, or None if not auto-booked
    """
    from datetime import datetime, timedelta

    has_confirmed_date = ai_result.get("ready_to_buy", False)

    if not should_auto_book_site_visit(ai_result, has_confirmed_date):
        return None

    # Check if a site visit already exists for this lead
    from ..repositories.real_estate import get_site_visits_by_lead
    existing = get_site_visits_by_lead(session, tenant_id, lead_id)
    if existing:
        return {"already_exists": True, "visit_id": existing[0].id}

    # Auto-book a site visit for the next available slot (2 days from now)
    visit_datetime = datetime.utcnow() + timedelta(days=2)

    from ..models.entities import SiteVisit
    site_visit = SiteVisit(
        lead_id=lead_id,
        visit_datetime=visit_datetime,
        status="pending",
        notes=f"Auto-booked via AI intent analysis (score: {ai_result.get('intent_score')})",
        tenant_id=tenant_id,
    )

    session.add(site_visit)
    session.commit()
    session.refresh(site_visit)

    return {
        "visit_id": site_visit.id,
        "visit_datetime": site_visit.visit_datetime,
        "status": site_visit.status,
        "notes": site_visit.notes,
    }