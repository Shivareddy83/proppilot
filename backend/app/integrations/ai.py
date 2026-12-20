from app.core.config import settings
class AIAdapter:
    async def generate(self,prompt:str)->dict:
        if not settings.mock_mode: raise RuntimeError("Real AI adapter is not configured")
        return {"provider":"mock","output":f"Mock response for: {prompt[:200]}"}
