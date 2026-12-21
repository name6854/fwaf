# -*- coding: utf-8 -*-
"""合并 _gen/batch_*.py，生成 基础/高频/中频/低频 四级词库 words.json。

词序规则: basic(原 109 词, 保持原顺序) → high → mid → low（级别内按字母序）。
本书（刘晓艳《你还在背单词吗》四级）补全的批次见 batch_book_*.py，其 level 以书中频次分级为准。
进度以行号 _id 关联，合并后如需重跑，保持顺序稳定。
"""
import importlib.util
import json
import sys
from pathlib import Path

GEN = Path(__file__).parent
ROOT = GEN.parent
SRC = GEN / "scratch"
LEVELS = ["basic", "high", "mid", "low"]


def batch_key(path):
    parts = path.stem.split("_")
    if parts[1] == "book":
        return (1, parts[2])
    return (0, parts[1], parts[-1])


def load_batch(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.get_words()


def norm(word):
    return word.strip().lower()


def main():
    words = []
    seen = set()

    # 1) 基础词: 原 words.json 顺序（备份文件）
    for item in json.loads((SRC / "words_basic_orig.json").read_text(encoding="utf-8")):
        w = norm(item["word"])
        if not w or w in seen:
            continue
        seen.add(w)
        words.append({
            "word": item["word"].strip(),
            "pos": item.get("pos", ""),
            "meaning": item["meaning"],
            "example": item.get("example", ""),
            "level": "basic",
        })

    # 2) 各级别批次
    files = sorted(GEN.glob("batch_*.py"), key=batch_key)
    if not files:
        print("未找到 batch_*.py")
        sys.exit(1)
    for path in files:
        items = load_batch(path)
        added = 0
        for it in items:
            w = norm(it["word"])
            if not w or w in seen:
                continue
            if not it.get("meaning"):
                continue
            seen.add(w)
            words.append({
                "word": it["word"].strip(),
                "pos": it.get("pos", ""),
                "meaning": it["meaning"],
                "example": it.get("example", ""),
                "level": it.get("level", "low"),
            })
            added += 1
        print(f"{path.name:<20} 读取 {len(items):>4} 条, 新增 {added:>4} 条")

    # 3) 各级别内部排序（basic 保持原顺序）
    out = [w for w in words if w["level"] == "basic"]
    for lv in LEVELS[1:]:
        out.extend(sorted((w for w in words if w["level"] == lv), key=lambda x: x["word"].lower()))
    stats = {lv: sum(1 for w in out if w["level"] == lv) for lv in LEVELS}

    (ROOT / "words.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("\n级别统计:", ", ".join(f"{k}={stats[k]}" for k in LEVELS), f"| 总计 {len(out)}")


if __name__ == "__main__":
    main()
