"""CLI pública da Rota Education API."""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sdk" / "python"))

from rota_sdk import RotaClient  # noqa: E402

CONFIG = Path.home() / ".config" / "rota" / "config.json"


def _load_config() -> dict[str, str]:
    if CONFIG.exists():
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    return {}


def _client() -> RotaClient:
    config = _load_config()
    return RotaClient(
        base_url=os.getenv("ROTA_BASE_URL", config.get("base_url", "http://127.0.0.1:8000")),
        api_key=os.getenv("ROTA_API_KEY"),
    )


def _output(data: Any, fmt: str) -> None:
    if fmt == "json":
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    rows = data.get("data", data) if isinstance(data, dict) else data
    if not rows:
        return
    fields = list(rows[0].keys()) if isinstance(rows[0], dict) else ["value"]
    writer = csv.DictWriter(sys.stdout, fieldnames=fields)
    writer.writeheader()
    for row in rows:
        writer.writerow(row if isinstance(row, dict) else {"value": row})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rota", description=__doc__)
    parser.add_argument("--format", choices=["json", "csv"], default="json")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("api_health")
    institutions = sub.add_parser("institutions_list")
    institutions.add_argument("--cidade")
    courses = sub.add_parser("courses_list")
    courses.add_argument("--modalidade")
    sub.add_parser("admissions_open")
    sub.add_parser("scholarships_list")
    sub.add_parser("events_upcoming")
    documents = sub.add_parser("documents_search")
    documents.add_argument("query")
    sub.add_parser("datasets_list")
    download = sub.add_parser("datasets_download")
    download.add_argument("dataset_id")
    config = sub.add_parser("config_set")
    config.add_argument("key", choices=["base_url"])
    config.add_argument("value")

    raw = list(sys.argv[1:] if argv is None else argv)
    for pair, replacement in {
        ("api", "health"): "api_health",
        ("institutions", "list"): "institutions_list",
        ("courses", "list"): "courses_list",
        ("admissions", "open"): "admissions_open",
        ("scholarships", "list"): "scholarships_list",
        ("events", "upcoming"): "events_upcoming",
        ("documents", "search"): "documents_search",
        ("datasets", "list"): "datasets_list",
        ("datasets", "download"): "datasets_download",
        ("config", "set"): "config_set",
    }.items():
        for index in range(len(raw) - 1):
            if (raw[index], raw[index + 1]) == pair:
                raw = [*raw[:index], replacement, *raw[index + 2 :]]
                break
        else:
            continue
        break
    args = parser.parse_args(raw)
    if args.command == "config_set":
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        data = _load_config()
        data[args.key] = args.value
        CONFIG.write_text(json.dumps(data), encoding="utf-8")
        print(f"config {args.key}={args.value}")
        return 0

    with _client() as client:
        if args.command == "api_health":
            result = client.health()
        elif args.command == "institutions_list":
            result = client.institutions(cidade=args.cidade)
        elif args.command == "courses_list":
            result = client.courses(modalidade=args.modalidade)
        elif args.command == "admissions_open":
            result = client.admissions(situacao="aberto")
        elif args.command == "scholarships_list":
            result = client.scholarships()
        elif args.command == "events_upcoming":
            result = client.events()
        elif args.command == "documents_search":
            result = client.get("/api/v1/busca", q=args.query)
        elif args.command == "datasets_list":
            result = client.datasets()
        elif args.command == "datasets_download":
            result = client.get(f"/api/v1/datasets/{args.dataset_id}")
        else:
            parser.error("comando não suportado")
    _output(result, args.format)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())