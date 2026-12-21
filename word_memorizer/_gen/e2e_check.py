import sys
sys.path.insert(0, ".")
import tkinter as tk
from pathlib import Path
import main

STATE = Path("_gen/test_tmp"); STATE.mkdir(parents=True, exist_ok=True)
PROGRESS = STATE / "e2e_progress.json"
LOG = []


def log(*args):
    line = " ".join(str(a) for a in args)
    LOG.append(line)
    print(line)


def assert_eq(label, got, expect):
    ok = got == expect
    log(("PASS " if ok else "FAIL ") + label, "=>", got, "" if ok else f"(expect {expect})")
    if not ok:
        raise SystemExit(1)


if PROGRESS.exists():
    PROGRESS.unlink()

root = tk.Tk()
app = main.WordMemorizerApp(root)
app.progress = main.Progress(PROGRESS)
app.quiz.progress = app.progress
app.progress.save()
root.update()

log("== 1. 级别字段 / 词库规模")
assert_eq("words.json 全部有 level", all(w["level"] in main.LEVELS for w in app.wordbook.words), True)
counts = app.wordbook.counts()
log("counts", counts)
assert_eq("total", sum(counts.values()), 4257)
assert_eq("basic 保留", counts["basic"], 109)

log("== 2. 级别选择器")
for lv in ["basic", "high", "mid", "low", "all"]:
    app.set_level(lv)
    root.update()
    pool = app.wordbook.select(lv) if lv != "all" else app.wordbook.words
    assert_eq(f"switch {lv}", (app.level, app.quiz.level, len(app.quiz.pool)), (lv, lv, len(pool)))
    assert_eq(f"pill {lv}", app.level_pill.cget("text").startswith("当前级别"), True)
    assert_eq(f"quiz word level {lv}", lv == "all" or app.quiz.current["word"]["level"] == lv, True)
assert_eq("buttons", list(app.level_buttons.keys()), ["all", "basic", "high", "mid", "low"])

log("== 3. 答题流程（每级别出题都属于该级别；答错的词会重考，直到答对）")
app.progress.reset()
app.set_level("low")
app.quiz.per_round = 10
app.start_round()
round_ids = list(app.quiz.queue)
assert_eq("low round size", app.quiz._total, 10)   # 首题已出，队列里剩 9 个
answered = 0
first_try_wrong = 0
first_seen = set()
while not app.round_over:
    w = app.quiz.current["word"]
    assert_eq("low question level", w["level"], "low")
    # 每个词第一次出现故意答错，之后答对
    wid_now = w["_id"]
    first_time = wid_now not in first_seen
    first_seen.add(wid_now)
    if first_time and first_try_wrong < 5:
        idx = (app.quiz.correct_index + 1) % 4
        first_try_wrong += 1
    else:
        idx = app.quiz.correct_index
    app.choose(idx)
    root.update()
    answered += 1
    app.next_question()
    root.update()
    assert_eq("loop guard", answered < 200, True)
assert_eq("low answered (re-tests included)", answered > 10, True)
assert_eq("retests happened", first_try_wrong, 5)
assert_eq("round over", app.round_over, True)
assert_eq("learn round answered all 10 words", app.quiz.progress_counts()[0], 10)
assert_eq("all low words answered right at end", len(app.progress.wrong_words(app.wordbook, "low")), 0)

log("== 4. 按级别进度（答对的词组内重考过，错词已重考到答对 -> 错题本应为空）")
wrong_n = len(app.progress.wrong_words(app.wordbook, "low"))
log("low pending wrong", wrong_n)
assert_eq("no pending wrong after retests", wrong_n, 0)
# 单独造一个错词用于错题本筛选测试
app.set_level("low")
lw = app.wordbook.select("low")[0]
app.progress.record(lw["_id"], False)
assert_eq("wrong tracked after a fresh miss", len(app.progress.wrong_words(app.wordbook, "low")), 1)
assert_eq("wrong filtered by other level", len(app.progress.wrong_words(app.wordbook, "high")), 0)
assert_eq("wrong all", len(app.progress.wrong_words(app.wordbook, main.ALL_LEVELS)), len(app.progress.wrong_words(app.wordbook)))
app.progress.record(lw["_id"], True)
assert_eq("answering right clears pending wrong", len(app.progress.wrong_words(app.wordbook, "low")), 0)
app.refresh_level_bars()
low_btn = app.level_buttons["low"]["btn"].cget("text")
log("low button", low_btn.strip())
assert_eq("low bar shows 0 mastered", f"0/{counts['low']}" in low_btn, True)

# 掌握判定：high 前 3 个词各答对 2 次
log("== 5. 掌握判定与级别进度条")
app.set_level("high")
first3 = [w["_id"] for w in app.wordbook.select("high")[:3]]
for _ in range(2):
    for wid in first3:
        app.progress.record(wid, True)
app.refresh_level_bars()
high_text = app.level_buttons["high"]["btn"].cget("text")
log("high button", high_text.strip(), "bar", app.level_buttons["high"]["fill"].place_info()["relwidth"])
assert_eq("high mastered=3", f"3/{counts['high']}" in high_text, True)

log("== 6. 进度持久化")
app.progress.save()
saved = main.Progress(PROGRESS)
assert_eq("total saved", saved.data["total"], app.progress.data["total"])
assert_eq("high mastered after reload", saved.level_stats(app.wordbook, "high"), (3, counts["high"]))

log("== 7. 错题本按级别筛选")
app.show_wrong_words()
root.update()
tops = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
assert_eq("wrong window opened", len(tops), 1)
win = tops[0]
radios = []


def walk(widget):
    for child in widget.winfo_children():
        if isinstance(child, tk.Radiobutton):
            radios.append(child)
        walk(child)


walk(win)
assert_eq("wrong level radios", [r.cget("text") for r in radios][:5], ["全部", "基础词", "高频词", "中频词", "低频词"])
win.destroy()
root.update()

log("== 8. 设置面板（默认级别）")
app.show_settings()
root.update()
fails = []
for w in root.winfo_children():
    if isinstance(w, tk.Toplevel):
        walk2 = []

        def walk3(widget):
            for child in widget.winfo_children():
                if isinstance(child, tk.Radiobutton):
                    walk2.append(child.cget("text"))
                walk3(child)

        walk3(w)
        fails.append(walk2)
        w.destroy()
root.update()
log("settings radios", fails)
assert_eq("settings has default level", any("高频词" in x for group in fails for x in group), True)

log("== 9. 快捷键")
app.set_level("all")
app.start_round()
root.update()
root.event_generate("<Key>", keysym="2")
root.update()
assert_eq("key 2 answered", app.quiz.answered, True)
root.event_generate("<Key>", keysym="space")
root.update()
assert_eq("space advanced", app.round_answered >= 1, True)

log("== 10. 背过 / 没背过 汇总")
app.progress.reset()
app.set_level("all")
app.start_round()
summ = app.progress.level_summary(app.wordbook, "all")
assert_eq("fresh: nothing studied", (summ["studied"], summ["unstudied"]), (0, sum(counts.values())))
app.refresh_stats()
assert_eq("sidebar studied=0", app.summary_labels["studied"].cget("text"), "0")
assert_eq("sidebar unstudied=total", app.summary_labels["unstudied"].cget("text"), str(sum(counts.values())))
app.choose(app.quiz.correct_index)
root.update()
summ = app.progress.level_summary(app.wordbook, "all")
assert_eq("one word studied", summ["studied"], 1)
assert_eq("unstudied decreases", summ["unstudied"], sum(counts.values()) - 1)
assert_eq("sidebar studied=1", app.summary_labels["studied"].cget("text"), "1")
app.next_question()
root.update()
app.choose((app.quiz.correct_index + 1) % 4)
root.update()
summ = app.progress.level_summary(app.wordbook, "all")
assert_eq("wrong word counts as studied", summ["studied"], 2)
app.show_summary()
root.update()
tops = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
assert_eq("summary window opened", len(tops), 1)
texts = []


def collect_text(widget):
    if isinstance(widget, tk.Text):
        texts.append(widget.get("1.0", "end"))
    for ch in widget.winfo_children():
        collect_text(ch)


collect_text(tops[0])
assert_eq("summary lists studied", "背过的词（2）" in texts[0], True)
assert_eq("summary lists wrong", "错词（待重考到答对）（1）" in texts[0], True)
tops[0].destroy()
root.update()

log("== 11. 答错 -> 本组内重考，直到答对为止")
app.progress.reset()
app.set_level("all")
app.per_round = 5
app.quiz.per_round = 5
app.start_round()
root.update()
first_word = app.quiz.current["word"]["word"]
# 先故意答错
app.choose((app.quiz.correct_index + 1) % 4)
root.update()
assert_eq("wrong recorded pending", app.progress.is_pending_wrong(app.quiz.current["word"]["_id"]), True)
assert_eq("wrong feedback mentions retest", "重新考" in app.feedback.cget("text"), True)
# 把剩下的题答对，错的词应在本组内再次出现
seen_again = False
for _ in range(40):
    if app.round_over:
        break
    app.next_question()
    root.update()
    w = app.quiz.current["word"]
    if w["word"] == first_word:
        seen_again = True
        app.choose(app.quiz.correct_index)
    else:
        app.choose(app.quiz.correct_index)
    root.update()
    if seen_again:
        break
assert_eq("wrong word reappeared in same round", seen_again, True)
app.choose(app.quiz.correct_index)
root.update()
assert_eq("retest correct -> no longer pending", app.progress.is_pending_wrong(w["_id"]), False)
assert_eq("still in wrong history", app.progress.word_stat(w["_id"])["wrong"], 1)

log("== 12. 错词重考模式（答错直到答对）")
app.progress.reset()
app.set_level("all")
app.start_round()
# 造 2 个错词
app.quiz.answered = False
w1 = app.quiz.current["word"]["_id"]
app.choose((app.quiz.correct_index + 1) % 4)
app.next_question(); root.update()
w2 = app.quiz.current["word"]["_id"]
app.choose((app.quiz.correct_index + 1) % 4)
app.next_question(); root.update()
assert_eq("two pending wrong", len(app.progress.wrong_words(app.wordbook)), 2)
app.start_review()
root.update()
assert_eq("review mode", app.quiz.mode, "review")
assert_eq("review pool size", app.quiz.progress_counts()[1], 2)
assert_eq("review pill", "错词重考" in app.level_pill.cget("text"), True)
# 第一题答错，应再次出现
rw = app.quiz.current["word"]["_id"]
app.choose((app.quiz.correct_index + 1) % 4)
root.update()
assert_eq("review wrong stays pending", app.progress.is_pending_wrong(rw), True)
rounds = 0
while not app.round_over and rounds < 20:
    app.next_question(); root.update()
    app.choose(app.quiz.correct_index)
    root.update()
    rounds += 1
assert_eq("review finished", app.round_over, True)
assert_eq("all wrongs passed after review", len(app.progress.wrong_words(app.wordbook)), 0)
assert_eq("review stats recorded", app.progress.data["review_passes"] >= 2, True)
app.start_round()
root.update()
assert_eq("restart returns to learn mode", app.quiz.mode, "learn")
assert_eq("pill restored", app.level_pill.cget("text").startswith("当前级别"), True)

app.refresh_level_bars()
root.destroy()
assert_eq("progress file written", PROGRESS.exists(), True)
log("ALL E2E CHECKS PASSED")
