"""Celery tasks for the AI Voice Agent speed-to-lead pipeline.

Triggers WhatsApp + Voice outreach immediately on new lead creation,
writes CallLog records, and stamps Lead.first_contacted_at.
"""

import os
import asyncio
from datetime import datetime, timezone
from typing import Optional

from celery import Celery
from sqlmodel import Session, select
from ..api.deps import get_session
from ..models.entities import Lead, CallLog, SiteVisit, Project
from ..integrations.whatsapp import send_whatsapp_message, get_whatsapp_client
from ..integrations.voice import place_voice_call, get_voice_client
from ..integrations.ai import analyze_intent, extract_budget_bhk_from_text, should_auto_book_site_visit, create_site_visit_from_analysis


# Celery app configuration
celery_app = Celery(
    "tasks",
    broker=os.environ.get("CELERY_BROKER_URL", "redis://localhost:6379/0"),
    backend=os.environ.get("CELERY_RESULT_BACKEND", "redis://localhost:6379/0"),
)


@celery_app.task(name="remo.health_check")
def health_check():
    """Health check task for monitoring."""
    return {"status": "ok"}


@celery_app.task(name="remo.process_new_lead_speed_to_lead")
def process_new_lead_speed_to_lead(lead_id: int, tenant_id: int):
    """Process a new lead for speed-to-lead outreach.

    This task:
    1. Fetches the lead from the database
    2. Creates a CallLog record
    3. Sends WhatsApp message with project details
    4. Places an outbound AI voice call
    5. Stamps Lead.first_contacted_at
    6. Optionally auto-books a SiteVisit based on AI intent analysis

    Args:
        lead_id: The ID of the lead to process
        tenant_id: The tenant ID for multi-tenant isolation
    """
    import logging
    logger = logging.getLogger(__name__)

    # Get database session
    session = get_session()

    try:
        # 1. Fetch the lead
        lead = get_lead(session, tenant_id, lead_id)
        if not lead:
            logger.error(f"Lead {lead_id} not found for tenant {tenant_id}")
            return {"status": "error", "detail": "Lead not found"}

        logger.info(f"Processing speed-to-lead for lead {lead_id}")

        # 2. Stamp first_contacted_at
        lead = update_lead(
            session,
            tenant_id=lead.tenant_id,
            lead_id=lead.id,
            first_contacted_at=datetime.now(timezone.utc),
        )

        # 3. Create a CallLog record for the initial contact
        create_call_log(
            session,
            tenant_id=lead.tenant_id,
            lead_id=lead.id,
            transcript=f"Speed-to-lead outbound contact for project",
            ai_intent_score=0,  # Will be updated when call response comes in
        )

        # 4. Send WhatsApp message with project details
        whatsapp_client = get_whatsapp_client()
        phone = lead.phone or ""
        if phone:
            whatsapp_result = asyncio.run(
                whatsapp_client.send_brochure_with_quick_replies(
                    to_phone=phone,
                    brochure_url=lead.project.brochure_url if lead.project else "",
                    maps_pin_url=lead.project.maps_pin_url if lead.project else None,
                    rera_id=lead.project.rera_id if lead.project else None,
                    language_code=lead.preferred_language or "en-IN",
                )
            )
            logger.info(f"WhatsApp message sent to lead {lead_id}: {whatsapp_result}")

        # 5. Place outbound voice call
        voice_client = get_voice_client()
        if voice_client.provider:
            # Get project details for the call
            project_name = lead.project.name if lead.project else "Real Estate Project"
            pricing = lead.project.description or "Pricing available on request"
            rera_id = lead.project.rera_id if lead.project else None

            # Build site visit slot if we have a preferred language
            site_visit_slot = None
            if lead.preferred_language in ["hi-IN", "te-IN"]:
                # For Indian languages, propose a slot
                from datetime import timedelta
                site_visit_slot = {
                    "date": (datetime.now(timezone.utc) + timedelta(days=3)).strftime("%Y-%m-%d"),
                    "time_slot": "10:00-12:00",
                }

            asyncio.run(
                voice_client.place_call(
                    to_phone=phone,
                    from_phone=os.environ.get("TWILIO_FROM_NUMBER", "+1234567890"),
                    project_name=project_name,
                    pricing=pricing,
                    rera_id=rera_id,
                    preferred_language=lead.preferred_language or "en-IN",
                    site_visit_slot=site_visit_slot,
                )
            )
            logger.info(f"Voice call initiated to lead {lead_id}")

        # 6. Analyze intent and potentially auto-book SiteVisit
        # In a real scenario, we'd have transcript data from the call/WhatsApp reply
        # For now, use a basic analysis
        ai_result = analyze_intent("")
        auto_booked = create_site_visit_from_analysis(
            session,
            tenant_id=lead.tenant_id,
            lead_id=lead.id,
            ai_result=ai_result,
        )

        if auto_booked:
            logger.info(f"Auto-booked SiteVisit for lead {lead_id}: {auto_booked}")

        # Commit all changes
        session.commit()

        return {
            "status": "completed",
            "lead_id": lead_id,
            "first_contacted_at": lead.first_contacted_at,
            "whatsapp_sent": bool(phone),
            "voice_call_initiated": voice_client.provider is not None,
            "auto_booked_site_visit": auto_booked is not None,
        }

    except Exception as e:
        logger.error(f"Error processing speed-to-lead for lead {lead_id}: {e}")
        session.rollback()
        raise
    finally:
        session.close()


def get_lead(session: Session, tenant_id: int, lead_id: int) -> Optional[Lead]:
    """Fetch a lead scoped to tenant."""
    statement = select(Lead).where(
        Lead.id == lead_id, Lead.tenant_id == tenant_id
    )
    return session.exec(statement).first()


def update_lead(
    session: Session,
    tenant_id: int,
    lead_id: int,
    **updates,
) -> Lead:
    """Update a lead's fields."""
    lead = get_lead(session, tenant_id, lead_id)
    if not lead:
        return None
    for key, value in updates.items():
        setattr(lead, key, value)
    session.add(lead)
    session.commit()
    session.refresh(lead)
    return lead


def create_call_log(
    session: Session,
    tenant_id: int,
    lead_id: int,
    transcript: Optional[str] = None,
    duration_seconds: Optional[int] = None,
    ai_intent_score: Optional[int] = None,
) -> CallLog:
    """Create a new call log."""
    call_log = CallLog(
        lead_id=lead_id,
        transcript=transcript,
        duration_seconds=duration_seconds,
        ai_intent_score=ai_intent_score,
        tenant_id=tenant_id,
    )
    session.add(call_log)
    session.commit()
    session.refresh(call_log)
    return call_log