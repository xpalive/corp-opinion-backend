from typing import Annotated

from fastapi import Depends

from backend.app.analyzer.analyzer_service import AnalyzerService


def get_analyzer_serv() -> AnalyzerService:
    return AnalyzerService()


DependsAnalyzerService = Annotated[AnalyzerService, Depends(get_analyzer_serv)]
