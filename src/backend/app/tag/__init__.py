from typing import Annotated

from fastapi import Depends

from backend.app.tag.tag_service import TagService


def get_tag_serv() -> TagService:
    return TagService()


DependsTagService = Annotated[TagService, Depends(get_tag_serv)]
