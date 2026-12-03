"""把 tools/explanations/*.json 的自撰解析合併進題庫 questions.json。

gh-pages 分支同時放原始碼與 build 產物，題庫有兩份內容相同的檔案：
assets/json/questions.json（原始碼）與 assets/assets/json/questions.json（網站實際讀取），
本腳本兩份一起更新，並確認兩份更新後完全一致。

為什麼另外放：build_questions_json.py 會從原始 xlsx 重建 questions.json，
解析如果直接寫在 questions.json 裡，重建時就會被清空。
解析檔每筆含 answer，合併前比對題庫正解，對不上就停止（避免 id 錯位）。

另外套用 scripts/option_fixes.json：Excel 匯入時被存成浮點數的選項
（例如 3.6700000000000003E-2）改成百分比。每筆附原文 from，題庫內容不是 from
也不是 to 就停止，可以重複執行。

同一題若在其他章節／模考重複出現（題幹與正解選項文字都相同），且那題還沒有
解析，也一起帶入，讓第二科模考的重複題同步有解析。

用法：python3 scripts/apply_explanations.py
"""
import glob
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS_PATHS = [ROOT / "assets" / "json" / "questions.json",
                   ROOT / "assets" / "assets" / "json" / "questions.json"]
EXPL_DIR = Path(__file__).resolve().parent / "explanations"
OPTION_FIXES_PATH = Path(__file__).resolve().parent / "option_fixes.json"  # 可不存在

_PUNCT = re.compile(r"[\s,，。.?？、:：;；()（）「」\"'！!]")


def norm(text):
    return _PUNCT.sub("", text or "")


def load_explanations(expl_dir):
    entries = []
    for path in sorted(glob.glob(os.path.join(str(expl_dir), "*.json"))):
        with open(path, encoding="utf-8") as f:
            entries.extend(json.load(f))
    return entries


def apply_option_fixes(questions, fixes):
    """回傳實際改動的題數。"""
    by_id = {q["id"]: q for q in questions}
    changed = 0
    for fx in fixes:
        q = by_id.get(fx["id"])
        if q is None:
            raise ValueError(f"選項修正：題庫沒有 id {fx['id']}")
        if q["options"] == fx["to"]:
            continue
        if q["options"] != fx["from"]:
            raise ValueError(f"選項修正：id {fx['id']} 的選項和預期的原文不同，請人工確認")
        q["options"] = list(fx["to"])
        changed += 1
    return changed


def apply(questions, entries):
    """回傳 (直接寫入數, 重複題帶入數)。有問題就 raise ValueError。"""
    by_id = {q["id"]: q for q in questions}
    seen = set()
    for e in entries:
        qid = e["id"]
        if qid in seen:
            raise ValueError(f"解析檔中 id {qid} 重複")
        seen.add(qid)
        if qid not in by_id:
            raise ValueError(f"題庫沒有 id {qid}")
        q = by_id[qid]
        if q["answer"] != e["answer"]:
            raise ValueError(f"id {qid} 正解不符：題庫 {q['answer']}，解析檔 {e['answer']}")
        if not e["text"].strip():
            raise ValueError(f"id {qid} 解析是空的")

    def key(q):
        return (norm(q["question"]), norm(q["options"][q["answer"] - 1]))

    direct = 0
    for e in entries:
        by_id[e["id"]]["explanation"] = e["text"].strip()
        direct += 1

    source_by_key = {}
    for e in entries:
        source_by_key.setdefault(key(by_id[e["id"]]), e["text"].strip())
    propagated = 0
    for q in questions:
        if q["id"] in seen or (q.get("explanation") or "").strip():
            continue
        text = source_by_key.get(key(q))
        if text:
            q["explanation"] = text
            propagated += 1
    return direct, propagated


def main():
    texts = [p.read_text(encoding="utf-8") for p in QUESTIONS_PATHS if p.exists()]
    if len(set(texts)) != 1:
        print("停止：兩份 questions.json 內容不一致，請先人工確認")
        sys.exit(1)
    questions = json.loads(texts[0])
    entries = load_explanations(EXPL_DIR)
    fixes = json.loads(OPTION_FIXES_PATH.read_text(encoding="utf-8")) if OPTION_FIXES_PATH.exists() else []
    try:
        fixed = apply_option_fixes(questions, fixes)
        direct, propagated = apply(questions, entries)
    except ValueError as err:
        print("停止：", err)
        sys.exit(1)
    out = json.dumps(questions, ensure_ascii=False, indent=2) + "\n"
    for p in QUESTIONS_PATHS:
        if p.exists():
            p.write_text(out, encoding="utf-8")
    total = sum(1 for q in questions if (q.get("explanation") or "").strip())
    print(f"選項格式修正 {fixed} 題")
    print(f"寫入 {direct} 題，重複題帶入 {propagated} 題；題庫有解析共 {total}/{len(questions)} 題")


if __name__ == "__main__":
    main()
