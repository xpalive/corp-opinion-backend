from typing import Annotated

from fastapi import Depends

from backend.app.prompt.prompt_service import PromptService


def get_prompt_serv() -> PromptService:
    return PromptService()


DependsPromptService = Annotated[PromptService, Depends(get_prompt_serv)]
