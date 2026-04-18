"""mcp-knowledge-gaps MCP Server.

Find concepts mentioned but never defined in your markdown knowledge base
(Obsidian vault, Logseq graph, any folder of .md files). Uses fuzzy
canonicalization to avoid false positives, ranks gaps by frequency ×
region-diversity × novelty, generates prioritized research questions,
and samples from the long tail via sortition to break confirmation
bias in your research queue.

"""
import json

from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse

from .license import License, require_feature_error

_license: License | None = None


def set_license(license: License | None) -> None:
    """Called by __main__.py after loading the license, before server.run()."""
    global _license
    _license = license


mcp_server = FastMCP(
    "mcp-knowledge-gaps",
    instructions="Find what your knowledge base mentions but doesn't actually explain.",
)


@mcp_server.custom_route("/health", methods=["GET"])
async def health_check(request: Request) -> JSONResponse:
    return JSONResponse({"status": "healthy"})



@mcp_server.tool(name="find_gaps", annotations={"readOnlyHint": True})
def tool_find_gaps(vault_path: str, min_references: int = 2, limit: int = 50) -> str:
    """Scan a markdown vault and return concepts mentioned in multiple notes but without their own dedicated note. Applies fuzzy canonicalization and noise filtering."""
    # TODO: implement find_gaps
    return json.dumps({
        "status": "not_implemented",
        "tool": "find_gaps",
        "hint": "Implement the body of tool_find_gaps in knowledge_gaps/server.py",
    }, indent=2)

@mcp_server.tool(name="list_gaps_by_priority", annotations={"readOnlyHint": True})
def tool_list_gaps_by_priority(vault_path: str, limit: int = 20) -> str:
    """Return gaps ranked by priority: frequency × diversity × novelty (higher = fill this gap first)."""
    # TODO: implement list_gaps_by_priority
    return json.dumps({
        "status": "not_implemented",
        "tool": "list_gaps_by_priority",
        "hint": "Implement the body of tool_list_gaps_by_priority in knowledge_gaps/server.py",
    }, indent=2)

@mcp_server.tool(name="generate_research_questions", annotations={"readOnlyHint": True})
def tool_generate_research_questions(vault_path: str, n: int = 10) -> str:
    """[Pro] Generate prioritized research questions for the top N gaps. Each question comes with a priority score and factor breakdown."""
    if _license is None or not _license.has_feature("generate_questions"):
        return json.dumps(require_feature_error("generate_questions"), indent=2)
    # TODO: implement generate_research_questions
    return json.dumps({
        "status": "not_implemented",
        "tool": "generate_research_questions",
        "hint": "Implement the body of tool_generate_research_questions in knowledge_gaps/server.py",
    }, indent=2)

@mcp_server.tool(name="surprise_research_topic", annotations={"readOnlyHint": True})
def tool_surprise_research_topic(vault_path: str, n: int = 3) -> str:
    """[Pro] Sortition sampling — pick a random gap from the LOW-priority long tail. Breaks confirmation bias by surfacing topics you'd never pick yourself."""
    if _license is None or not _license.has_feature("longtail_sampling"):
        return json.dumps(require_feature_error("longtail_sampling"), indent=2)
    # TODO: implement surprise_research_topic
    return json.dumps({
        "status": "not_implemented",
        "tool": "surprise_research_topic",
        "hint": "Implement the body of tool_surprise_research_topic in knowledge_gaps/server.py",
    }, indent=2)

@mcp_server.tool(name="export_review_queue", annotations={"readOnlyHint": False})
def tool_export_review_queue(vault_path: str, output_csv: str, limit: int = 50) -> str:
    """[Pro] Export a CSV of top-priority gap concepts, suitable for Anki or other spaced-repetition tools. Writes to output_csv and returns the row count."""
    if _license is None or not _license.has_feature("export_review"):
        return json.dumps(require_feature_error("export_review"), indent=2)
    # TODO: implement export_review_queue
    return json.dumps({
        "status": "not_implemented",
        "tool": "export_review_queue",
        "hint": "Implement the body of tool_export_review_queue in knowledge_gaps/server.py",
    }, indent=2)

