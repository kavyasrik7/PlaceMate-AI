"""CLI entrypoint to execute Day 1 ingestion and print a structured summary."""

from __future__ import annotations

import json

from backend.ingestion.pipeline import run_ingestion_pipeline


def main() -> None:
    report = run_ingestion_pipeline()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
