# -*- coding: utf-8 -*-
"""
CET-4 词库分批数据基础词。

每个词条: (word, pos, meaning, example) —— example 可为空字符串。
BATCH 变量保存本批次的词条，build(num, name, vocab, level) 将列表转为字典并写出 JSON。
"""


def build(num, name, vocab, level):
    out = []
    for item in vocab:
        w, pos, mean = item[0], item[1], item[2]
        ex = item[3] if len(item) > 3 else ""
        out.append({"word": w, "pos": pos, "meaning": mean, "example": ex, "level": level})
    return out
