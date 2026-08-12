"""FastMCP server instance. Tools are registered in later phases (see PLAN.md)."""

from __future__ import annotations

from fastmcp import FastMCP

mcp: FastMCP = FastMCP(
    name="graph-mcp",
    instructions=(
        "Read-only access to a Neo4j graph of an organisation and a game catalogue. "
        "Use get_graph_schema/get_graph_stats to discover node and relationship types, "
        "list_nodes/get_node/list_relationships for core entities, and the domain tools "
        "(org chart, employee skills, product performance) for common questions."
    ),
)

# Phase 2+: from .tools import register_all; register_all(mcp)
