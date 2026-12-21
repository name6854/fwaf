import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
POS_OK = {"n.", "v.", "adj.", "adv.", "prep.", "conj.", "pron.", "num.", "art.", "interj.", "aux."}
BASE_CHUNK_WORDS = Path(__file__).with_name("book_chunk_words.txt")


def check(path, level_map):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    chunk_word_file = Path(path).with_name(Path(path).stem + "_words.txt")
    if not chunk_word_file.exists():
        chunk_word_file = BASE_CHUNK_WORDS
    words = [w.strip() for w in chunk_word_file.read_text(encoding="utf-8").split("\n") if w.strip()]
    problems = []
    missing = [w for w in words if w not in data]
    extra = [w for w in data if w not in words]
    if missing:
        problems.append(f"缺词: {missing[:20]}")
    if extra:
        problems.append(f"多余词: {extra[:20]}")
    for w, v in data.items():
        if not isinstance(v, list) or len(v) != 3:
            problems.append(f"{w}: 不是3元组")
            continue
        pos, meaning, ex = v
        pos = str(pos).strip()
        if not all(p.strip() in POS_OK for p in pos.split("/")):
            problems.append(f"{w}: 词性非法 {pos!r}")
        if not str(meaning).strip() or len(str(meaning)) > 30:
            problems.append(f"{w}: 释义为空或过长 {meaning!r}")
        if not str(ex).strip() or not re.search(r"[.!?]$", str(ex).strip()):
            problems.append(f"{w}: 例句缺句末标点 {ex!r}")
        if len(str(ex).split()) > 10:
            problems.append(f"{w}: 例句超过10词")
        head = w.replace("(", " ").replace(")", " ").split()[0][:5].lower()
        if head not in str(ex).lower():
            problems.append(f"{w}: 例句疑似不含该词 {ex!r}")
    return len(data), len(words), problems


if __name__ == "__main__":
    path = sys.argv[1]
    level_map = json.loads((HERE / "book_fill_needed.json").read_text(encoding="utf-8"))
    got, want, problems = check(path, level_map)
    print("count", got, "expected", want)
    for p in problems[:40]:
        print("PROBLEM", p)
    print("OK" if got == want and not problems else f"{len(problems)} problems")
