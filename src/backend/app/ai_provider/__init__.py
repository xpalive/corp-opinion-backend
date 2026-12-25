from typing import Annotated

from fastapi import Depends

from backend.app.ai_provider.ai_provider_service import AiProviderService


def get_ai_provider_serv() -> AiProviderService:
    return AiProviderService()


DependsAiProviderService = Annotated[AiProviderService, Depends(get_ai_provider_serv)]
