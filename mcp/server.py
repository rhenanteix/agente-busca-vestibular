"""Servidor MCP mínimo, sem acesso direto ao banco."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sdk" / "python"))

from rota_sdk import RotaClient  # noqa: E402

TOOLS = [
    "list_institutions",
    "get_institution",
    "search_courses",
    "list_open_admissions",
    "search_scholarships",
    "list_academic_events",
    "get_document",
    "search_documents",
    "compare_courses",
    "get_upcoming_deadlines",
    "get_data_sources",
    "list_regional_events",
    "list_free_events",
    "list_community_opportunities",
    "search_educational_events",
    "search_regional_opportunities",
    "get_institution_events",
    "get_regional_calendar",
    "get_transparency_summary",
    "get_transparency_quality",
    "get_transparency_coverage",
    "get_transparency_freshness",
    "get_transparency_sources",
    "get_transparency_history",
    "get_transparency_updates",
    "get_transparency_methodology",
    "get_event_evidences",
    "get_event_history",
]


def _client() -> RotaClient:
    return RotaClient(base_url=os.getenv("ROTA_BASE_URL", "http://127.0.0.1:8000"), api_key=os.getenv("ROTA_API_KEY"))


def _tool_result(name: str, arguments: dict[str, Any]) -> Any:
    with _client() as client:
        if name == "list_institutions":
            return client.institutions(**arguments)
        if name == "get_institution":
            return client.get(f"/api/v1/instituicoes/{arguments['institution_id']}")
        if name == "search_courses":
            return client.courses(**arguments)
        if name == "list_open_admissions":
            return client.admissions(situacao="aberto")
        if name == "search_scholarships":
            return client.scholarships(**arguments)
        if name == "list_academic_events":
            return client.events(**arguments)
        if name == "get_document":
            return client.get(f"/api/v1/editais/{arguments['document_id']}")
        if name == "search_documents":
            return client.get("/api/v1/busca", q=arguments["query"])
        if name == "compare_courses":
            return client.get("/api/v1/cursos", **arguments)
        if name == "get_upcoming_deadlines":
            return client.get("/api/v1/prazos/proximos", dias=arguments.get("dias", 15))
        if name == "get_data_sources":
            return client.get("/api/v1/metadata/sources")
        if name == "list_regional_events":
            return client.regional_events(**arguments)
        if name == "list_free_events":
            return client.free_events(**arguments)
        if name == "list_community_opportunities":
            return client.community_opportunities(**arguments)
        if name == "search_educational_events":
            return client.get("/api/v1/busca", q=arguments["query"])
        if name == "search_regional_opportunities":
            return client.opportunities(**arguments)
        if name == "get_institution_events":
            return client.get(f"/api/v1/instituicoes/{arguments['institution_id']}/eventos")
        if name == "get_regional_calendar":
            return client.regional_calendar(**arguments)
        if name == "get_transparency_summary":
            return client.transparency_summary(**arguments)
        if name == "get_transparency_quality":
            return client.transparency_quality(**arguments)
        if name == "get_transparency_coverage":
            return client.transparency_coverage(**arguments)
        if name == "get_transparency_freshness":
            return client.transparency_freshness(**arguments)
        if name == "get_transparency_sources":
            return client.transparency_sources(**arguments)
        if name == "get_transparency_history":
            return client.transparency_history(**arguments)
        if name == "get_transparency_updates":
            return client.transparency_updates(**arguments)
        if name == "get_transparency_methodology":
            return client.transparency_methodology()
        if name == "get_event_evidences":
            return client.event_evidences(arguments["evento_id"])
        if name == "get_event_history":
            return client.event_history(arguments["evento_id"])
    raise ValueError(f"ferramenta não suportada: {name}")


def handle_request(request: dict[str, Any]) -> dict[str, Any]:
    method = request.get("method")
    request_id = request.get("id")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"protocolVersion": "2024-11-05", "tools": TOOLS}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": [{"name": name, "description": name} for name in TOOLS]}}
    if method == "tools/call":
        params = request.get("params", {})
        try:
            result = _tool_result(params.get("name"), params.get("arguments", {}))
            return {"jsonrpc": "2.0", "id": request_id, "result": {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]}}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32000, "message": str(exc)}}
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "method not found"}}


def main() -> None:
    for line in sys.stdin:
        request = json.loads(line)
        print(json.dumps(handle_request(request), ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()