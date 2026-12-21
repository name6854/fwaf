"""从刘晓艳《你还在背单词吗》四级全书数据中提取每课(lesson)的词表。

数据来源: _gen/book/cet4.zip 内的 data/raw/u<ul>l<ll>_raw.json
用法: python _gen/book_extract.py
输出: _gen/book_core.json  (每课 -> [单词, ...])
      _gen/book_extra.json (每课 -> [单词, ...])  非 core 词（扩展词）
"""
import json
import re
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ZIP = HERE / "book" / "cet4.zip"

# 英式/美式或括号变体 -> 统一写法
VARIANTS = {
    "ag(e)ing": "ageing", "alphabetic(al)": "alphabetical", "amid(st)": "amid",
    "among(st)": "among", "analyse/-yze": "analyse", "analytic(al)": "analytical",
    "apologise/-ize": "apologise", "ax(e)": "axe", "behavio(u)r": "behaviour",
    "behavio(u)ral": "behavioural", "blond(e)": "blonde", "characterise/-ize": "characterise",
    "civilisation/-ization": "civilisation", "civilise/-ize": "civilise", "colo(u)r": "colour",
    "colo(u)rful": "colourful", "commercialise/-ize": "commercialise", "criticise/-ize": "criticise",
    "defence/-se": "defence", "despatch/dispatch": "dispatch", "emphasise/-ize": "emphasise",
    "favour/favor": "favour", "favourable/favorable": "favourable", "favourite/favorite": "favourite",
    "fibre/-ber": "fibre", "finalise/-ize": "finalise", "flavo(u)r": "flavour",
    "fulfil(1)": "fulfil", "glamo(u)rous": "glamorous", "glamor(u)r": "glamour",
    "gram(me)": "gramme", "high-tech/hi-tech": "high-tech", "honour/honor": "honour",
    "humo(u)r": "humour", "immunise/-ize": "immunise", "industrialise/-ize": "industrialise",
    "inquire/enquire": "inquire", "inquiry/enquiry": "inquiry", "jail/gaol": "jail",
    "jewel(le)ry": "jewellery", "judge(e)ment": "judgement", "kilogram(me)": "kilogramme",
    "labo(u)r": "labour", "legalise/-ize": "legalise", "licence/-se": "licence",
    "marvel(l)ous": "marvellous", "maximise/-ize": "maximise", "mechanisation/-ization": "mechanisation",
    "mechanise/-ize": "mechanise", "minimise/-ize": "minimise", "mo(u)ld": "mould",
    "mo(u)ldy": "mouldy", "neutralise/-ize": "neutralise", "odo(u)r": "odour",
    "offence/-se": "offence", "organisation/-ization": "organisation",
    "organisational/-izational": "organisational", "organise/-ize": "organise",
    "penalise/-ize": "penalise", "plough/plow": "plough", "pretence/-se": "pretence",
    "privatisation/-ization": "privatisation", "privatise/-ize": "privatise",
    "program(me)": "programme", "realisation/-ization": "realisation", "realise/-ize": "realise",
    "recognise/-ize": "recognise", "resum\u00e9": "resume", "rumo(u)r": "rumour",
    "skilful/skillful": "skilful", "splendo(u)r": "splendour", "stor(e)y": "storey",
    "toward(s)": "towards", "tyre/tire": "tyre", "urbanisation/-ization": "urbanisation",
    "urbanise/-ize": "urbanise", "utilisation/-ization": "utilisation", "utilise/-ize": "utilise",
    "vapo(u)r": "vapour", "victimise/-ize": "victimise",
}


def norm(name):
    name = name.strip()
    if name in VARIANTS:
        return VARIANTS[name]
    return name.lower()


def main():
    z = zipfile.ZipFile(ZIP)
    names = [n for n in z.namelist() if n.startswith("data/raw/")]
    names.sort(key=lambda n: tuple(int(x) for x in re.search(r"u(\d+)l(\d+)", n).groups()))
    core, extra, units = {}, {}, {}
    for n in names:
        d = json.loads(z.read(n))
        key = f"U{d['unit']}L{d['lesson']}"
        units[key] = d["unit"]
        cw, ew = [], []
        for g in d["groups"]:
            for w in g["words"]:
                target = cw if w.get("core") else ew
                target.append(norm(w["en"]))
        core[key] = cw
        extra[key] = ew
    (HERE / "book_core.json").write_text(json.dumps(core, ensure_ascii=False, indent=0), encoding="utf-8")
    (HERE / "book_extra.json").write_text(json.dumps(extra, ensure_ascii=False, indent=0), encoding="utf-8")
    total_core = sum(len(v) for v in core.values())
    total_extra = sum(len(v) for v in extra.values())
    print(f"课时 {len(core)} 个, core 词条 {total_core}, 扩展词条 {total_extra}")


if __name__ == "__main__":
    main()
