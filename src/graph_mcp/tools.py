from __future__ import annotations

from typing import Any, Literal

from fastmcp import FastMCP

from . import service


def register_all(mcp: FastMCP) -> None:
    @mcp.tool
    async def get_graph_schema() -> Any:
        """Return node and relationship types from the graph schema."""
        return await service.get_graph_schema()

    @mcp.tool
    async def get_graph_stats() -> Any:
        """Return counts for nodes and relationship types."""
        return await service.get_graph_stats()

    @mcp.tool
    async def list_nodes(
        node_type: Literal[
            "employees",
            "departments",
            "projects",
            "skills",
            "products",
            "publishers",
        ],
        limit: int = 50,
        offset: int | None = None,
        cursor: str | None = None,
        sort: str | None = None,
        q: str | None = None,
        filters: dict[str, str] | None = None,
    ) -> Any:
        """List core nodes with pagination and optional filters."""
        return await service.list_nodes(
            node_type=node_type,
            limit=limit,
            offset=offset,
            cursor=cursor,
            sort=sort,
            q=q,
            filters=filters,
        )

    @mcp.tool
    async def get_node(
        node_type: Literal[
            "employees",
            "departments",
            "projects",
            "skills",
            "products",
            "publishers",
        ],
        node_id: str,
    ) -> Any:
        """Fetch a single core node by its ID."""
        return await service.get_node(node_type=node_type, node_id=node_id)

    @mcp.tool
    async def list_relationships(
        rel_type: Literal[
            "reports-to",
            "works-in",
            "has-skill",
            "contributes-to",
            "publishes",
            "delivers",
        ],
        limit: int = 50,
        offset: int | None = None,
        cursor: str | None = None,
        sort: str | None = None,
        from_id: str | None = None,
        to_id: str | None = None,
        filters: dict[str, str] | None = None,
    ) -> Any:
        """List core relationships with pagination and optional endpoints."""
        return await service.list_relationships(
            rel_type=rel_type,
            limit=limit,
            offset=offset,
            cursor=cursor,
            sort=sort,
            from_id=from_id,
            to_id=to_id,
            filters=filters,
        )

    @mcp.tool
    async def get_org_chart(
        employee_id: str,
        depth: int = 1,
        direction: Literal["down", "up"] = "down",
    ) -> Any:
        """Return an organization chart around the employee."""
        return await service.get_org_chart(
            employee_id=employee_id,
            depth=depth,
            direction=direction,
        )

    @mcp.tool
    async def get_employee_skills(employee_id: str) -> Any:
        """Return employee skills with levels and categories."""
        return await service.get_employee_skills(employee_id=employee_id)

    @mcp.tool
    async def get_product_performance(
        product_id: str,
        measure: Literal["active_users", "installs", "revenue_usd", "crashes", "refunds"] = "revenue_usd",
        date_from: str | None = None,
        date_to: str | None = None,
    ) -> Any:
        """Return product performance aggregates."""
        return await service.get_product_performance(
            product_id=product_id,
            measure=measure,
            date_from=date_from,
            date_to=date_to,
        )

    @mcp.tool
    async def aggregate_metrics(
        measure: Literal["active_users", "installs", "revenue_usd", "crashes", "refunds"] = "revenue_usd",
        group_by: Literal["day", "product_id"] = "day",
        product_id: str | None = None,
        from_date: str | None = None,
        to_date: str | None = None,
    ) -> Any:
        """Return product metric aggregates by day or product."""
        aggregate = await service.aggregate_metrics(
            measure=measure,
            group_by=group_by,
            product_id=product_id,
            from_date=from_date,
            to_date=to_date,
        )
        return aggregate.model_dump()

    @mcp.tool
    async def health() -> Any:
        """Return graph API health status."""
        return await service.health()
