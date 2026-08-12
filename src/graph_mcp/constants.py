"""Static metadata about the graph API: node/relationship inventory and enums.

Source of truth is ``openapi.json``. ``CORE_*`` are wired to the real API in the MVP;
everything else is served by the mock layer until promoted (see PLAN.md).
"""

from __future__ import annotations

from typing import NamedTuple


class RelMeta(NamedTuple):
    rel_type: str  # Neo4j relationship type, e.g. "REPORTS_TO"
    src: str  # source node label
    dst: str  # destination node label
    has_props: bool


# --- Full inventory (path segment -> label) --------------------------------
ALL_NODE_TYPES: dict[str, str] = {
    "employees": "Employee",
    "departments": "Department",
    "projects": "Project",
    "skills": "Skill",
    "tech-stacks": "TechStack",
    "certificates": "Certificate",
    "open-positions": "OpenPosition",
    "repositories": "Repository",
    "absences": "Absence",
    "products": "Product",
    "publishers": "Publisher",
    "metrics": "MetricDaily",
    "accounts": "Account",
    "orders": "Order",
    "payments": "Payment",
    "reviews": "Review",
    "comments": "Comment",
    "tickets": "Ticket",
}

ALL_REL_TYPES: dict[str, RelMeta] = {
    "reports-to": RelMeta("REPORTS_TO", "Employee", "Employee", False),
    "works-in": RelMeta("WORKS_IN", "Employee", "Department", False),
    "has-skill": RelMeta("HAS_SKILL", "Employee", "Skill", True),
    "contributes-to": RelMeta("CONTRIBUTES_TO", "Employee", "Project", True),
    "mentors": RelMeta("MENTORS", "Employee", "Employee", True),
    "specializes-in": RelMeta("SPECIALIZES_IN", "Employee", "TechStack", False),
    "earned": RelMeta("EARNED", "Employee", "Certificate", True),
    "maintains": RelMeta("MAINTAINS", "Employee", "Repository", False),
    "away": RelMeta("AWAY", "Employee", "Absence", False),
    "owns": RelMeta("OWNS", "Department", "Project", False),
    "delivers": RelMeta("DELIVERS", "Project", "Product", False),
    "needs": RelMeta("NEEDS", "Project", "OpenPosition", False),
    "needs-skill": RelMeta("NEEDS_SKILL", "OpenPosition", "Skill", True),
    "requires-skill": RelMeta("REQUIRES_SKILL", "Project", "Skill", True),
    "uses-technology": RelMeta("USES_TECHNOLOGY", "Project", "TechStack", False),
    "has-repo": RelMeta("HAS_REPO", "Project", "Repository", False),
    "depends-on": RelMeta("DEPENDS_ON", "Repository", "Repository", False),
    "prerequisite-of": RelMeta("PREREQUISITE_OF", "Skill", "Skill", False),
    "publishes": RelMeta("PUBLISHES", "Publisher", "Product", False),
    "has-metric": RelMeta("HAS_METRIC", "Product", "MetricDaily", False),
    "placed": RelMeta("PLACED", "Account", "Order", False),
    "contains": RelMeta("CONTAINS", "Order", "Product", True),
    "paid-with": RelMeta("PAID_WITH", "Order", "Payment", False),
    "wrote-review": RelMeta("WROTE_REVIEW", "Account", "Review", False),
    "reviews": RelMeta("REVIEWS", "Review", "Product", False),
    "opened": RelMeta("OPENED", "Account", "Ticket", False),
    "concerns": RelMeta("CONCERNS", "Ticket", "Product", False),
    "assigned-to": RelMeta("ASSIGNED_TO", "Ticket", "Employee", False),
    "has-comment": RelMeta("HAS_COMMENT", "Ticket", "Comment", False),
}

# --- MVP core (wired to the real API) --------------------------------------
CORE_NODE_TYPES: tuple[str, ...] = (
    "employees",
    "departments",
    "projects",
    "skills",
    "products",
    "publishers",
)

CORE_REL_TYPES: tuple[str, ...] = (
    "reports-to",
    "works-in",
    "has-skill",
    "contributes-to",
    "publishes",
    "delivers",
)

# --- Enums (from openapi.json) ---------------------------------------------
MEASURES: tuple[str, ...] = ("active_users", "installs", "revenue_usd", "crashes", "refunds")
GROUP_BY: tuple[str, ...] = ("day", "product_id")
SKILL_LEVELS: tuple[str, ...] = ("Beginner", "Intermediate", "Advanced", "Expert")

# Default page size for tools (lower than the API's 500 to protect the LLM context).
DEFAULT_TOOL_LIMIT = 50
