import re
from pathlib import Path

LEXICON_PATH = Path("data/redflags.txt")


def load_lexicon(path: Path = LEXICON_PATH) -> list[str]:
    cues = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            cues.append(line.lower())
    return list(dict.fromkeys(cues))


_CUES = load_lexicon()
_PATTERNS = [(cue, re.compile(re.escape(cue), re.IGNORECASE)) for cue in _CUES]


def find_red_flags(text: str) -> list[str]:
    return [cue for cue, pat in _PATTERNS if pat.search(text)]
