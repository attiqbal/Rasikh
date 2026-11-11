"""Rubric, judgement and result types. Pure data, no I/O."""

from typing import Literal

from pydantic import BaseModel, Field, model_validator

MARKING_METHOD_VERSION = "essay-marks-v1"


class RubricPoint(BaseModel):
    """One single-idea mark. Written by Examutor, never copied from an official guideline."""

    id: str
    kind: Literal["numeric", "concept"]
    points: int = Field(ge=1)
    description: str  # what the point rewards, in our own words
    item: str = "1"  # sub-part of the question this point belongs to
    # numeric points
    value: float | None = None
    tolerance: float = 0.0  # absolute, in the unit the answer is expressed in
    percent: bool = False  # the value is a percentage (5.25 means 5.25% = 0.0525)
    bare_number_full_credit: bool = False  # a correct number alone earns every point of the item
    # concept points
    requires: str | None = None  # only counts if this point was earned (determination -> reason)
    group: str | None = None  # list-type questions: points share a group
    # method points reward correct working when the final number is wrong
    method: bool = False

    @model_validator(mode="after")
    def _check(self) -> "RubricPoint":
        if self.kind == "numeric" and self.value is None:
            raise ValueError(f"numeric point {self.id} needs a value")
        return self


class Rubric(BaseModel):
    rubric_id: str
    command_word: str
    points: list[RubricPoint]
    # list questions ("give two reasons"): only the first N judged items in a group are counted
    group_limits: dict[str, int] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check(self) -> "Rubric":
        ids = [p.id for p in self.points]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate rubric point ids")
        for p in self.points:
            if p.requires and p.requires not in ids:
                raise ValueError(f"{p.id} requires unknown point {p.requires}")
        return self

    @property
    def max_points(self) -> int:
        return sum(p.points for p in self.points)


class Judgement(BaseModel):
    """A marker's verdict on one prose point. `evidence` must be quoted from the answer."""

    point_id: str
    awarded: bool
    evidence: str = ""
    contradicted: bool = False  # the answer also states the opposite
    position: int = 0  # order of the matching statement in the answer, for list limits


class PointResult(BaseModel):
    point_id: str
    awarded: bool
    points: int
    reason: str  # "number matches", "evidence quoted", "no evidence", "markers disagreed", ...
    evidence: str = ""
    uncertain: bool = False


class MarkResult(BaseModel):
    rubric_id: str
    method_version: str = MARKING_METHOD_VERSION
    marker_versions: list[str]
    total: int
    max_points: int
    results: list[PointResult]
    uncertain: bool = False
    label: str = "Practice mark, not an official CFA Institute grade"
