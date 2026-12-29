from backend.app.agent.ds_agent.analyzers.registry import (
    AnalyzerDefinition,
    register_analyzer,
)
from backend.app.agent.ds_agent.opinion_analyzer import OpinionAnalyzer
from backend.app.agent.ds_agent.prompts import OPINION_ANALYZER_SYSTEM_PROMPT


class DefaultOpinionAnalyzer(OpinionAnalyzer):
    """默认企业舆情分析器"""

    system_prompt = OPINION_ANALYZER_SYSTEM_PROMPT


register_analyzer(
    AnalyzerDefinition(
        key="default",
        name="默认企业舆情分析器",
        analyzer_cls=DefaultOpinionAnalyzer,
    )
)
