"""把刘晓艳《你还在背单词吗》四级全书并入 word_memorizer 词库。

1. 基础词（原 109 词）保持不变；
2. 书中核心 lesson（U1–U10）的 core 词全部收录，缺的补上；
3. 高频/中频/低频按 _gen/book_freq.py 中的词表判定（基础词保持 basic）；
4. 缺释义的词写入 _gen/book_fill_needed.json，供人工/子代理补全后生成 batch 文件；
5. 最后调用 merge.py 重建 words.json。

用法: python _gen/book_merge.py [--check]
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import book_freq  # noqa: E402


def load_words(pool_text):
    return [w.strip().lower() for w in pool_text.split() if w.strip()]


HIGH = set(load_words(book_freq.HIGH_BEGINNER))
MID = set(load_words(book_freq.MID_ADDITIONAL))
LOW = set(load_words(book_freq.LOW_ADDITIONAL))


def book_level(word):
    if word in HIGH:
        return "high"
    if word in MID:
        return "mid"
    return "low"


def main():
    core_raw = json.loads((HERE / "book_core.json").read_text(encoding="utf-8"))
    extra_raw = json.loads((HERE / "book_extra.json").read_text(encoding="utf-8"))
    words = json.loads((ROOT / "words.json").read_text(encoding="utf-8"))
    by_word = {w["word"].lower(): w for w in words}

    # 书中核心 lesson 的词（并集）+ 附录词
    book_core, book_extra = set(), set()
    for key, ws in core_raw.items():
        unit = int(re.match(r"U(\d+)", key).group(1))
        (book_core if unit <= 10 else book_extra).update(ws)
    for ws in extra_raw.values():
        book_extra.update(ws)

    added, changed = [], []
    for w in sorted(book_core):
        if w in by_word:
            continue
        by_word[w] = {"word": w, "pos": "", "meaning": "", "example": "", "level": book_level(w)}
        added.append(w)

    for w, entry in by_word.items():
        if entry["level"] == "basic" or w not in book_core:
            continue
        new = book_level(w)
        if new != entry["level"]:
            changed.append((w, entry["level"], new))
            entry["level"] = new

    order = {"basic": 0, "high": 1, "mid": 2, "low": 3}
    out = sorted(by_word.values(), key=lambda e: (order[e["level"]], e["word"].lower()))

    print(f"新增 {len(added)} 词；级别调整 {len(changed)} 词")
    for w, old, new in changed[:10]:
        print(f"  {w}: {old} -> {new}")
    counts = {}
    for e in out:
        counts[e["level"]] = counts.get(e["level"], 0) + 1
    print("级别统计:", counts, "总计", len(out))
    missing = [w for w in added if not by_word[w]["meaning"]]
    print("待补释义:", len(missing))

    if "--check" not in sys.argv:
        (ROOT / "words.json").write_text(
            json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
        )
        (HERE / "book_fill_needed.json").write_text(
            json.dumps({w: book_level(w) for w in missing}, ensure_ascii=False, indent=0),
            encoding="utf-8",
        )
        print("已写入 words.json 与 book_fill_needed.json（缺释义的词暂为空，运行 merge 后需补全）")


if __name__ == "__main__":
    main()
