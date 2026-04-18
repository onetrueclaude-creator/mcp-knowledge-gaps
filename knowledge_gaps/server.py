"""mcp-knowledge-gaps MCP Server.

Find concepts mentioned but never defined in your markdown knowledge base
(Obsidian vault, Logseq graph, any folder of .md files). Uses fuzzy
canonicalization to avoid false positives, ranks gaps by frequency ×
directory-diversity × novelty, generates prioritized research questions,
and samples from the long tail via sortition to break confirmation bias.
"""
import json
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse

from .gap_engine import (
    detect_gaps,
    export_review_csv,
    generate_questions,
    prioritize_gaps,
    sortition_sample,
)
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


def _validate_vault(vault_path: str) -> dict | None:
    """Return an error dict if vault_path is invalid, else None."""
    p = Path(vault_path).expanduser()
    if not p.exists():
        return {"error": f"vault_path does not exist: {vault_path}", "status": "bad_request"}
    if not p.is_dir():
        return {"error": f"vault_path is not a directory: {vault_path}", "status": "bad_request"}
    return None


@mcp_server.tool(name="find_gaps", annotations={"readOnlyHint": True})
def tool_find_gaps(vault_path: str, min_references: int = 2, limit: int = 50) -> str:
    """Scan a markdown vault and return concepts mentioned in multiple notes but without
    their own dedicated note. Applies fuzzy canonicalization and noise filtering."""
    err = _validate_vault(vault_path)
    if err:
        return json.dumps(err, indent=2)

    gaps = detect_gaps(vault_path, min_references=min_references)
    top = gaps[:limit]
    return json.dumps({
        "vault_path": str(Path(vault_path).expanduser().resolve()),
        "total_gaps": len(gaps),
        "returned": len(top),
        "min_references": min_references,
        "gaps": [g.to_dict() for g in top],
    }, indent=2)


@mcp_server.tool(name="list_gaps_by_priority", annotations={"readOnlyHint": True})
def tool_list_gaps_by_priority(vault_path: str, limit: int = 20) -> str:
    """Return gaps ranked by priority: frequency × diversity × novelty (higher = fill first)."""
    err = _validate_vault(vault_path)
    if err:
        return json.dumps(err, indent=2)

    gaps = detect_gaps(vault_path)
    ranked = prioritize_gaps(gaps, vault_path)
    top = ranked[:limit]
    return json.dumps({
        "vault_path": str(Path(vault_path).expanduser().resolve()),
        "total_gaps": len(ranked),
        "returned": len(top),
        "ranked_gaps": [g.to_dict() for g in top],
    }, indent=2)


@mcp_server.tool(name="generate_research_questions", annotations={"readOnlyHint": True})
def tool_generate_research_questions(vault_path: str, n: int = 10) -> str:
    """[Pro] Generate prioritized research questions for the top N gaps.
    Each question comes with a priority score and factor breakdown."""
    if _license is None or not _license.has_feature("generate_questions"):
        return json.dumps(require_feature_error("generate_questions"), indent=2)

    err = _validate_vault(vault_path)
    if err:
        return json.dumps(err, indent=2)

    gaps = detect_gaps(vault_path)
    ranked = prioritize_gaps(gaps, vault_path)
    questions = generate_questions(ranked[:n])
    return json.dumps({
        "vault_path": str(Path(vault_path).expanduser().resolve()),
        "total_gaps": len(ranked),
        "returned": len(questions),
        "questions": questions,
    }, indent=2)


@mcp_server.tool(name="surprise_research_topic", annotations={"readOnlyHint": True})
def tool_surprise_research_topic(vault_path: str, n: int = 3) -> str:
    """[Pro] Sortition sampling — pick n random gaps from the LOW-priority long tail.
    Breaks confirmation bias by surfacing topics you'd never pick yourself."""
    if _license is None or not _license.has_feature("longtail_sampling"):
        return json.dumps(require_feature_error("longtail_sampling"), indent=2)

    err = _validate_vault(vault_path)
    if err:
        return json.dumps(err, indent=2)

    gaps = detect_gaps(vault_path)
    ranked = prioritize_gaps(gaps, vault_path)
    sampled = sortition_sample(ranked, n=n)
    return json.dumps({
        "vault_path": str(Path(vault_path).expanduser().resolve()),
        "total_gaps": len(ranked),
        "returned": len(sampled),
        "sampling_method": "sortition (uniform from below-median-priority tail)",
        "sampled_gaps": [g.to_dict() for g in sampled],
    }, indent=2)


@mcp_server.tool(name="export_review_queue", annotations={"readOnlyHint": False})
def tool_export_review_queue(vault_path: str, output_csv: str, limit: int = 50) -> str:
    """[Pro] Export a CSV of top-priority gap concepts for Anki or other
    spaced-repetition tools. Writes to output_csv and returns the row count."""
    if _license is None or not _license.has_feature("export_review"):
        return json.dumps(require_feature_error("export_review"), indent=2)

    err = _validate_vault(vault_path)
    if err:
        return json.dumps(err, indent=2)

    gaps = detect_gaps(vault_path)
    ranked = prioritize_gaps(gaps, vault_path)
    rows = export_review_csv(ranked, output_csv, limit=limit)
    return json.dumps({
        "output_csv": str(Path(output_csv).expanduser().resolve()),
        "rows_written": rows,
        "format": "Anki-compatible CSV: front,back,tags",
    }, indent=2)
