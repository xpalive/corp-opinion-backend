from typing import Annotated

from fastapi import Depends

from backend.app.post_analyzer.post_analyzer_service import PostAnalyzerService


def get_post_analyzer_serv() -> PostAnalyzerService:
    return PostAnalyzerService()


DependsPostAnalyzerService = Annotated[
    PostAnalyzerService, Depends(get_post_analyzer_serv)
]
