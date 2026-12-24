import html
import json
import random
import re
from dataclasses import dataclass, field
from pathlib import Path

RAW_PATH = Path("data/medical-qna-raw.json")


@dataclass
class Annotation:
    token: str
    label: str
    start: int | None
    end: int | None
    ambiguous: bool


@dataclass
class Record:
    id: str
    text: str
    answer_text: str
    answer_links: list[str]
    url: str
    annotations: list[Annotation] = field(default_factory=list)


def decode_answer(raw: str) -> tuple[str, list[str]]:
    html_str = json.loads(raw)
    links = re.findall(r'<a\s+[^>]*href="([^"]+)"', html_str)
    plain = re.sub(r"<[^>]+>", " ", html_str)
    plain = html.unescape(plain)
    plain = re.sub(r"\s+", " ", plain).strip()
    return plain, links


def _flex_pattern(token: str) -> str:
    parts = token.split()
    return r"\s+".join(re.escape(p) for p in parts)


def align_spans(text: str, annotations: list[dict]) -> tuple[list[Annotation], dict]:
    stats = {"exact": 0, "ambiguous": 0, "normalized": 0, "dropped": 0}
    spans: list[Annotation] = []
    for ann in annotations:
        token, label = ann["token"], ann["label"]
        matches = list(re.finditer(re.escape(token), text, re.IGNORECASE))
        stats_key = "exact"
        if not matches:
            matches = list(re.finditer(_flex_pattern(token), text, re.IGNORECASE))
            stats_key = "normalized"
        if not matches:
            stats["dropped"] += 1
            spans.append(Annotation(token, label, None, None, False))
            continue
        if len(matches) > 1:
            stats["ambiguous"] += 1
            first = matches[0]
            spans.append(Annotation(token, label, first.start(), first.end(), True))
            continue
        stats[stats_key] += 1
        m = matches[0]
        spans.append(Annotation(token, label, m.start(), m.end(), False))
    return spans, stats


def _norm_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def load_records(path: Path = RAW_PATH) -> list[Record]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    seen: set[str] = set()
    records: list[Record] = []
    for row in raw:
        key = _norm_text(row["text"])
        if key in seen:
            continue
        seen.add(key)
        answer_text, links = decode_answer(row["answer"])
        spans, _ = align_spans(row["text"], row.get("annotations") or [])
        records.append(
            Record(
                id=f"r{len(records):04d}",
                text=row["text"],
                answer_text=answer_text,
                answer_links=links,
                url=row["url"],
                annotations=spans,
            )
        )
    return records


def split_records(
    records: list[Record], seed: int = 42, ratios: tuple[float, float, float] = (0.8, 0.1, 0.1)
) -> dict[str, list[Record]]:
    groups: dict[tuple[str, ...], list[Record]] = {}
    for r in records:
        key = tuple(sorted({a.label for a in r.annotations}))
        groups.setdefault(key, []).append(r)
    parts: dict[str, list[Record]] = {"train": [], "dev": [], "test": []}
    rng = random.Random(seed)
    for group in groups.values():
        group = list(group)
        rng.shuffle(group)
        n = len(group)
        n_train = int(round(n * ratios[0]))
        n_dev = int(round(n * ratios[1]))
        n_train = min(n_train, n)
        n_dev = min(n_dev, n - n_train)
        parts["train"].extend(group[:n_train])
        parts["dev"].extend(group[n_train : n_train + n_dev])
        parts["test"].extend(group[n_train + n_dev :])
    return parts
