# -*- coding: utf-8 -*-
"""书内附录补充词（U11–U12，1022 词）→ _gen/batch_book_9..12.py → 合并 words.json。

幂等：以 book_missing_levels.json 固定"待补词→级别"映射，重复运行结果一致。
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

GEN = Path(__file__).parent
ROOT = GEN.parent
sys.path.insert(0, str(GEN))
import book_merge  # noqa: E402

CHUNKS = 4
TPL = '''# -*- coding: utf-8 -*-
"""刘晓艳《你还在背单词吗》四级 附录扩展词（U11–U12）补齐批次 {no}/12，共 {n} 条。"""

WORDS = {data}


def get_words():
    return [dict(w) for w in WORDS]
'''


def build(level_map):
    total = 0
    for i in range(CHUNKS):
        data = json.loads((GEN / f"appx_chunk_{i + 1}.json").read_text(encoding="utf-8"))
        entries = []
        for word, (pos, meaning, example) in data.items():
            lv = level_map.get(word)
            if not lv:
                raise SystemExit(f"缺少级别: {word}")
            entries.append({"word": word, "pos": pos, "meaning": meaning,
                            "example": example, "level": lv})
        entries.sort(key=lambda x: x["word"])
        total += len(entries)
        (GEN / f"batch_book_{9 + i}.py").write_text(
            TPL.format(no=9 + i, n=len(entries),
                       data=json.dumps(entries, ensure_ascii=False, indent=2)),
            encoding="utf-8")
        print(f"batch_book_{9 + i}.py  {len(entries)} 条")
    print("附录合计", total, "条")


def main():
    out = ROOT / "words.json"
    if not (GEN / "book_missing_levels.json").exists():
        # 用当前 words.json 缺失集固定映射（仅首次）
        have = {w["word"].lower() for w in json.loads(out.read_text(encoding="utf-8"))}
        core = json.loads((GEN / "book_core.json").read_text(encoding="utf-8"))
        missing = sorted({w.lower() for v in core.values() for w in v} - have)
        mapping = {w: book_merge.book_level(w) for w in missing}
        (GEN / "book_missing_levels.json").write_text(
            json.dumps(mapping, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        if len(mapping) != 1022:
            raise SystemExit(f"待补词数异常: {len(mapping)}")
        shutil.copyfile(out, GEN / "words_before_appendix_backup.json")
        print("已固定待补词映射", len(mapping))

    level_map = json.loads((GEN / "book_missing_levels.json").read_text(encoding="utf-8"))
    build(level_map)
    subprocess.run([sys.executable, str(GEN / "merge.py")], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
