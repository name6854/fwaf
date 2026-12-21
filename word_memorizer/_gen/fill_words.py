# -*- coding: utf-8 -*-
"""补齐词条: 为给定词单生成 pos / meaning / example，写成 batch 模块。

用法: py fill_words.py <输入txt> <输出py> <level> <起始序号>
输入 txt 每行一个词，按字母顺序；输出格式:
    BATCH = [(word, pos, meaning, example), ...]
    def get_words(): ...
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, os.environ.get("FILL_DATA", "fill_data.json"))


def esc(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def main():
    txt, outp, level, start = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    words = [w.strip() for w in open(txt, encoding="utf-8").read().split() if w.strip()]
    data = json.load(open(DATA, encoding="utf-8"))
    missing = [w for w in words if w not in data]
    if missing:
        print("MISSING:", missing)
        sys.exit(2)
    lines = []
    lines.append("# -*- coding: utf-8 -*-")
    lines.append(f'"""CET-4 {level} 词汇 (第 {start}-{start + len(words) - 1} 个词)"""')
    lines.append("")
    lines.append("BATCH = [")
    for w in words:
        pos, meaning, example = data[w]
        lines.append(f'    ("{esc(w)}", "{esc(pos)}", "{esc(meaning)}", "{esc(example)}"),')
    lines.append("]")
    lines.append("")
    lines.append("")
    lines.append("def get_words():")
    lines.append('    return [{"word": w, "pos": p, "meaning": m, "example": e, "level": "%s"} for w, p, m, e in BATCH]' % level)
    open(outp, "w", encoding="utf-8").write("\n".join(lines) + "\n")

    # 自校验
    import importlib.util
    spec = importlib.util.spec_from_file_location("probe", outp)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ws = mod.get_words()
    assert len(ws) == len(words), (len(ws), len(words))
    print(f"{os.path.basename(outp)}: {len(ws)} 条  {words[0]} … {words[-1]}")


if __name__ == "__main__":
    main()
