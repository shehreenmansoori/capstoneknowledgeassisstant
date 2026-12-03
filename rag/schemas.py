from pydantic import BaseModel, Field
from typing import List, Optional, Any


class Source(BaseModel):
    source_number: int
    content: str
    metadata: Optional[dict[str, Any]] = None


class AskRequest(BaseModel):
    query: str = Field(min_length=1)
    session_id: str = Field(min_length=1)
    enable_web_search: bool = False


class AskResponse(BaseModel):
    session_id: str
    answer: str
    sources: list
    used_web_search: bool


class SessionResponse(BaseModel):
    session_id: str