# -*- coding: utf-8 -*-
"""书内附录补充词（U11–U12）切块 + 级别映射 → 子代理用的词单与 book_chunk 校验输入。

已有的 1326 词级别在 book_fill_needed.json；本脚本把新补的 1022 词追加进去。
"""
import json
import sys
from pathlib import Path

GEN = Path(__file__).parent
sys.path.insert(0, str(GEN))
import book_merge  # noqa: E402

CHUNKS = 4

core = json.loads((GEN / "book_core.json").read_text(encoding="utf-8"))
words = sorted({w.lower() for v in core.values() for w in v})
already = json.loads((GEN / "book_merged_levels.json").read_text(encoding="utf-8"))
missing = [w for w in words if w not in already]
print("附录待补", len(missing))

updated = dict(already)
per = (len(missing) + CHUNKS - 1) // CHUNKS
for i in range(CHUNKS):
    part = missing[i * per:(i + 1) * per]
    (GEN / f"appx_chunk_{i + 1}_words.txt").write_text("\n".join(part) + "\n", encoding="utf-8")
    for w in part:
        updated[w] = book_merge.book_level(w)
    print(f"appx_chunk_{i + 1}: {len(part)} 条")

(GEN / "book_fill_needed.json").write_text(
    json.dumps(updated, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
from collections import Counter
print("级别合计", Counter(updated.values()), "总", len(updated))
