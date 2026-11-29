"""CLI de avaliação determinística: python -m crawler.ai.evaluate."""

from __future__ import annotations

import argparse
import json

from .evaluation import (
    evaluate_extraction,
    evaluate_rag,
    evaluate_retrieval,
    evaluate_security,
    write_reports,
)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--suite", choices=["extraction", "retrieval", "rag", "security", "all"], default="all"
    )
    args = parser.parse_args(argv)
    suites = {
        "extraction": evaluate_extraction,
        "retrieval": evaluate_retrieval,
        "rag": evaluate_rag,
        "security": evaluate_security,
    }
    if args.suite == "all":
        results = {name: fn() for name, fn in suites.items()}
        json_path, md_path = write_reports(results)
        print(json.dumps(results, ensure_ascii=False, indent=2))
        print(f"Relatórios: {json_path} {md_path}")
    else:
        print(json.dumps({args.suite: suites[args.suite]()}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
