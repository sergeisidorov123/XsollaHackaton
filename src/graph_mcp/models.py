from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class Error(BaseModel):
    error: str = Field(..., description="Error message from the graph API")
    available: list[str] | None = Field(
        None,
        description="Allowed values for the request parameters, if present",
    )
    filterable_fields: list[str] | None = Field(
        None,
        description="Valid filter field names for the endpoint",
    )


class ListEnvelope(BaseModel, Generic[T]):
    count: int
    limit: int
    offset: int
    next_cursor: str | None = None
    items: list[T]


class MetricRow(BaseModel):
    key: str
    value: float


class MetricAggregate(BaseModel):
    measure: str
    group_by: str
    total: float
    rows: list[MetricRow]


class NodeBase(BaseModel):
    id: str

    model_config = {
        "extra": "ignore",
    }


class Employee(NodeBase):
    name: str
    email: str
    title: str
    grade: str
    location: str
    hired_at: str
    fte: float | None = None


class Department(NodeBase):
    name: str


class Project(NodeBase):
    title: str
    status: str
    priority: str | None = None
    started_at: str | None = None
    target_date: str | None = None


class Skill(NodeBase):
    name: str
    category: str | None = None


class Product(NodeBase):
    title: str
    kind: str | None = None
    genre: str | None = None
    platform: str | None = None
    status: str | None = None
    price_usd: float | None = None
    released_at: str | None = None


class Publisher(NodeBase):
    name: str
    country: str | None = None
    tier: str | None = None
    founded_year: int | None = None


class Relationship(BaseModel):
    from_id: str = Field(..., alias="from")
    to_id: str = Field(..., alias="to")
    props: dict[str, Any] | None = None

    model_config = {
        "extra": "ignore",
    }


class GraphApiError(Exception):
    def __init__(
        self,
        status_code: int,
        error: str,
        available: list[str] | None = None,
        filterable_fields: list[str] | None = None,
    ) -> None:
        super().__init__(error)
        self.status_code = status_code
        self.error = error
        self.available = available or []
        self.filterable_fields = filterable_fields or []

    def __str__(self) -> str:
        return f"{self.error} (status={self.status_code})"
