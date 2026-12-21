# -*- coding: utf-8 -*-
"""生成 W1 词单: 高频核心词 (CET-4 高频/重点, 中高级学习者都很熟的核心词)。

仅生成词单（每行一个词），含义/例句由后续脚本补齐。
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

TEXT = """
abandon ability absorb abstract academic accelerate access accommodate accompany
accomplish account accurate accuse achieve acknowledge acquire adapt adequate adjust
admire admit adopt advance advantage affect afford aim alter ambition amount analyse
analysis ancient annual anticipate anxiety apologize apparent appeal appearance
appreciate approach appropriate approve argue arise arrange aspect assess assign assist
associate assume attach attempt attitude attract authority available average avoid
aware award awareness balance ban barrier behave benefit bias bound brief budget
burden campaign capable capacity category challenge character charge circumstance
claim classify combine compare compete complex concentrate concept conclude confirm
conflict consequence consider consist constant construct consume contain context
contribute convenient convince cooperate cope core correspond crucial cultivate curious
decline define delay deliver demand demonstrate deny depend despite destroy determine
develop distribute diverse dominate doubt draft economy efficient eliminate embrace
emerge emotion emphasize employ enable encounter encourage entire establish estimate
evaluate evidence examine exceed exchange expand expect expense experience explain
explore expose extend factor feature focus formal function fund generate ideal ignore
illustrate impact imply impress improve include indicate industry infer inform initial
insight inspire install intend interpret invest involve issue justify maintain
manage measure method motivate obtain occur option ordinary overcome particular
perform permit persuade policy potential practical predict prefer pressure previous
principle priority process produce profit promote proportion propose protect prove
provide pursue raise range react realize recognize recommend reduce reflect regard
reject relate release rely remove replace represent require research resource respond
restrict reveal review risk satisfy scale scheme seek select sense separate series
significant similar solve source specific spread stable status strategy stress
struggle submit suffer suggest supply support survey survive suspect sustain target
tend tension threaten throughout tradition transfer transform transport trend typical
unique urban urgent vary vast victim view violence vision volume wealth witness
"""
words = sorted(set(TEXT.split()))
with open(os.path.join(ROOT, "w1_high.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(words))
print("W1 count:", len(words))
