from app.core.config import settings
class VoiceAdapter:
    async def initiate_call(self,phone_number:str)->dict:
        if not settings.mock_mode: raise RuntimeError("Real voice adapter is not configured")
        return {"provider":"mock","status":"queued","phone_number":phone_number}
