import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.data import load_records, split_records
from src.retrieval import Index, evaluate

INDEX_PATH = Path("models/index.npz")
EVAL_PATH = Path("results/retrieval_eval.json")


def main() -> None:
    records = load_records()
    index = Index.build(records, INDEX_PATH)
    out = evaluate(split_records(records)["test"], records, index)
    EVAL_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVAL_PATH.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        {k: round(v, 4) if isinstance(v, float) else v for k, v in out.items() if k != "failures"},
        f"failures={len(out['failures'])}",
        f"-> {EVAL_PATH}",
    )


if __name__ == "__main__":
    main()
