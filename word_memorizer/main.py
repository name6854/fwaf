# -*- coding: utf-8 -*-
"""
单词背诵小工具 (Word Memorizer)
=================================
基于 Python 标准库 tkinter 的桌面单词背诵程序，无需安装任何第三方库。

运行方式:
    python main.py

功能:
    - CET-4 分级词库: 基础词 / 高频 / 中频 / 低频，可自由切换或混合背诵
    - 四选一选择题模式，答完自动显示释义 / 例句，按空格进入下一题
    - 背过 / 没背过 汇总: 侧栏实时显示，点「查看汇总」看按级别明细与单词列表
    - 错词反复重考: 答错的词本组内就会重新出现，也可点「错词重考」专门刷错题，
      错词答错就再考，直到答对为止（参考「不背单词」的复习方式）
    - 分级统计: 每个级别单独的已掌握数、进度条
    - 学习进度自动保存 (progress.json)，下次启动继续
    - 可随时在「设置」中调整每轮题目数量，在「错题本」中按级别筛选

词库: words.json (每条需含 word / meaning，可选 pos / example / level)
      level 取值: basic(基础) | high(高频) | mid(中频) | low(低频)

快捷键: 1/2/3/4 选择答案，空格/回车 下一题，Esc 退出
"""

import json
import random
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import font as tkfont
from tkinter import messagebox, ttk

APP_TITLE = "单词背诵 · Word Memorizer · CET-4 分级版"
WORDS_FILE = Path(__file__).with_name("words.json")
PROGRESS_FILE = Path(__file__).with_name("progress.json")

# 掌握判定: 单词答对 N 次后视为已掌握
MASTERY_THRESHOLD = 2

# 级别定义: key -> (显示名, 简称, 颜色, 说明)
LEVELS = {
    "basic": ("基础词", "基础", "#7B61FF", "日常与初中核心词"),
    "high": ("高频词", "高频", "#E5484D", "CET-4 考试核心高频词"),
    "mid": ("中频词", "中频", "#D9820B", "CET-4 考纲中频词"),
    "low": ("低频词", "低频", "#2E9E6B", "CET-4 考纲低频词"),
}
LEVEL_ORDER = ["basic", "high", "mid", "low"]
ALL_LEVELS = "all"  # 混合背诵

COLORS = {
    "bg": "#F5F7FB",
    "card": "#FFFFFF",
    "primary": "#3B6BE6",
    "primary_dark": "#2A4FBF",
    "success": "#2E9E6B",
    "danger": "#D9485F",
    "text": "#1F2933",
    "sub": "#697586",
    "border": "#DDE3EE",
}


def level_name(key):
    return "全部" if key == ALL_LEVELS else LEVELS.get(key, (key,))[0]


# ---------------------------------------------------------------- 数据层
class WordBook:
    """负责加载词库并按级别索引。"""

    def __init__(self, path: Path):
        if not path.exists():
            raise FileNotFoundError(f"找不到词库文件: {path}")
        data = json.loads(path.read_text(encoding="utf-8"))
        self.words = []
        for i, item in enumerate(data):
            if "word" not in item or "meaning" not in item:
                continue
            lv = str(item.get("level", "basic")).strip().lower()
            if lv not in LEVELS:
                lv = "basic"
            self.words.append(
                {
                    "word": str(item["word"]).strip(),
                    "pos": str(item.get("pos", "")).strip(),
                    "meaning": str(item["meaning"]).strip(),
                    "example": str(item.get("example", "")).strip(),
                    "level": lv,
                    "_id": i,
                }
            )
        if not self.words:
            raise ValueError("词库为空或格式不正确")
        self.by_id = {w["_id"]: w for w in self.words}
        # 按级别分组
        self.levels = {lv: [] for lv in LEVEL_ORDER}
        for w in self.words:
            self.levels[w["level"]].append(w)

    def get(self, wid):
        return self.by_id[wid]

    def counts(self):
        return {lv: len(self.levels[lv]) for lv in LEVEL_ORDER}

    def select(self, level):
        """按级别取词; ALL 返回全部。"""
        if level == ALL_LEVELS:
            return self.words
        return self.levels.get(level, [])


class Progress:
    """负责加载 / 保存学习进度（按单词在词库中的行号记录）。

    words 里每个词记录 correct / wrong / studied / passed：
      - studied: 是否背过（接触过）
      - passed : 错词是否已经重新答对（"错了就一直重考，答对为止"）
      - is_mastered(): correct >= MASTERY_THRESHOLD
      - mastered_once: 只算"背过"的单词里已掌握的（供汇总用）
    """

    EMPTY = {"words": {}, "total": 0, "correct": 0, "streak": 0, "best_streak": 0,
             "days": [], "review_passes": 0, "review_attempts": 0, "last_review": None}

    def __init__(self, path: Path):
        self.path = path
        self.data = json.loads(json.dumps(self.EMPTY))
        self._load()

    def _load(self):
        if not self.path.exists():
            return
        try:
            saved = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                for k in self.EMPTY:
                    if k in saved:
                        self.data[k] = saved[k]
                # 旧版记录补 studied 字段：有作答记录即视为背过
                for rec in self.data["words"].values():
                    if isinstance(rec, dict) and "studied" not in rec:
                        rec["studied"] = bool(rec.get("correct") or rec.get("wrong"))
        except (json.JSONDecodeError, OSError):
            pass  # 进度文件损坏时忽略，重新开始

    def save(self):
        try:
            self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass  # 保存失败不影响本次学习

    def _rec(self, word_id):
        return self.data["words"].setdefault(
            str(word_id), {"correct": 0, "wrong": 0, "studied": False, "passed": False})

    def record(self, word_id, correct):
        rec = self._rec(word_id)
        rec["studied"] = True
        self.data["total"] += 1
        today = date.today().isoformat()
        if today not in self.data["days"]:
            self.data["days"].append(today)
            self.data["days"] = self.data["days"][-365:]

        if correct:
            rec["correct"] += 1
            self.data["correct"] += 1
            self.data["streak"] += 1
            self.data["best_streak"] = max(self.data["best_streak"], self.data["streak"])
            if rec.get("wrong", 0) > 0:
                rec["passed"] = True
        else:
            rec["wrong"] += 1
            rec["passed"] = False
            self.data["streak"] = 0
        self.save()

    def record_review(self, correct):
        """错词重考（整轮）的统计。"""
        self.data["review_attempts"] += 1
        if correct:
            self.data["review_passes"] += 1
        self.data["last_review"] = date.today().isoformat()
        self.save()

    def word_stat(self, word_id):
        return self.data["words"].get(str(word_id), {"correct": 0, "wrong": 0, "studied": False, "passed": False})

    def is_studied(self, word_id):
        return bool(self.word_stat(word_id).get("studied"))

    def is_mastered(self, word_id):
        return self.word_stat(word_id)["correct"] >= MASTERY_THRESHOLD

    def is_pending_wrong(self, word_id):
        """错题：答错过、且还没有重新答对（一直要重考到答对为止）。"""
        st = self.word_stat(word_id)
        return st["wrong"] > 0 and not st.get("passed", False)

    def review_wrong_words(self, wordbook, level=ALL_LEVELS):
        """重考用的错词列表：错题（含已重考答对的，再考到答对为止）。"""
        result = []
        for w in wordbook.select(level):
            st = self.word_stat(w["_id"])
            if st["wrong"] > 0:
                result.append((w, st["wrong"], st.get("passed", False)))
        return sorted(result, key=lambda x: (-x[1], x[0]["word"]))

    def level_stats(self, wordbook, level):
        """返回 (已掌握, 总数) 用于某级别。"""
        words = wordbook.select(level)
        return sum(1 for w in words if self.is_mastered(w["_id"])), len(words)

    def level_summary(self, wordbook, level):
        """返回汇总: 总数 / 已背过 stud / 掌握 mastered(背过的且答对达标) / 未背 new。"""
        words = wordbook.select(level)
        stud = sum(1 for w in words if self.is_studied(w["_id"]))
        mastered = sum(1 for w in words if self.is_studied(w["_id"]) and self.is_mastered(w["_id"]))
        return {"total": len(words), "studied": stud, "mastered": mastered,
                "unstudied": len(words) - stud}

    def accuracy(self):
        total = self.data["total"]
        return self.data["correct"] / total if total else 0.0

    def wrong_words(self, wordbook, level=ALL_LEVELS):
        result = []
        for w in wordbook.select(level):
            if self.is_pending_wrong(w["_id"]):
                result.append((w, self.word_stat(w["_id"])["wrong"]))
        return sorted(result, key=lambda x: (-x[1], x[0]["word"]))

    def reset(self):
        self.data = json.loads(json.dumps(self.EMPTY))
        self.save()


class Quiz:
    """出题器: 在所选级别内出题，优先错题。

    review 模式: 只考错题；答错就继续考，直到答对为止（本轮内反复出现）。
    """

    def __init__(self, wordbook, progress, level=ALL_LEVELS, per_round=10):
        self.wordbook = wordbook
        self.progress = progress
        self.level = level
        self.per_round = per_round
        self.pool = []
        self.queue = []
        self.round_size = 0
        self.current = None
        self.answered = False
        self.correct_index = 0
        self.mode = "learn"      # learn / review
        self._done_words = set()
        self._requeue = []
        self._recheck = []
        self._total = 0
        self.round_wrongs = 0
        self._used_words = set()  # 本组已出现过的词（同一组内不再重复抽新词）

    def set_level(self, level):
        self.level = level
        self.pool = self.wordbook.select(level)

    def enter_review(self):
        """进入错词重考（答对为止）。"""
        self.mode = "review"
        self.set_level(self.level)

    def leave_review(self):
        self.mode = "learn"

    def _next_from(self, pool, wid):
        others = [w for w in pool if w["_id"] != wid]
        if len(others) < 3:
            others = [w for w in self.wordbook.words if w["_id"] != wid]
        choices = random.sample(others, min(3, len(others)))
        options = [self.wordbook.get(wid)] + choices
        random.shuffle(options)
        self.current = {"word": self.wordbook.get(wid), "options": options}
        self.answered = False
        self.correct_index = next(i for i, o in enumerate(options) if o["_id"] == wid)
        return self.current

    def _build_review(self):
        """错词队列: 只取错题（未重新答对优先，已答对过的也再考一次），答对为止。"""
        self.set_level(self.level)
        pending = []
        passed = []
        for w in self.pool:
            st = self.progress.word_stat(w["_id"])
            if st["wrong"] > 0:
                (pending if not st.get("passed") else passed).append(w["_id"])
        random.shuffle(pending)
        random.shuffle(passed)
        if not pending and not passed:
            return []
        self.round_size = len(pending) + len(passed)
        return pending + passed

    def _build_queue(self):
        self.set_level(self.level)
        self._done_words = set()
        self._requeue = []
        self._recheck = []
        self._used_words = set()
        self.round_wrongs = 0
        if self.mode == "review":
            ordered = self._build_review()
            self.queue = ordered
            self._total = len(ordered)
            return

        pool = self.pool
        wrong, new, skipped, mastered = [], [], [], []
        indices = list(range(len(pool)))
        random.shuffle(indices)
        for idx in indices:
            wid = pool[idx]["_id"]
            st = self.progress.word_stat(wid)
            if self.progress.is_mastered(wid):
                mastered.append((wid, -st["correct"]))
            elif st["wrong"] > 0:
                wrong.append((wid, -st["wrong"]))
            elif st["correct"] > 0:
                new.append((wid, -st["correct"]))
            else:
                skipped.append((wid, random.random()))
        wrong.sort(key=lambda x: x[1])
        new.sort(key=lambda x: x[1])
        ordered = [i for i, _ in wrong] + [i for i, _ in new] + [i for i, _ in skipped] + [i for i, _ in mastered]
        n = min(self.per_round or len(ordered), len(ordered))
        self.queue = ordered[:n]
        self.round_size = n
        self._total = n

    def progress_counts(self):
        """返回 (已答对的不同单词数, 本组总单词数)。"""
        return len(self._done_words), self._total

    def finished(self):
        """本轮是否结束: 队列、待重考、待抽查均空。"""
        if self._recheck and not self.queue:
            pending = list(self._recheck)
            self._recheck = []
            for wid in pending:
                if self.progress.is_mastered(wid) or self.progress.is_pending_wrong(wid):
                    continue  # 已达标或仍待重考的词不抽查
                self.queue.append(wid)
            random.shuffle(self.queue)
        return not (self.queue or self._requeue or self._recheck)

    def next_question(self):
        if self._recheck and not self.queue:
            # 抽查: 等到主队列清空后，把本轮答对的词再考一遍（答错则重新排队）
            self.finished()
        if not self.queue:
            self.answered = True
            return None
        if self._requeue:
            wid = self._requeue.pop(0)
        else:
            wid = self.queue.pop(0)
        return self._next_from(self.pool, wid)

    def check(self, picked_index):
        if self.answered:
            return picked_index == self.correct_index
        self.answered = True
        wid = self.current["word"]["_id"]
        ok = picked_index == self.correct_index
        self.progress.record(wid, ok)
        if self.mode == "review":
            self.progress.record_review(ok)
        if not ok:
            self.round_wrongs += 1
            if self.mode == "review":
                self._requeue.append(wid)
            else:
                self.queue.append(wid)          # 答错（含抽查答错）: 本组内重新考，直到答对
            return ok
        if self.mode == "review":
            self._done_words.add(wid)
        elif wid not in self._done_words:
            self._done_words.add(wid)
            self._recheck.append(wid)           # 答对的词组末再抽查一次
        return ok


# ---------------------------------------------------------------- 界面层
class WordMemorizerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1060x820+40+20")
        self.root.minsize(920, 820)
        self.root.configure(bg=COLORS["bg"])

        try:
            self.wordbook = WordBook(WORDS_FILE)
        except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
            messagebox.showerror("加载失败", str(exc))
            raise SystemExit(1)

        self.progress = Progress(PROGRESS_FILE)
        self.per_round = 10
        self.level = ALL_LEVELS
        self.quiz = Quiz(self.wordbook, self.progress, self.level, self.per_round)

        self.round_answered = 0
        self.round_correct = 0
        self.round_over = False
        self.option_buttons = []
        self.level_buttons = {}

        self._init_fonts()
        self._build_ui()
        self._bind_keys()
        self.set_level(ALL_LEVELS, start=False)
        self.start_round()

    # ---------------- 字体
    def _init_fonts(self):
        base = "Microsoft YaHei UI"
        try:
            families = set(tkfont.families(self.root))
            if base not in families:
                base = "Segoe UI"
        except tk.TclError:
            base = "TkDefaultFont"
        self.f_word = tkfont.Font(family=base, size=34, weight="bold")
        self.f_sub = tkfont.Font(family=base, size=12)
        self.f_option = tkfont.Font(family=base, size=14)
        self.f_body = tkfont.Font(family=base, size=11)
        self.f_small = tkfont.Font(family=base, size=9)
        self.f_h1 = tkfont.Font(family=base, size=16, weight="bold")
        self.f_stat = tkfont.Font(family=base, size=18, weight="bold")
        self.f_pill = tkfont.Font(family=base, size=12, weight="bold")
        self.f_sum = tkfont.Font(family=base, size=15, weight="bold")

    # ---------------- 界面搭建
    def _build_ui(self):
        self.root.columnconfigure(0, weight=0, minsize=270)
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(0, weight=1)

        # 左侧栏
        side = tk.Frame(self.root, bg=COLORS["card"], width=270)
        side.grid(row=0, column=0, sticky="nsew")
        side.grid_propagate(False)

        tk.Label(side, text="📚 单词背诵", font=self.f_h1, bg=COLORS["card"], fg=COLORS["text"]).grid(
            row=0, column=0, padx=22, pady=(8, 0), sticky="w"
        )
        counts = self.wordbook.counts()
        total = len(self.wordbook.words)
        sub = "  ".join(f"{LEVELS[lv][1]} {counts[lv]}" for lv in LEVEL_ORDER)
        tk.Label(side, text=f"CET-4 词库 {total} 词\n{sub}", font=self.f_small, bg=COLORS["card"],
                 fg=COLORS["sub"], justify="left").grid(row=1, column=0, padx=22, pady=(0, 4), sticky="w")

        # 级别选择
        tk.Label(side, text="选择背诵级别", font=self.f_body, bg=COLORS["card"], fg=COLORS["sub"]).grid(
            row=2, column=0, padx=22, pady=(0, 2), sticky="w"
        )
        lv_box = tk.Frame(side, bg=COLORS["card"])
        lv_box.grid(row=3, column=0, padx=16, pady=(0, 6), sticky="ew")
        lv_box.columnconfigure(0, weight=1)
        row_idx = 0
        for key in [ALL_LEVELS] + LEVEL_ORDER:
            self._level_row(lv_box, row_idx, key)
            row_idx += 1

        # 分隔线
        tk.Frame(side, bg=COLORS["border"], height=1).grid(row=4, column=0, padx=20, sticky="ew", pady=(4, 10))

        # 总统计
        self.stat_labels = {}
        stats = [("accuracy", "总正确率"), ("streak", "连对"), ("days", "学习天数")]
        stat_frame = tk.Frame(side, bg=COLORS["card"])
        stat_frame.grid(row=6, column=0, padx=18, sticky="ew")
        for i in range(3):
            stat_frame.columnconfigure(i, weight=1)
        for i, (key, title) in enumerate(stats):
            box = tk.Frame(stat_frame, bg=COLORS["bg"])
            box.grid(row=0, column=i, padx=2, sticky="nsew")
            value = tk.Label(box, text="0", font=self.f_stat, bg=COLORS["bg"], fg=COLORS["primary"])
            value.pack(pady=(6, 0))
            tk.Label(box, text=title, font=self.f_small, bg=COLORS["bg"], fg=COLORS["sub"]).pack(pady=(0, 6))
            self.stat_labels[key] = value

        # 汇总卡片: 背过 / 没背过
        summary = tk.Frame(side, bg=COLORS["card"])
        summary.grid(row=5, column=0, padx=18, pady=(6, 0), sticky="ew")
        for i in range(2):
            summary.columnconfigure(i, weight=1)
        self.summary_labels = {}
        for i, (key, title, color) in enumerate(
            [("studied", "背过的词", COLORS["primary"]), ("unstudied", "没背过的词", COLORS["sub"])]
        ):
            box = tk.Frame(summary, bg=COLORS["bg"])
            box.grid(row=0, column=i, padx=2, sticky="nsew")
            val = tk.Label(box, text="0", font=self.f_sum, bg=COLORS["bg"], fg=color)
            val.pack(pady=(6, 0))
            tk.Label(box, text=title, font=self.f_small, bg=COLORS["bg"], fg=COLORS["sub"]).pack(pady=(0, 6))
            self.summary_labels[key] = val

        # 底部按钮
        btn_frame = tk.Frame(side, bg=COLORS["card"])
        btn_frame.grid(row=20, column=0, padx=14, pady=(0, 0), sticky="ew")
        btn_frame.columnconfigure(0, weight=1)
        self._side_button(btn_frame, 0, "查看汇总", self.show_summary)
        self._side_button(btn_frame, 1, "查看错题本", self.show_wrong_words)
        self._side_button(btn_frame, 2, "错词重考", self.start_review)
        self._side_button(btn_frame, 3, "设置", self.show_settings)
        self._side_button(btn_frame, 4, "清空进度", self.confirm_reset)
        side.rowconfigure(19, weight=1)
        side.rowconfigure(20, weight=0)

        # 右侧主区域
        main = tk.Frame(self.root, bg=COLORS["bg"])
        main.grid(row=0, column=1, sticky="nsew", padx=26, pady=22)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)

        # 顶部: 当前级别 + 本组进度
        top = tk.Frame(main, bg=COLORS["bg"])
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(1, weight=1)
        self.level_pill = tk.Label(top, text="", font=self.f_pill, bg=COLORS["primary"], fg="white",
                                   padx=14, pady=4)
        self.level_pill.grid(row=0, column=0, sticky="w")
        self.round_label = tk.Label(top, text="", font=self.f_body, bg=COLORS["bg"], fg=COLORS["sub"])
        self.round_label.grid(row=0, column=1, sticky="e")
        self.progress_bar = tk.Canvas(top, height=8, bg=COLORS["border"], highlightthickness=0, bd=0)
        self.progress_bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.progress_fill = self.progress_bar.create_rectangle(0, 0, 0, 8, fill=COLORS["primary"], width=0)

        # 题卡
        card = tk.Frame(main, bg=COLORS["card"], highlightbackground=COLORS["border"], highlightthickness=1)
        card.grid(row=1, column=0, sticky="nsew", pady=(14, 0))
        card.columnconfigure(0, weight=1)
        card.rowconfigure(2, weight=1)
        card.rowconfigure(5, weight=1)

        self.question_hint = tk.Label(card, text="请选择正确的中文释义", font=self.f_sub, bg=COLORS["card"], fg=COLORS["sub"])
        self.question_hint.grid(row=0, column=0, pady=(20, 0))

        self.word_label = tk.Label(card, text="", font=self.f_word, bg=COLORS["card"], fg=COLORS["text"])
        self.word_label.grid(row=1, column=0, pady=(2, 4))

        # 选项区
        opt_wrap = tk.Frame(card, bg=COLORS["card"])
        opt_wrap.grid(row=3, column=0, padx=40, sticky="ew")
        opt_wrap.columnconfigure(0, weight=1)
        opt_wrap.columnconfigure(1, weight=1)
        self.option_buttons = []
        self._create_option_buttons(opt_wrap)

        # 反馈区
        self.feedback = tk.Label(card, text="", font=self.f_body, bg=COLORS["card"], fg=COLORS["success"], justify="left")
        self.feedback.grid(row=4, column=0, padx=40, pady=(10, 0), sticky="w")

        bottom = tk.Frame(card, bg=COLORS["card"])
        bottom.grid(row=6, column=0, padx=40, pady=(8, 20), sticky="ew")
        bottom.columnconfigure(0, weight=1)
        self.tip = tk.Label(bottom, text="", font=self.f_body, bg=COLORS["card"], fg=COLORS["sub"])
        self.tip.grid(row=0, column=0, sticky="w")
        self.next_btn = tk.Button(
            bottom, text="下一题  ▶", command=self.next_question,
            font=self.f_option, bg=COLORS["primary"], fg="white",
            activebackground=COLORS["primary_dark"], activeforeground="white",
            relief="flat", bd=0, padx=26, pady=8, cursor="hand2",
        )
        self.next_btn.grid(row=0, column=1, sticky="e")

        self.refresh_stats()

    def _level_row(self, parent, row, key):
        if key == ALL_LEVELS:
            color = COLORS["primary"]
            title = "全部级别"
            desc = ""
        else:
            title, _, color, desc = LEVELS[key]
        frame = tk.Frame(parent, bg=COLORS["bg"], highlightthickness=0)
        frame.grid(row=row, column=0, sticky="ew")
        frame.columnconfigure(0, weight=3)
        frame.columnconfigure(1, weight=0)

        btn = tk.Button(
            frame, text="", font=self.f_body, anchor="w", bd=0, relief="flat",
            padx=8, pady=0, cursor="hand2", bg=COLORS["bg"],
            command=lambda k=key: self.set_level(k),
        )
        btn.grid(row=0, column=0, columnspan=2, sticky="ew")

        bar_bg = tk.Frame(frame, bg=COLORS["border"], height=4)
        bar_bg.grid(row=1, column=0, padx=(10, 8), sticky="ew")
        bar_bg.grid_propagate(False)
        bar_fill = tk.Frame(bar_bg, bg=color, height=4)
        bar_fill.place(x=0, y=0, relwidth=0, relheight=1)

        value = tk.Label(frame, text="", font=self.f_small, bg=COLORS["bg"], fg=COLORS["sub"], height=1)
        value.grid(row=1, column=1, padx=(0, 10), sticky="e")

        self.level_buttons[key] = {"btn": btn, "title": title, "desc": desc,
                                   "color": color, "fill": bar_fill, "label": value, "frame": frame, "bar_bg": bar_bg}

    def _create_option_buttons(self, parent):
        for i in range(4):
            btn = tk.Button(
                parent, text="", font=self.f_option, bg=COLORS["bg"], fg=COLORS["text"],
                activebackground=COLORS["border"], relief="flat", bd=0, anchor="w",
                padx=16, pady=12, cursor="hand2", justify="left",
                wraplength=340, disabledforeground=COLORS["text"],
                command=lambda idx=i: self.choose(idx),
            )
            btn.grid(row=i // 2, column=i % 2, sticky="ew", padx=6, pady=6)
            self.option_buttons.append(btn)

    def _side_button(self, parent, row, text, command):
        b = tk.Button(
            parent, text=text, command=command, font=self.f_body,
            bg=COLORS["card"], fg=COLORS["text"], activebackground=COLORS["bg"],
            relief="flat", bd=0, anchor="w", padx=12, pady=1, cursor="hand2",
        )
        b.grid(row=row, column=0, sticky="ew", pady=0)

    # ---------------- 键盘
    def _bind_keys(self):
        for i in range(4):
            self.root.bind(str(i + 1), lambda e, idx=i: self.choose(idx))
        self.root.bind("<space>", lambda e: self.handle_space())
        self.root.bind("<Return>", lambda e: self.handle_space())
        self.root.bind("<Escape>", lambda e: self.root.destroy())

    def handle_space(self):
        if self.round_over:
            self.start_round()
        elif self.quiz.answered:
            self.next_question()

    # ---------------- 级别切换
    def set_level(self, level, start=True):
        self.level = level
        self.quiz.set_level(level)
        n_words = len(self.wordbook.select(level))
        if n_words == 0:
            messagebox.showinfo("提示", f"「{level_name(level)}」级别暂无词汇。", parent=self.root)
            self.level = ALL_LEVELS
            self.quiz.set_level(self.level)
            n_words = len(self.wordbook.words)

        self.level_pill.config(
            text=f"当前级别: {level_name(level)}  ({n_words} 词)",
            bg=COLORS["primary"] if level == ALL_LEVELS else LEVELS[level][2],
        )
        self.refresh_level_buttons()
        if start:
            self.start_round()

    def refresh_level_buttons(self):
        active = COLORS["primary"] if self.level == ALL_LEVELS else LEVELS[self.level][2]
        for key, info in self.level_buttons.items():
            is_active = key == self.level
            info["frame"].config(bg=COLORS["card"])
            info["btn"].config(bg=COLORS["card"], fg=COLORS["text"])
            info["label"].config(bg=COLORS["card"])
            info["bar_bg"].config(bg=COLORS["border"])
            if is_active:
                info["btn"].config(bg=active, fg="white", font=tkfont.Font(
                    family=self.f_body.actual("family"), size=11, weight="bold"))
                info["label"].config(bg=active, fg="white")
                info["bar_bg"].config(bg=active)
            else:
                info["btn"].config(bg=COLORS["card"], fg=COLORS["text"], font=self.f_body)

            summ = self.progress.level_summary(self.wordbook, key)
            name = "全部" if key == ALL_LEVELS else LEVELS[key][0]
            info["btn"].config(text=f"  {name}   {summ['mastered']}/{summ['total']}")
            info["label"].config(text=f"{summ['mastered'] / summ['total']:.0%}" if summ["total"] else "0%")

    def refresh_level_bars(self):
        for key, info in self.level_buttons.items():
            summ = self.progress.level_summary(self.wordbook, key)
            info["btn"].config(
                text=f"  {'全部' if key == ALL_LEVELS else LEVELS[key][0]}   {summ['mastered']}/{summ['total']}")
            info["label"].config(text=f"{summ['mastered'] / summ['total']:.0%}" if summ["total"] else "0%")
            info["fill"].place(x=0, y=0, relwidth=summ["mastered"] / summ["total"] if summ["total"] else 0,
                               relheight=1)

    # ---------------- 流程
    def start_round(self):
        """开始新的一组（学习模式）。"""
        self.quiz.leave_review()
        n_words = len(self.wordbook.select(self.level))
        if n_words == 0:
            self.level = ALL_LEVELS
            self.quiz.set_level(self.level)
        self.round_over = False
        self.quiz.per_round = self.per_round
        self.quiz._build_queue()
        self.round_answered = 0
        self.round_correct = 0
        self.show_question()

    def start_review(self):
        """错词重考：只考错题，答错就反复考，直到答对为止。"""
        self.quiz.set_level(self.level)
        pending = self.progress.wrong_words(self.wordbook, self.level)
        if not pending:
            messagebox.showinfo("错词重考", f"「{level_name(self.level)}」暂无错题，先去背一背吧。", parent=self.root)
            return
        self.quiz.enter_review()
        self.round_over = False
        self.quiz.per_round = self.per_round
        self.quiz._build_queue()
        self.round_answered = 0
        self.round_correct = 0
        self.level_pill.config(
            text=f"错词重考 · {level_name(self.level)}  ({self.quiz.round_size} 词)",
            bg=COLORS["danger"],
        )
        self.show_question()

    def show_question(self):
        question = self.quiz.next_question()
        if question is None:
            self._show_round_result()
            return

        word = question["word"]
        self.word_label.config(text=word["word"])
        lv = LEVELS[word["level"]]
        mode_text = "错词重考 · 答错会再考，直到答对" if self.quiz.mode == "review" else "请选择正确的中文释义"
        self.question_hint.config(text=f"{mode_text} · {lv[0]}", fg=lv[2] if self.quiz.mode != "review" else COLORS["danger"])
        self.feedback.config(text="")
        self.tip.config(text="快捷键: 1 / 2 / 3 / 4 选择答案")
        self.next_btn.config(state="disabled", text="下一题  ▶", command=self.next_question)

        for i, btn in enumerate(self.option_buttons):
            option = question["options"][i]
            btn.config(
                text=f"{i + 1}.  {option['meaning']}",
                state="normal",
                bg=COLORS["bg"],
                fg=COLORS["text"],
                disabledforeground=COLORS["text"],
            )
        self._update_round_progress()

    def choose(self, index):
        if self.round_over or self.quiz.answered or self.quiz.current is None:
            return
        if index >= len(self.quiz.current["options"]):
            return
        word = self.quiz.current["word"]
        correct = self.quiz.check(index)
        right_idx = self.quiz.correct_index
        self.round_answered += 1
        if correct:
            self.round_correct += 1

        for i, btn in enumerate(self.option_buttons):
            btn.config(state="disabled", cursor="arrow")
            if i == right_idx:
                btn.config(bg="#DFF3E6", fg=COLORS["success"], disabledforeground=COLORS["success"])
            elif i == index:
                btn.config(bg="#FBE1E5", fg=COLORS["danger"], disabledforeground=COLORS["danger"])
            else:
                btn.config(bg=COLORS["bg"], disabledforeground=COLORS["sub"])

        pos = f"{word['pos']} " if word["pos"] else ""
        detail = f"{pos}{word['meaning']}"
        if word["example"]:
            detail += f"\n例句: {word['example']}"
        lv = LEVELS[word["level"]]
        head = "✅ 回答正确!" if correct else "❌ 回答错误!  正确释义见绿色选项"
        if not correct:
            head += " · 这个词会重新考，直到答对"
        self.feedback.config(
            text=f"{head}  [{lv[0]}]  {detail}",
            fg=COLORS["success"] if correct else COLORS["danger"],
        )
        self.tip.config(text="按空格 / 回车 进入下一题")
        self.next_btn.config(state="normal", text="下一题  ▶")
        self._update_round_progress()
        self.refresh_stats()

    def next_question(self):
        if not self.quiz.answered:
            return
        if self.quiz.finished():
            self._show_round_result()
            return
        self.show_question()

    def _show_round_result(self):
        rate = self.round_correct / self.round_answered if self.round_answered else 0
        review = self.quiz.mode == "review"
        self.word_label.config(text="🎉 本组完成!" if not review else "✅ 错词全部答对!")
        self.question_hint.config(
            text=f"{level_name(self.level)} · 共作答 {self.round_answered} 题, 正确 {self.round_correct} 题, 正确率 {rate:.0%}",
            fg=COLORS["sub"],
        )
        for btn in self.option_buttons:
            btn.config(text="", state="disabled", bg=COLORS["bg"])
        if review:
            self.feedback.config(text="本轮错词已全部重考答对，继续保持!", fg=COLORS["success"])
        else:
            self.feedback.config(text="换一组 / 换级别，继续加油!", fg=COLORS["primary"])
        self.tip.config(text="按空格 / 回车 开始新的一组")
        self.round_over = True
        self.next_btn.config(state="normal", text="再来一组  ↻", command=self.start_round)
        if review:
            self._restore_level_pill()
        self._update_round_progress(done=True)
        self.refresh_stats()

    def _restore_level_pill(self):
        n_words = len(self.wordbook.select(self.level))
        self.level_pill.config(
            text=f"当前级别: {level_name(self.level)}  ({n_words} 词)",
            bg=COLORS["primary"] if self.level == ALL_LEVELS else LEVELS[self.level][2],
        )

    def _update_round_progress(self, done=False):
        done_words, total_words = self.quiz.progress_counts()
        total = max(total_words, 1)
        review = self.quiz.mode == "review"
        label = "错词重考" if review else "本组"
        self.round_label.config(text=f"{label}: {done_words} / {total_words} 词 · 作答 {self.round_answered}")
        self.root.update_idletasks()
        width = self.progress_bar.winfo_width() or 1
        ratio = 1.0 if done else min(done_words / total, 1.0)
        color = COLORS["danger"] if review else (
            COLORS["primary"] if self.level == ALL_LEVELS else LEVELS[self.level][2])
        self.progress_bar.itemconfig(self.progress_fill, fill=color)
        self.progress_bar.coords(self.progress_fill, 0, 0, int(width * ratio), 8)

    def refresh_stats(self):
        self.stat_labels["accuracy"].config(text=f"{self.progress.accuracy():.0%}")
        self.stat_labels["streak"].config(text=str(self.progress.data["streak"]))
        self.stat_labels["days"].config(text=str(len(self.progress.data["days"])))
        summ = self.progress.level_summary(self.wordbook, ALL_LEVELS)
        self.summary_labels["studied"].config(text=str(summ["studied"]))
        self.summary_labels["unstudied"].config(text=str(summ["unstudied"]))
        self.refresh_level_bars()

    # ---------------- 对话框
    def show_summary(self):
        """汇总: 背过的词 / 没背过的词 / 错词，按级别统计。"""
        win = self._modal_window("学习汇总", "760x600")
        win.columnconfigure(0, weight=1)
        win.rowconfigure(3, weight=1)

        tk.Label(win, text="学习汇总", font=self.f_h1, bg=COLORS["card"], fg=COLORS["text"]).grid(
            row=0, column=0, padx=20, pady=(16, 2), sticky="w"
        )
        tk.Label(
            win,
            text="背过的词 = 做过题（不论对错）；没背过的词 = 从未做过题；掌握 = 背过且答对达到要求。",
            font=self.f_small, bg=COLORS["card"], fg=COLORS["sub"],
        ).grid(row=1, column=0, padx=20, pady=(0, 8), sticky="w")

        table = tk.Frame(win, bg=COLORS["card"])
        table.grid(row=2, column=0, padx=20, pady=(0, 8), sticky="ew")
        heads = ["", "总数", "背过", "没背过", "已掌握", "错词"]
        for c, h in enumerate(heads):
            tk.Label(table, text=h, font=self.f_body, bg=COLORS["card"], fg=COLORS["sub"],
                     width=8 if c else 10, anchor="w" if c == 0 else "e").grid(
                row=0, column=c, padx=(0, 6), pady=(0, 4), sticky="w" if c == 0 else "e")
        for r, key in enumerate([ALL_LEVELS] + LEVEL_ORDER, start=1):
            summ = self.progress.level_summary(self.wordbook, key)
            wrong_n = len(self.progress.wrong_words(self.wordbook, key))
            color = COLORS["text"] if key == ALL_LEVELS else LEVELS[key][2]
            row = [(level_name(key), color), (summ["total"], None), (summ["studied"], COLORS["primary"]),
                   (summ["unstudied"], COLORS["sub"]), (summ["mastered"], COLORS["success"]),
                   (wrong_n, COLORS["danger"])]
            for c, (val, col) in enumerate(row):
                tk.Label(table, text=str(val), font=self.f_body, bg=COLORS["card"],
                         fg=col or COLORS["text"], width=8 if c else 10,
                         anchor="w" if c == 0 else "e").grid(
                    row=r, column=c, padx=(0, 6), pady=2, sticky="w" if c == 0 else "e")

        # 单词明细（可滚动）
        frame = tk.Frame(win, bg=COLORS["card"])
        frame.grid(row=3, column=0, sticky="nsew", padx=20, pady=(0, 16))
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        scroll = tk.Scrollbar(frame)
        scroll.grid(row=0, column=1, sticky="ns")
        text = tk.Text(
            frame, font=self.f_body, wrap="word", yscrollcommand=scroll.set,
            bg=COLORS["bg"], fg=COLORS["text"], relief="flat", padx=12, pady=10,
        )
        text.grid(row=0, column=0, sticky="nsew")
        scroll.config(command=text.yview)

        def render_rows(title, rows):
            text.insert("end", f"{title}（{len(rows)}）\n", "head")
            if not rows:
                text.insert("end", "  （无）\n")
            for w in rows[:300]:
                lv = LEVELS[w["level"]]
                text.insert("end", f"[{lv[0]}] ", f"lvl_{w['level']}")
                text.insert("end", f"{w['word']}  -  {w['meaning']}\n")
            if len(rows) > 300:
                text.insert("end", f"  … 其余 {len(rows) - 300} 条略\n")
            text.insert("end", "\n")

        text.tag_config("head", foreground=COLORS["primary"], font=self.f_pill)
        for lv in LEVEL_ORDER:
            text.tag_config(f"lvl_{lv}", foreground=LEVELS[lv][2])

        studied = [w for w in self.wordbook.words if self.progress.is_studied(w["_id"])]
        unstudied = [w for w in self.wordbook.words if not self.progress.is_studied(w["_id"])]
        wrong = [w for w, _ in self.progress.wrong_words(self.wordbook)]
        render_rows("背过的词", studied)
        render_rows("没背过的词", unstudied)
        render_rows("错词（待重考到答对）", wrong)
        text.config(state="disabled")

    def show_wrong_words(self):
        win = self._modal_window("错题本", "780x560")
        win.columnconfigure(0, weight=1)
        win.rowconfigure(3, weight=1)

        tk.Label(win, text="错题本", font=self.f_h1, bg=COLORS["card"], fg=COLORS["text"]).grid(
            row=0, column=0, padx=20, pady=(16, 2), sticky="w"
        )
        tk.Label(
            win, text="答错后会反复重考，直到答对为止；答对后移出错题本（掌握还需累计答对 "
                      f"{MASTERY_THRESHOLD} 次）。",
            font=self.f_body, bg=COLORS["card"], fg=COLORS["sub"],
        ).grid(row=1, column=0, padx=20, pady=(0, 6), sticky="w")

        # 级别筛选
        filter_row = tk.Frame(win, bg=COLORS["card"])
        filter_row.grid(row=2, column=0, padx=20, pady=(0, 8), sticky="w")
        self._wrong_filter = tk.StringVar(value=ALL_LEVELS)
        boxes = [("all", "全部")] + [(k, LEVELS[k][0]) for k in LEVEL_ORDER]
        for k, text in boxes:
            rb = tk.Radiobutton(
                filter_row, text=text, value=k, variable=self._wrong_filter,
                font=self.f_body, bg=COLORS["card"], fg=COLORS["text"],
                selectcolor=COLORS["bg"], activebackground=COLORS["card"],
            )
            rb.pack(side="left", padx=(0, 8))

        frame = tk.Frame(win, bg=COLORS["card"])
        frame.grid(row=3, column=0, sticky="nsew", padx=20, pady=(0, 16))
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        scroll = tk.Scrollbar(frame)
        scroll.grid(row=0, column=1, sticky="ns")
        text = tk.Text(
            frame, font=self.f_body, wrap="word", yscrollcommand=scroll.set,
            bg=COLORS["bg"], fg=COLORS["text"], relief="flat", padx=12, pady=10,
        )
        text.grid(row=0, column=0, sticky="nsew")
        scroll.config(command=text.yview)
        text.tag_config("lvl_high", foreground=LEVELS["high"][2])
        text.tag_config("lvl_mid", foreground=LEVELS["mid"][2])
        text.tag_config("lvl_low", foreground=LEVELS["low"][2])
        text.tag_config("lvl_basic", foreground=LEVELS["basic"][2])

        def render(*_):
            text.config(state="normal")
            text.delete("1.0", "end")
            wrong = self.progress.wrong_words(self.wordbook, self._wrong_filter.get())
            if not wrong:
                text.insert("end", "暂无错题，保持好状态! 🎉\n")
            for word, cnt in wrong:
                pos = f"{word['pos']} " if word["pos"] else ""
                lv = LEVELS[word["level"]]
                text.insert("end", f"[{lv[0]}] ", f"lvl_{word['level']}")
                text.insert("end", f"{word['word']}   ({pos}{word['meaning']})   已错 {cnt} 次\n\n")
            text.config(state="disabled")

        for k, _ in boxes:
            self._wrong_filter.trace_add  # noqa: B018
        self._wrong_filter.trace_add("write", render)
        render()

    def show_settings(self):
        win = self._modal_window("设置", "460x420")
        win.columnconfigure(0, weight=1)

        tk.Label(win, text="每轮题目数量", font=self.f_h1, bg=COLORS["card"], fg=COLORS["text"]).grid(
            row=0, column=0, padx=24, pady=(20, 2), sticky="w"
        )
        value = tk.IntVar(value=self.per_round)
        tk.Scale(
            win, from_=5, to=50, orient="horizontal", resolution=5, length=380,
            variable=value, bg=COLORS["card"], highlightthickness=0,
            font=self.f_body, troughcolor=COLORS["bg"],
        ).grid(row=1, column=0, padx=24, sticky="w")

        tk.Label(win, text="默认背诵级别", font=self.f_h1, bg=COLORS["card"], fg=COLORS["text"]).grid(
            row=2, column=0, padx=24, pady=(16, 2), sticky="w"
        )
        level_var = tk.StringVar(value=self.level)
        level_row = tk.Frame(win, bg=COLORS["card"])
        level_row.grid(row=3, column=0, padx=24, sticky="w")
        for k, text in [("all", "全部")] + [(k, LEVELS[k][0]) for k in LEVEL_ORDER]:
            tk.Radiobutton(
                level_row, text=text, value=k, variable=level_var,
                font=self.f_body, bg=COLORS["card"], fg=COLORS["text"],
                selectcolor=COLORS["bg"], activebackground=COLORS["card"],
            ).pack(side="left", padx=(0, 8))

        counts = self.wordbook.counts()
        legend = "  ".join(f"{LEVELS[k][0]} {counts[k]}" for k in LEVEL_ORDER)
        tk.Label(
            win, text=f"已掌握判定: 答对 {MASTERY_THRESHOLD} 次（且必须背过）\n"
                      f"错词重考: 答错会反复考，直到答对为止\n"
                      f"级别分布: {legend}\n进度保存在同目录 progress.json",
            font=self.f_body, bg=COLORS["card"], fg=COLORS["sub"], justify="left",
        ).grid(row=4, column=0, padx=24, pady=(18, 0), sticky="w")

        def save():
            self.per_round = max(5, min(50, int(value.get())))
            self.quiz.per_round = self.per_round
            win.destroy()
            if messagebox.askyesno("设置已保存", "每轮题量将在下一组生效。\n现在立即开始新的一组吗?", parent=self.root):
                self.set_level(level_var.get())

        tk.Button(
            win, text="保存", command=save, font=self.f_option,
            bg=COLORS["primary"], fg="white", activebackground=COLORS["primary_dark"],
            activeforeground="white", relief="flat", bd=0, padx=26, pady=6, cursor="hand2",
        ).grid(row=5, column=0, sticky="e", padx=24, pady=18)

    def confirm_reset(self):
        if not messagebox.askyesno("确认清空", "将删除所有级别的学习进度(含错题记录)，确定吗?", parent=self.root):
            return
        self.progress.reset()
        self.refresh_stats()
        messagebox.showinfo("已清空", "学习进度已重置。", parent=self.root)
        self.start_round()

    def _modal_window(self, title, geometry):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.geometry(geometry)
        win.configure(bg=COLORS["card"])
        win.transient(self.root)
        win.grab_set()
        win.resizable(False, True)
        return win


def main():
    root = tk.Tk()
    try:
        root.tk.call("tk", "scaling", 1.2)
    except tk.TclError:
        pass
    WordMemorizerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
