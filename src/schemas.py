from pydantic import BaseModel
from typing import Literal

class Incident(BaseModel):
    incident_id: int
    organization: str
    timestamp_start: str
    timestamp_end: str
    what_happened: str
    contributing_factors: list[str]
    what_went_right: list[str]
    what_went_wrong: list[str]
    lessons_learned: list[str]
    actionable_suggestions: list[str]
    severity: Literal["high", "medium", "low"]
    confidence: float

class Result(BaseModel):
    incidents: list[Incident]

DEFAULT_FIELD_LABELS = {
    "organization": "Organization",
    "what_happened": "What Happened",
    "contributing_factors": "Contributing Factors",
    "what_went_right": "What Went Right",
    "what_went_wrong": "What Went Wrong",
    "lessons_learned": "Lessons Learned",
    "actionable_suggestions": "Actionable Suggestions",
    "severity": "Severity",
    "confidence": "Confidence",
}

class ResultStore(Result):
    id: str
    filename: str
    google_id: str | None
    source: Literal['yt','video']
    model: str
    media_resolution: str
    metadata: dict
    field_labels: dict = DEFAULT_FIELD_LABELS
    created_at: str | None = None