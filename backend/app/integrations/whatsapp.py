from app.core.config import settings
class WhatsAppAdapter:
    async def send_message(self,recipient:str,message:str)->dict:
        if not settings.mock_mode: raise RuntimeError("Real WhatsApp adapter is not configured")
        return {"provider":"mock","status":"accepted","recipient":recipient,"message":message}
