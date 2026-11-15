"""確認稿回收合併（2026-11-14，依 11/13 作業指令第 5 節）。

用法：
  python tools/knowledge/merge_review.py [檔案或資料夾 ...] [--date YYYYMMDD] [--state 路徑] [--out 資料夾]
  不給檔案時讀 data/review_returned/ 下所有 .xlsx（部門回傳原始檔放這裡，data/ 已 gitignore）。

輸出：
  data/kb_review_state.json        回收狀態，kb_layer.py 讀取後疊加到知識層（每次執行由全部回傳檔重建，可重跑）
  out/待人工處理清單_{日期}.xlsx    修改、直接改格子、跨部門重複決定、備註等，留空欄讓 Evan 決定
  out/合併紀錄_{日期}.md            各部門回覆數與保留／修改／刪除／新增／空白筆數
之後執行 export_rules.py 重產 rules.json。

處理規則（確認結果）：
  保留 → 採用暫擬內容，寫入確認人        修改 → 不自動套用，列入待人工處理清單
  刪除 → 狀態改停用，資料保留            新增 → 依部門代碼續編（F-11 → F-12），來源標「部門新增（日期）」
  空白 → 維持暫擬，來源註記「未回覆」
重要假設（見合併紀錄）：
  - 每份回傳檔都含六個部門分頁；某分頁至少一列填了確認結果、修改內容或確認人，才算該部門有回覆。
  - 部門直接改了灰底或黃底格子，不自動套用，列入待人工處理（灰底為部門原文，一律不改）。
  - 兩份回傳檔對同一條目填法不同，該條不自動處理，列入待人工處理。
"""
import sys, re, json, datetime, argparse
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kb_layer  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("inputs", nargs="*")
ap.add_argument("--date", default=datetime.date.today().strftime("%Y%m%d"))
ap.add_argument("--state", default=str(kb_layer.STATE))
ap.add_argument("--out", default=str(kb_layer.ROOT / "out"))
args = ap.parse_args()
DAY = args.date; DAY_TXT = f"{DAY[:4]}-{DAY[4:6]}-{DAY[6:]}"
STATE, OUTDIR = Path(args.state), Path(args.out)

# ---------- 目前知識層（不含任何回收結果），作為比對基準 ----------
kb_layer.STATE = Path("__不存在__")  # 以未合併狀態為基準，避免舊回收結果影響比對
BASE_DEPTS = kb_layer.build()
kb_layer.STATE = STATE
BY_NAME = {d["name"]: d for d in BASE_DEPTS}
RULES = {r["id"]: (d, r) for d in BASE_DEPTS for r in d["rules"]}

# 確認稿欄位（以表頭名稱對應，部門排序或篩選過也不影響）
COLS = {"編號": "id", "原則": "principle", "要問的問題（原文）": "question", "適用情境": "situation", "來源": "src",
        "檢核時點": "step", "觸發標籤": "tags", "類別": "category", "用途": "use", "觸發條件": "trigger",
        "影響類型": "impact_type", "影響層級": "impact", "不處理的後果": "consequence", "做什麼": "what",
        "對誰": "to", "時點": "when", "進階窗口": "window",
        "確認結果": "result", "修改內容": "edit", "備註": "remark", "確認人": "person"}
GRAY = ["principle", "question", "situation", "src", "step", "tags"]
YELLOW = ["category", "use", "trigger", "impact_type", "impact", "consequence", "what", "to", "when", "window"]
LABEL = {v: k for k, v in COLS.items()}


def clean(v):
    if v is None: return ""
    s = str(v).strip()
    return "" if s == "—" else s


def expected(r):
    """與 build_review_xlsx.py 寫出的格子內容一致（用於找出部門直接改過的格子）。"""
    adv = r["category"] == "進一步建議"; act = r["action"] or {}
    e = {"principle": r["principle"], "question": r["question"], "situation": r["situation"], "src": r["src"],
         "step": r["step"], "tags": "、".join(r["tags"]), "category": r["category"], "use": r["use"],
         "window": r["window"] or ("（待填）" if adv else "")}
    for f in ("trigger", "impact_type", "impact", "consequence"):
        e[f] = r[f] if adv else ""
    for f in ("what", "to", "when"):
        e[f] = act.get(f) if adv else ""
    return {k: clean(v) for k, v in e.items()}


def read_book(path):
    """回傳 ({部門名: [列]}, [跨部門重複決定])。"""
    wb = openpyxl.load_workbook(path, data_only=True)
    sheets, dups = {}, []
    for ws in wb.worksheets:
        if ws.title in BY_NAME:
            hdr = {}
            for c in range(1, ws.max_column + 1):
                h = clean(ws.cell(4, c).value)
                if h in COLS: hdr[COLS[h]] = c
            if "id" not in hdr or "result" not in hdr:
                print(f"  略過 {path.name}／{ws.title}：找不到表頭"); continue
            rows = []
            for r in range(5, ws.max_row + 1):
                row = {k: clean(ws.cell(r, c).value) for k, c in hdr.items()}
                row["_row"] = r
                if any(row[k] for k in hdr): rows.append(row)
            sheets[ws.title] = rows
        elif ws.title == "跨部門重複":
            for r in range(4, ws.max_row + 1):
                a, b, topic, decision = (clean(ws.cell(r, c).value) for c in (1, 2, 3, 5))
                if a and decision: dups.append((a, b, topic, decision))
    return sheets, dups


def replied(rows):
    return any(r.get("result") or r.get("edit") or r.get("person") for r in rows)


def guess_field(text):
    """修改內容提到的欄位（程式推測，僅供 Evan 參考）。"""
    hits = [lab for lab in ("觸發條件", "影響類型", "影響層級", "後果", "做什麼", "對誰", "時點", "類別", "用途",
                            "觸發標籤", "標籤", "進階窗口", "窗口", "適用情境", "問題", "原則") if lab in text]
    return "、".join(dict.fromkeys(hits))


def next_id(last, used):
    m = re.match(r"^(.*?)(\d+)$", last)
    pre, num = m.group(1), m.group(2)
    n = int(num)
    while True:
        n += 1; cand = f"{pre}{n:0{len(num)}d}"
        if cand not in used: return cand


# ---------- 讀取回傳檔 ----------
src_paths = [Path(p) for p in args.inputs] or [kb_layer.DATA / "review_returned"]
files = []
for p in src_paths:
    files += sorted(x for x in p.glob("*.xlsx") if not x.name.startswith("~$")) if p.is_dir() else [p]
if not files:
    sys.exit(f"沒有找到回傳檔：{[str(p) for p in src_paths]}")

by_dept = {}   # 部門名 → [(檔名, 列們)]
dup_decisions = []
for f in files:
    sheets, dups = read_book(f)
    for name, rows in sheets.items():
        if replied(rows):
            by_dept.setdefault(name, []).append((f.name, rows))
    for d in dups:
        if d not in [x[:4] for x in dup_decisions]:
            dup_decisions.append((*d, f.name))

state_rules, added, pending = {}, [], []
stats = {}
used_ids = set(RULES)


def add_pending(rid, dept, kind, edit="", now="", got="", person="", remark="", src=""):
    pending.append({"編號": rid, "部門": dept, "類型": kind, "修改內容": edit, "目前知識層": now, "回傳內容": got,
                    "確認人": person, "備註": remark, "來源檔": src, "建議寫入欄位（程式推測）": guess_field(edit) if edit else ""})


for d in BASE_DEPTS:
    name = d["name"]
    st = stats.setdefault(name, {"回傳檔": [], "保留": 0, "修改": 0, "刪除": 0, "新增": 0, "空白": 0, "待人工": 0})
    entries = by_dept.get(name, [])
    if not entries:
        continue
    st["回傳檔"] = [fn for fn, _ in entries]
    n_pend0 = len(pending)
    # 同一條目在多份回傳檔：內容相同取一份，不同就列待人工
    per_id, new_rows = {}, []
    for fn, rows in entries:
        for row in rows:
            rid = row.get("id", "")
            if rid in RULES and RULES[rid][0]["name"] == name:
                per_id.setdefault(rid, []).append((fn, row))
            else:
                new_rows.append((fn, row))
    for r in d["rules"]:
        rid = r["id"]; cands = per_id.get(rid, [])
        sig = {tuple((k, v) for k, v in row.items() if k != "_row") for _, row in cands}
        if len(sig) > 1:
            add_pending(rid, name, "多份回傳檔填法不同，未自動處理",
                        got="\n".join(f"{fn}：{row.get('result') or '（空白）'} {row.get('edit')}" for fn, row in cands))
            continue
        fn, row = cands[0] if cands else ("", {})
        res, person = row.get("result", ""), row.get("person", "")
        exp = expected(r)
        for f in GRAY + YELLOW:
            if f in row and row[f] != exp[f]:
                kind = "直接改了灰底原文欄（原文不改，僅供參考）" if f in GRAY else "直接改了黃底欄位，未自動套用"
                add_pending(rid, name, f"{kind}：{LABEL[f]}", now=exp[f], got=row[f], person=person, src=fn)
        if row.get("remark"):
            add_pending(rid, name, "備註（供參考）", remark=row["remark"], person=person, src=fn)
        note0 = r["version_note"] or ""
        who = person or f"{name}（未填姓名）"
        if res == "保留":
            st["保留"] += 1
            state_rules[rid] = {"confirmed_by": who,
                                "version_note": "；".join(x for x in (note0.replace("待部門確認", "已確認"), f"{name}確認保留（{DAY_TXT}）") if x)}
        elif res == "修改":
            st["修改"] += 1
            add_pending(rid, name, "修改", edit=row.get("edit") or "（選了修改但未填內容）", person=person, src=fn)
            state_rules[rid] = {"version_note": "；".join(x for x in (note0, f"{name}要求修改，待人工處理（{DAY_TXT}）") if x)}
        elif res == "刪除":
            st["刪除"] += 1
            state_rules[rid] = {"status": "停用", "confirmed_by": who,
                                "version_note": "；".join(x for x in (note0, f"{name}選擇刪除，改為停用、資料保留（{DAY_TXT}）") if x)}
        elif res == "":
            st["空白"] += 1
            # 完全沒填才註記未回覆；有寫修改內容、備註或直接改格子的，已列待人工，不加註記
            touched = row.get("edit") or row.get("remark") or any(f in row and row[f] != exp[f] for f in GRAY + YELLOW)
            if not touched:
                state_rules[rid] = {"src": f"{r['src']}（未回覆）"}
            if row.get("edit"):
                add_pending(rid, name, "修改內容有填但確認結果空白", edit=row["edit"], person=person, src=fn)
        else:
            add_pending(rid, name, f"確認結果無法辨識：{res}", edit=row.get("edit", ""), person=person, src=fn)
    # 新增列
    seen = set()
    for fn, row in new_rows:
        res = row.get("result", "")
        if not row.get("question") and not row.get("principle"):
            if res or row.get("edit") or row.get("remark"):
                add_pending(row.get("id", ""), name, "新增列缺少原則與問題，未新增", edit=row.get("edit", ""),
                            remark=row.get("remark", ""), src=fn)
            continue
        key = (row.get("principle"), row.get("question"))
        if key in seen: continue  # 多份回傳檔填了同一條新增，只收一次
        seen.add(key)
        if res not in ("新增", ""):
            add_pending(row.get("id", ""), name, f"新增列的確認結果為「{res}」，未新增", got=row.get("question", ""), src=fn)
            continue
        last = d["rules"][-1]["id"] if not [a for a in added if a["dept"] == d["key"]] else [a for a in added if a["dept"] == d["key"]][-1]["id"]
        nid = next_id(last, used_ids); used_ids.add(nid)
        act = {k: row.get(k) or None for k in ("what", "to", "when")}
        cat = row.get("category") or None
        added.append({"dept": d["key"], "id": nid, "principle": row.get("principle") or None, "question": row.get("question") or None,
                      "situation": row.get("situation") or "", "level": "進階" if cat == "進一步建議" else "一般",
                      "window": row.get("window") or "", "step": row.get("step") or None, "tags": row.get("tags") or "",
                      "src": f"部門新增（{DAY_TXT}）", "category": cat, "use": row.get("use") or None,
                      "trigger": row.get("trigger") or None, "impact_type": row.get("impact_type") or None,
                      "impact": row.get("impact") or None, "consequence": row.get("consequence") or None,
                      "action": act if any(act.values()) else None, "status": "有效",
                      "confirmed_by": row.get("person") or f"{name}（未填姓名）",
                      "version_note": f"{name}新增（{DAY_TXT}），原列 {row.get('id') or '空白'}，待採購處整理"})
        st["新增"] += 1
        if not row.get("step") or not row.get("tags"):
            add_pending(nid, name, "新增條目缺檢核時點或觸發標籤，請補", got=row.get("question", ""), src=fn)
        if row.get("edit") or row.get("remark"):
            add_pending(nid, name, "新增條目附帶說明", edit=row.get("edit", ""), remark=row.get("remark", ""), src=fn)
    st["待人工"] = len(pending) - n_pend0

for a, b, topic, decision, fn in dup_decisions:
    add_pending(f"{a}／{b}", "跨部門重複", "重複條目的決定", edit=decision, now=topic, src=fn)

# ---------- 寫出狀態檔（保留其他頂層欄位，rules／added 每次重建） ----------
old = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
old.update({"rules": state_rules, "added": added, "merged": {"date": DAY_TXT, "files": [f.name for f in files]}})
STATE.parent.mkdir(parents=True, exist_ok=True)
STATE.write_text(json.dumps(old, ensure_ascii=False, indent=1), encoding="utf-8")

# ---------- 待人工處理清單 ----------
OUTDIR.mkdir(parents=True, exist_ok=True)
wb = openpyxl.Workbook(); ws = wb.active; ws.title = "待人工處理"
head = ["編號", "部門", "類型", "修改內容", "目前知識層", "回傳內容", "確認人", "備註", "來源檔",
        "建議寫入欄位（程式推測）", "決定寫入欄位（Evan 填）", "決定內容（Evan 填）"]
thin = Side(style="thin", color="BFBFBF"); BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
ws["A1"] = f"確認稿回收｜待人工處理清單（{DAY_TXT}）｜共 {len(pending)} 項；藍底兩欄留給 Evan 決定"
ws["A1"].font = Font(name="Microsoft JhengHei", size=12, bold=True, color="1F3864")
for j, h in enumerate(head, 1):
    c = ws.cell(3, j, h); c.font = Font(name="Microsoft JhengHei", bold=True, color="FFFFFF")
    c.fill = PatternFill("solid", fgColor="1F3864"); c.border = BOX; c.alignment = Alignment(wrap_text=True)
for i, p in enumerate(pending, 4):
    for j, h in enumerate(head, 1):
        c = ws.cell(i, j, p.get(h, "")); c.border = BOX
        c.font = Font(name="Microsoft JhengHei", size=10); c.alignment = Alignment(wrap_text=True, vertical="top")
        if j >= 11: c.fill = PatternFill("solid", fgColor="DDEBF7")
for j, w in enumerate([10, 10, 24, 36, 30, 30, 10, 20, 22, 16, 16, 30], 1):
    ws.column_dimensions[openpyxl.utils.get_column_letter(j)].width = w
ws.freeze_panes = "A4"; ws.auto_filter.ref = f"A3:L{max(3, 3 + len(pending))}"
pend_path = OUTDIR / f"待人工處理清單_{DAY}.xlsx"
wb.save(pend_path)

# ---------- 合併紀錄 ----------
lines = [f"# 確認稿回收合併紀錄（{DAY_TXT}）", "",
         f"讀取 {len(files)} 份回傳檔：" + "、".join(f.name for f in files), "",
         "| 部門 | 有回覆 | 回傳檔 | 保留 | 修改 | 刪除 | 新增 | 空白（未回覆） | 待人工 |", "|---|---|---|---|---|---|---|---|---|"]
for name, st in stats.items():
    lines.append(f"| {name} | {'是' if st['回傳檔'] else '否'} | {'、'.join(st['回傳檔']) or '—'} | {st['保留']} | {st['修改']} | "
                 f"{st['刪除']} | {st['新增']} | {st['空白']} | {st['待人工']} |")
tot = {k: sum(s[k] for s in stats.values()) for k in ("保留", "修改", "刪除", "新增", "空白")}
lines += ["", f"合計：保留 {tot['保留']}、修改 {tot['修改']}、刪除 {tot['刪除']}、新增 {tot['新增']}、空白 {tot['空白']}；"
          f"跨部門重複有填決定 {len(dup_decisions)} 組；待人工處理共 {len(pending)} 項（{pend_path.name}）。",
          "", "新增條目編號：" + ("、".join(f"{a['id']}（{a['question'] or a['principle']}）" for a in added) or "無"),
          "", "說明：沒有回覆的部門，條目維持暫擬，不加註記；有回覆的部門中留空的條目，來源欄加註「（未回覆）」。",
          "修改內容一律不自動套用；人工處理後，再執行 `python tools/knowledge/export_rules.py` 重產 rules.json。"]
log_path = OUTDIR / f"合併紀錄_{DAY}.md"
log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("狀態檔", STATE); print("待人工", pend_path, len(pending), "項"); print("紀錄", log_path)
print("統計", tot)
