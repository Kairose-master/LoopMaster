"""Local stdio MCP. Tool inputs cannot grant operator trust or execute tasks."""
from typing import Any


def build_server(advisor):
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise RuntimeError("Install the optional MCP extra: python -m pip install '.[mcp]'") from exc
    server = FastMCP('LoopMaster', instructions='Advisory only; preserve human approval gates.')

    @server.tool()
    def loop_advise(task: str, attributes: dict[str, bool | str] | None = None,
                    framework: str | None = None, version: str | None = None) -> dict[str, Any]:
        """Recommend a classification, bounded stop rules, and separate verification."""
        return advisor.advise(task, attributes, framework, version)

    @server.tool()
    def loop_record_outcome(recommendation_id: str, outcome: str,
                            human_minutes: float | None = None, met_goal: bool | None = None) -> dict[str, Any]:
        """Record success, fail or partial outcome for an existing recommendation."""
        return advisor.outcome(recommendation_id, outcome, human_minutes, met_goal)

    @server.tool()
    def loop_correct(recommendation_id: str, verdict: str, note: str, replacement: str | None = None) -> dict[str, Any]:
        """Queue untrusted feedback for local human review; cannot change approval gates."""
        return advisor.correct(recommendation_id, verdict, note, replacement)

    @server.tool()
    def loop_framework_defaults(framework: str | None = None, version: str | None = None) -> list[dict]:
        """Look up pinned framework stop defaults and their sources."""
        from .core import defaults
        return defaults(framework, version)

    @server.tool()
    def loop_review_queue() -> list[dict]:
        """List pending feedback and concept changes without approving them."""
        return advisor.backend.review_queue()

    if advisor.backend.name == 'engram':
        @server.tool()
        def loop_memory_search(query: str) -> list[dict]:
            """Search scoped local Engram memory."""
            return advisor.backend.search(query)

        @server.tool()
        def loop_concept_propose(kind: str, concepts: list[str], note: str) -> dict[str, Any]:
            """Propose a split or merge for human review, without applying it."""
            return advisor.backend.propose(kind, concepts, note)
    return server


def serve(advisor):
    build_server(advisor).run(transport='stdio')
