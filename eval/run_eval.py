import argparse
import json
from pathlib import Path

import httpx


def reciprocal_rank(source_ids: list[str], gold_doc_id: str | None) -> float:
    if not gold_doc_id:
        return 0.0
    for rank, source_id in enumerate(source_ids, 1):
        if gold_doc_id in source_id:
            return 1.0 / rank
    return 0.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-url", default="http://127.0.0.1:8080/api/ask")
    parser.add_argument("--dataset", type=Path, default=Path("eval/golden_set.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("eval/results/results.jsonl"))
    args = parser.parse_args()
    cases = [json.loads(line) for line in args.dataset.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = []
    with httpx.Client(timeout=120) as client:
        for case in cases:
            response = client.post(args.api_url, json={"question": case["question"], "device_id": "eval"})
            response.raise_for_status()
            data = response.json()
            ids = [str(item.get("source") or item.get("id") or "") for item in data["sources"]]
            rows.append({**case, **data, "retrieval_hit": bool(case.get("gold_doc_id") and any(case["gold_doc_id"] in value for value in ids)), "reciprocal_rank": reciprocal_rank(ids, case.get("gold_doc_id")), "abstention_correct": bool(data["abstained"]) == bool(case.get("should_abstain"))})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    print(json.dumps({"cases": len(rows), "recall_at_k": sum(r["retrieval_hit"] for r in rows) / len(rows) if rows else 0, "mrr": sum(r["reciprocal_rank"] for r in rows) / len(rows) if rows else 0, "abstention_accuracy": sum(r["abstention_correct"] for r in rows) / len(rows) if rows else 0}, indent=2))


if __name__ == "__main__":
    main()

