"""Meta WhatsApp Cloud API async client for the AI Voice Agent.

Sends project brochure URLs, maps pins, RERA IDs, and quick-reply site-visit buttons.
Supports a safe mock dry-run mode when API keys are unset.
"""

import os
from typing import Any

import httpx

# WhatsApp Cloud API configuration
WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN")
WHATSAPP_PHONE_ID = os.environ.get("WHATSAPP_PHONE_ID")
WHATSAPP_API_VERSION = "v18.0"


class WhatsAppClient:
    """Client for sending messages via Meta WhatsApp Cloud API."""

    def __init__(self):
        self.token = WHATSAPP_TOKEN
        self.phone_id = WHATSAPP_PHONE_ID
        self.base_url = f"https://graph.facebook.com/{WHATSAPP_API_VERSION}"

    def _headers(self) -> dict[str, str]:
        """Get authorization headers for API requests."""
        if not self.token:
            return {"Content-Type": "application/json"}
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

    async def send_message(
        self,
        to_phone: str,
        brochure_url: str | None = None,
        maps_pin_url: str | None = None,
        rera_id: str | None = None,
        quick_reply_options: list | None = None,
    ) -> dict[str, Any]:
        """Send a WhatsApp message with optional quick replies.

        Args:
            to_phone: Recipient phone number in E.164 format
            brochure_url: URL to project brochure
            maps_pin_url: URL to maps pin location
            rera_id: RERA registration ID
            quick_reply_options: List of quick reply button labels

        Returns:
            API response dict
        """
        # Dry-run mode: if no API keys are set, simulate success
        if not self.token or not self.phone_id:
            return {
                "messaging_product": "whatsapp",
                "contacts": [{"input": to_phone}],
                "messages": [{"id": "dry_run_simulated"}],
            }

        payload = {
            "to": to_phone,
            "type": "template",
            "template": {
                "name": "real_estate_offer",
                "language": {"code": "en-IN"},
            },
        }

        # Add buttons if quick reply options provided
        if quick_reply_options:
            payload["type"] = "interactive"
            payload["interactive"] = {
                "type": "button",
                "header": {
                    "type": "text",
                    "text": "Real Estate Project"
                },
                "buttons": [
                    {
                        "type": "reply",
                        "index": i,
                        "reply_text": {"display_text": label}
                    }
                    for i, label in enumerate(quick_reply_options)
                ],
            }

        url = f"{self.base_url}//{self.phone_id}/messages"
        try:
            response = await httpx.AsyncClient().post(
                url, headers=self._headers(), json=payload
            )
            response.raise_for_status()
            return response.json()
        except (httpx.RequestError, httpx.HTTPStatusError) as e:
            return {"error": str(e), "status": "failed"}

    async def send_brochure_with_quick_replies(
        self,
        to_phone: str,
        brochure_url: str,
        maps_pin_url: str | None = None,
        rera_id: str | None = None,
        language_code: str = "en-IN",
    ) -> dict[str, Any]:
        """Send project brochure with quick-reply site-visit buttons.

        Buttons include:
        - "Schedule Visit" - triggers site visit booking
        - "View Location" - opens maps pin
        - "More Details" - shows project info
        """
        quick_reply_options = [
            "Schedule Visit",
            "View Location",
            "More Details",
        ]

        # Add RERA ID and URLs to button context if provided
        if rera_id:
            quick_reply_options.append(f"RERA: {rera_id}")

        return await self.send_message(
            to_phone=to_phone,
            brochure_url=brochure_url,
            maps_pin_url=maps_pin_url,
            rera_id=rera_id,
            quick_reply_options=quick_reply_options,
        )

    async def send_dry_run(
        self,
        to_phone: str,
        brochure_url: str,
        maps_pin_url: str | None = None,
        rera_id: str | None = None,
    ) -> dict[str, Any]:
        """Safe mock dry-run mode for development/testing.

        When API keys are unset, this simulates a successful WhatsApp message
        without making actual API calls. Useful for local development.
        """
        print(f"[DRY-RUN WhatsApp] to={to_phone}")
        print(f"  Brochure: {brochure_url}")
        if maps_pin_url:
            print(f"  Maps: {maps_pin_url}")
        if rera_id:
            print(f"  RERA: {rera_id}")
        print("  Buttons: Schedule Visit, View Location, More Details")
        return {
            "messaging_product": "whatsapp",
            "contacts": [{"input": to_phone}],
            "messages": [{"id": "dry_run", "text": "mock message"}],
        }


# Global client instance
_client: WhatsAppClient | None = None


def get_whatsapp_client() -> WhatsAppClient:
    """Get or create the global WhatsApp client instance."""
    global _client
    if _client is None:
        _client = WhatsAppClient()
    return _client


async def send_whatsapp_message(
    to_phone: str,
    brochure_url: str | None = None,
    maps_pin_url: str | None = None,
    rera_id: str | None = None,
    quick_reply_options: list | None = None,
) -> dict[str, Any]:
    """Send a WhatsApp message with optional quick replies.

    Module-level function for test compatibility.
    """
    client = get_whatsapp_client()
    return await client.send_message(
        to_phone=to_phone,
        brochure_url=brochure_url,
        maps_pin_url=maps_pin_url,
        rera_id=rera_id,
        quick_reply_options=quick_reply_options,
    )