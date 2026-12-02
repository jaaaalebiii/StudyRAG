
from typing import Literal
from pydantic import BaseModel


class RankingItem(BaseModel):

    chunk_number: int
    relevance_reason: str


class RerankingOutput(BaseModel):

    rankings: list[RankingItem]


class SufficiencyOutput(BaseModel):

    sufficient: bool
    reason: str


class AnswerSectionOutput(BaseModel):

    text: str
    source_ids: list[str]


class AnswerOutput(BaseModel):

    status: Literal["answered", "abstained"]
    sections: list[AnswerSectionOutput]


class QueryRewriteOutput(BaseModel):

    standalone_query: str
    reason: str
