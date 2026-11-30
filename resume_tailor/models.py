"""One strict schema shared by prompting, validation and rendering."""
import hashlib
import json
import unicodedata
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
ID = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_-]{1,80}$")]


def digest(value) -> str:
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="json")
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def stable_id(kind: str, *parts: str) -> str:
    return kind + "_" + digest([unicodedata.normalize("NFC", p) for p in parts])[:24]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Achievement(StrictModel):
    id: ID
    text: Text
    verified: bool = False


class Experience(StrictModel):
    id: ID
    company: Text
    title: Text
    dates: Text
    location: str = ""
    achievements: list[Achievement] = Field(min_length=1, max_length=100)


class Source(StrictModel):
    version: Literal[1] = 1
    name: Text
    contact: list[Text] = Field(default_factory=list, max_length=8)
    skills: list[Text] = Field(default_factory=list, max_length=100)
    education: list[Text] = Field(default_factory=list, max_length=10)
    experiences: list[Experience] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def unique_ids(self):
        ids = [e.id for e in self.experiences]
        ids += [a.id for e in self.experiences for a in e.achievements]
        if len(ids) != len(set(ids)):
            raise ValueError("Source IDs must be globally unique")
        return self


class Claim(StrictModel):
    text: Text
    source_ids: list[ID] = Field(min_length=1, max_length=10)

    @model_validator(mode="after")
    def unique_refs(self):
        if len(self.source_ids) != len(set(self.source_ids)):
            raise ValueError("Duplicate evidence references")
        return self


class Selection(StrictModel):
    experience_id: ID
    bullets: list[Claim] = Field(min_length=1, max_length=12)


class Resume(StrictModel):
    version: Literal[1] = 1
    language: Text = "en"
    summary: list[Claim] = Field(default_factory=list, max_length=2)
    skills: list[Text] = Field(default_factory=list, max_length=30)
    experiences: list[Selection] = Field(min_length=1, max_length=15)


class Rules(StrictModel):
    max_pages: int = Field(default=1, ge=1, le=3)
    max_bullets: int = Field(default=8, ge=1, le=24)
    target_roles: list[Text] = Field(default_factory=lambda: [
        "mid-level backend engineer", "senior backend engineer", "platform engineer"])
    priorities: list[Text] = Field(default_factory=lambda: [
        "backend architecture", "distributed systems", "reliability", "platform automation",
        "operational ownership", "mentoring", "verified quantified impact"])
    language: Text = "en"


class Issue(StrictModel):
    id: str
    severity: Literal["error", "review"]
    code: str
    path: str
    message: str


class Review(StrictModel):
    input_digest: str
    reviewer: Text
    rationale: Text
    approved_issue_ids: list[str]


class Report(StrictModel):
    input_digest: str
    issues: list[Issue]
    approved_issue_ids: list[str] = Field(default_factory=list)

    @property
    def ready(self) -> bool:
        return all(i.severity == "review" and i.id in self.approved_issue_ids for i in self.issues)
