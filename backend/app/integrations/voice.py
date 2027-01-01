"""Outbound AI Voice call trigger webhook adapter compatible with Bolna/Vapi/Exotel.

Passes project pricing, RERA details, and preferred_language to qualify budget/BHK
and propose site-visit slots.
"""

import os
from typing import Any

import httpx

# Voice service configuration
VAPI_API_KEY = os.environ.get("VAPI_API_KEY")
EXOTEL_API_KEY = os.environ.get("EXOTEL_API_KEY")
BOLNA_API_KEY = os.environ.get("BOLNA_API_KEY")


class VoiceCallClient:
    """Client for placing outbound AI voice calls.

    Compatible with multiple voice service providers:
    - Vapi: https://vapi.ai
    - Exotel: https://exotel.in
    - Bolna: https://bolna.ai
    """

    def __init__(self):
        self.vapi_key = VAPI_API_KEY
        self.exotel_key = EXOTEL_API_KEY
        self.bolna_key = BOLNA_API_KEY
        self.provider = self._detect_provider()

    def _detect_provider(self) -> str | None:
        """Detect which voice provider is configured."""
        if self.vapi_key:
            return "vapi"
        if self.exotel_key:
            return "exotel"
        if self.bolna_key:
            return "bolna"
        return None

    def _vapi_headers(self) -> dict[str, str]:
        """Get Vapi authorization headers."""
        if not self.vapi_key:
            return {}
        return {"Authorization": f"Bearer {self.vapi_key}"}

    def _exotel_headers(self) -> dict[str, str]:
        """Get Exotel authorization headers."""
        if not self.exotel_key:
            return {}
        return {"Authorization": f"Bearer {self.exotel_key}"}

    def _bolna_headers(self) -> dict[str, str]:
        """Get Bolna authorization headers."""
        if not self.bolna_key:
            return {}
        return {"x-api-key": self.bolna_key}

    async def place_call(
        self,
        to_phone: str,
        from_phone: str,
        project_name: str,
        pricing: str,
        rera_id: str | None = None,
        preferred_language: str = "en-IN",
        site_visit_slot: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Place an outbound voice call with project qualification info.

        Args:
            to_phone: Recipient phone number in E.164 format
            from_phone: Twilio/voice provider from number
            project_name: Name of the real estate project
            pricing: Project pricing information string
            rera_id: RERA registration ID
            preferred_language: Language code (en-IN, hi-IN, te-IN)
            site_visit_slot: Optional dict with date/time for site visit

        Returns:
            Call initiation response from the voice provider
        """
        # Dry-run mode: if no API keys are set, simulate success
        if not self.provider:
            return {
                "call_sid": "dry_run_call_sid",
                "status": "initiated",
                "provider": "dry_run",
                "message": "Voice call dry-run mode - no API keys configured",
            }

        call_data = {
            "to": to_phone,
            "from": from_phone,
            "project_name": project_name,
            "pricing": pricing,
            "language": preferred_language,
        }

        if rera_id:
            call_data["rera_id"] = rera_id

        if site_visit_slot:
            call_data["site_visit_slot"] = site_visit_slot

        if self.provider == "vapi":
            return await self._place_vapi_call(call_data)
        elif self.provider == "exotel":
            return await self._place_exotel_call(call_data)
        elif self.provider == "bolna":
            return await self._place_bolna_call(call_data)
        else:
            raise ValueError(
                "No voice provider configured (Vapi, Exotel, or Bolna)"
            )

    async def _place_vapi_call(self, call_data: dict[str, Any]) -> dict[str, Any]:
        """Place call via Vapi API."""
        url = "https://api.vapi.ai/call"
        headers = self._vapi_headers()
        try:
            response = await httpx.AsyncClient().post(url, headers=headers, json=call_data)
            response.raise_for_status()
            return response.json()
        except (httpx.RequestError, httpx.HTTPStatusError) as e:
            return {"error": str(e), "status": "failed"}

    async def _place_exotel_call(self, call_data: dict[str, Any]) -> dict[str, Any]:
        """Place call via Exotel API."""
        url = "https://api.exotel.in/v1/Calls/initiate"
        headers = self._exotel_headers()
        try:
            response = await httpx.AsyncClient().post(url, headers=headers, json=call_data)
            response.raise_for_status()
            return response.json()
        except (httpx.RequestError, httpx.HTTPStatusError) as e:
            return {"error": str(e), "status": "failed"}

    async def _place_bolna_call(self, call_data: dict[str, Any]) -> dict[str, Any]:
        """Place call via Bolna API."""
        url = "https://api.bolna.ai/v1/calls/outbound"
        headers = self._bolna_headers()
        try:
            response = await httpx.AsyncClient().post(url, headers=headers, json=call_data)
            response.raise_for_status()
            return response.json()
        except (httpx.RequestError, httpx.HTTPStatusError) as e:
            return {"error": str(e), "status": "failed"}


# Global client instance
_client: VoiceCallClient | None = None


def get_voice_client() -> VoiceCallClient:
    """Get or create the global Voice call client instance."""
    global _client
    if _client is None:
        _client = VoiceCallClient()
    return _client


def place_voice_call(
    to_phone: str,
    from_phone: str,
    project_name: str,
    pricing: str,
    rera_id: str | None = None,
    preferred_language: str = "en-IN",
    site_visit_slot: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Place an outbound voice call (test-compatible wrapper).

    Wrapper around VoiceCallClient.place_call() for test imports.
    """
    import asyncio
    client = get_voice_client()
    return asyncio.run(
        client.place_call(
            to_phone=to_phone,
            from_phone=from_phone,
            project_name=project_name,
            pricing=pricing,
            rera_id=rera_id,
            preferred_language=preferred_language,
            site_visit_slot=site_visit_slot,
        )
    )