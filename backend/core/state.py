from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from rag.eligibility import CallerProfile


class TranscriptEntry(BaseModel):
    role: Literal["user", "model", "system"]
    text: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class CallSessionState(BaseModel):
    session_id: str
    language: str = "hi-IN"
    caller_profile: CallerProfile = Field(
        default_factory=lambda: CallerProfile(
            state="",
            age=None,
            annual_income=None,
            gender=None,
            category=None,
            is_bpl=False,
        )
    )
    need_summary: str = ""
    matched_schemes: list[dict[str, Any]] = Field(default_factory=list)
    transcript_history: list[TranscriptEntry] = Field(default_factory=list)
    escalation_needed: bool = False
    call_status: Literal["active", "completed", "escalated"] = "active"

    def append_transcript(self, role: Literal["user", "model", "system"], text: str) -> None:
        if text.strip():
            self.transcript_history.append(TranscriptEntry(role=role, text=text.strip()))

    def update_profile(
        self,
        state: str | None = None,
        age: int | None = None,
        annual_income: int | None = None,
        gender: str | None = None,
        category: str | None = None,
        is_bpl: bool | None = None,
    ) -> None:
        if state:
            self.caller_profile.state = state.strip()
        if age is not None:
            self.caller_profile.age = age
        if annual_income is not None:
            self.caller_profile.annual_income = annual_income
        if gender:
            self.caller_profile.gender = gender.strip()
        if category:
            self.caller_profile.category = category.strip()
        if is_bpl is not None:
            self.caller_profile.is_bpl = is_bpl
