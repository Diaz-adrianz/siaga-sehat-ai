import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.data import load_records, split_records
from src.ner import NERModel, evaluate, train

OUT = Path("models/ner")
EVAL_PATH = Path("results/ner_eval.json")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval", action="store_true")
    ap.add_argument("--epochs", type=int, default=3)
    args = ap.parse_args()
    parts = split_records(load_records())
    if args.eval:
        model = NERModel.load(OUT)
        out = evaluate(parts["test"], model)
        EVAL_PATH.parent.mkdir(parents=True, exist_ok=True)
        EVAL_PATH.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        print(
            f"micro={out['micro_f1']:.4f} macro={out['macro_f1']:.4f} ci_micro={out['ci_micro']}",
            {k: round(v, 4) for k, v in out["f1"].items()},
            f"wrong={out['n_wrong']}/{out['n_records']} -> {EVAL_PATH}",
        )
    else:
        train(parts["train"], parts["dev"], OUT, epochs=args.epochs)


if __name__ == "__main__":
    main()
