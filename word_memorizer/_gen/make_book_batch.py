# -*- coding: utf-8 -*-
"""书内补词 → _gen/batch_book_*.py（供 merge.py 读取）。

输入: _gen/book_chunk_{1..8}.json + _gen/book_fill_needed.json（词→级别）
输出: _gen/batch_book_1.py … _gen/batch_book_8.py，每个文件 get_words() 返回带 level 的词条。
"""
import json
from pathlib import Path

GEN = Path(__file__).parent

TPL = '''# -*- coding: utf-8 -*-
"""刘晓艳《你还在背单词吗》四级（U1–U10 核心词）补全批次 {idx}/8，共 {n} 条。"""

WORDS = {data}


def get_words():
    return [dict(w) for w in WORDS]
'''


def main():
    level_map = json.loads((GEN / "book_fill_needed.json").read_text(encoding="utf-8"))
    total = 0
    for idx in range(1, 9):
        data = json.loads((GEN / f"book_chunk_{idx}.json").read_text(encoding="utf-8"))
        entries = []
        for word, (pos, meaning, example) in data.items():
            lv = level_map.get(word)
            if not lv:
                raise SystemExit(f"缺少级别: {word}")
            entries.append({
                "word": word,
                "pos": pos,
                "meaning": meaning,
                "example": example,
                "level": lv,
            })
        entries.sort(key=lambda x: x["word"])
        total += len(entries)
        body = json.dumps(entries, ensure_ascii=False, indent=2)
        (GEN / f"batch_book_{idx}.py").write_text(
            TPL.format(idx=idx, n=len(entries), data=body), encoding="utf-8")
        print(f"batch_book_{idx}.py  {len(entries)} 条")
    print("合计", total, "条")


if __name__ == "__main__":
    main()
