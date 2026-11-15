"""產生部門確認稿（一般檢查／進一步建議寫法）：填寫說明、總覽、六部門分頁、跨部門重複。

用法：python tools/knowledge/build_review_xlsx.py [版本，預設 0.4] [日期 YYYYMMDD，預設今天]
輸出：out/經緯島知識庫_部門確認稿_v{版本}_{日期}.xlsx（out/ 已 gitignore，含部門原文）
資料：部門原文來自 kys_content3.DEPTS；類別、觸發條件等欄位來自知識層（kb_layer.py、review_drafts.py）。
2026-11-13 由 Chat 端 build_kb_review.py 搬入；取代 v0.3 的 build_xlsx.py（舊檔保留）。"""
import sys, datetime
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import FormulaRule
from openpyxl.utils import get_column_letter as L
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kb_layer  # noqa: E402
from review_drafts import UPGRADE, DUP, EXTRA  # noqa: E402

VER = sys.argv[1] if len(sys.argv) > 1 else "0.4"
DAY = sys.argv[2] if len(sys.argv) > 2 else datetime.date.today().strftime("%Y%m%d")
DAY_TXT = f"{DAY[:4]}-{DAY[4:6]}-{DAY[6:]}"
OUT = kb_layer.ROOT / "out" / f"經緯島知識庫_部門確認稿_v{VER}_{DAY}.xlsx"
kb = {"depts": [{**d, "rules": [r for r in d["rules"] if r["status"] != "停用"]} for d in kb_layer.build()]}
FONT = "Microsoft JhengHei"
F = lambda **k: Font(name=FONT, size=k.pop("size", 10), **k)
fill = lambda c: PatternFill("solid", fgColor=c)
NAVY, GRAY, YEL, BLUE, LGRAY, WHITE = "1F3864", "E7E6E6", "FFF2CC", "DDEBF7", "F2F2F2", "FFFFFF"
thin = Side(style="thin", color="BFBFBF"); BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
WRAP = Alignment(wrap_text=True, vertical="top")

# ---------- 暫擬內容、跨部門重複、寫法提醒：見 review_drafts.py ----------
dupnote = {}
for a, b, topic, how in DUP:
    dupnote.setdefault(a, []).append(f"與 {b} 重複（{topic}）")
    dupnote.setdefault(b, []).append(f"與 {a} 重複（{topic}）")

def notes(r):
    n = []
    q = r["question"]
    k = q.count("？") + q.count("?")
    if k >= 3: n.append(f"一條含 {k} 個問題，建議拆開或只留最關鍵的一個")
    if "示範值" in q: n.append("門檻為示範值，請填入貴部門實際標準")
    if r["level"] == "進階" and ("待填" in (r["window"] or "") or "請填" in (r["window"] or "")): n.append("請填進階窗口（姓名／分機）")
    if r["step"] == "下單後": n.append("屬履約後查核，不在事前會診時點內；保留在知識庫供日後審查")
    if any(t.startswith("（") for t in r["tags"]): n.append("觸發標籤為「所有案件」，每件都會列入一般檢查；若只適用部分案件，請改填具體標籤")
    n += dupnote.get(r["id"], [])
    if r["id"] in EXTRA: n.append(EXTRA[r["id"]])
    if r["id"] in UPGRADE: n.append(UPGRADE[r["id"]])
    return "；\n".join(n)

# ---------- 活頁簿 ----------
wb = Workbook()
ws0 = wb.active; ws0.title = "填寫說明"

def write_block(ws, r, rows, widths=None, head=False):
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = ws.cell(r + i, 1 + j, v); c.font = F(bold=head and i == 0, color=WHITE if head and i == 0 else "000000")
            c.alignment = WRAP; c.border = BOX
            if head and i == 0: c.fill = fill(NAVY)
    return r + len(rows)

ws0.column_dimensions["A"].width = 20; ws0.column_dimensions["B"].width = 62; ws0.column_dimensions["C"].width = 62
ws0["A1"] = f"遠東經緯島｜知識庫部門確認稿 v{VER}（{DAY_TXT}）"; ws0["A1"].font = F(size=14, bold=True, color=NAVY)
ws0["A2"] = "高潛人才班第五組 KYS 專案｜本稿為小組討論用草稿，內容皆可修改；所有門檻數字為示範值。"; ws0["A2"].font = F(color="595959")
r = 4
ws0.cell(r, 1, "一、這份檔案要做什麼").font = F(size=12, bold=True, color=NAVY); r += 1
for t in [
 "目的：建立各部門的 KYS 知識庫，作為日後事前會診與審查的依據。",
 "請各部門只看自己的分頁（採購處、財務處、會計處、國際事務處、稽核處、聯稽），在藍色欄位填寫確認結果。",
 "多數條目是採購處代擬，請以貴部門的專業判斷修改；部門提供的原文未更動。",
 "改完請回傳給採購處 Evan，彙整後產出 v1.0 總表，再轉成網頁資料。",
]:
    ws0.cell(r, 1, "・"); ws0.cell(r, 2, t).alignment = WRAP; ws0.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3); r += 1
r += 1
ws0.cell(r, 1, "二、兩類寫法").font = F(size=12, bold=True, color=NAVY); r += 1
r = write_block(ws0, r, [
 ["", "一般檢查", "進一步建議"],
 ["是什麼", "依程序本來就該做的例行查核，答案只有「已符合／待確認／不適用」", "需要貴部門專業判斷、針對特定情況、不處理會有明確後果的意見"],
 ["會診時怎麼呈現", "直接用規則原文列成勾選清單，不經 AI 改寫，不計入燈號", "由 AI 套入本案事實，計入燈號，排進採購首屏「需你處理」"],
 ["要寫的欄位", "原則、要問的問題、適用情境、檢核時點、觸發標籤（其餘欄位免填）", "另外要寫：觸發條件、影響類型、影響層級、不處理的後果、標準建議動作（做什麼／對誰／時點）"],
 ["寫法重點", "一條只問一件事；用「是否…」問句；看文件就能回答", "觸發條件要能從送件資料看出來，有門檻就寫數字；後果要具體；動作要能直接照做"],
], head=True)
r += 1
ws0.cell(r, 1, "三、進一步建議的五項門檻").font = F(size=12, bold=True, color=NAVY); r += 1
ws0.cell(r, 2, "一條規則要列為「進一步建議」，會診時產生的意見必須能通過以下五項；寫不出來的，請改列一般檢查。").alignment = WRAP
ws0.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3); r += 1
r = write_block(ws0, r, [
 ["門檻", "說明", "對應欄位"],
 ["1 有證據", "觸發條件能從報價單、請購單等送件資料直接看出來", "觸發條件"],
 ["2 不是例行查核", "不是一般檢查換句話說", "類別"],
 ["3 有明確後果", "屬於影響類型 A～E 之一，且寫得出不處理會怎樣", "影響類型、不處理的後果"],
 ["4 本階段可行動", "會診時點（詢價前到報價分析）就能處理", "時點"],
 ["5 動作具體", "寫得出做什麼、對誰、什麼時點", "標準建議動作"],
], head=True)
ws0.cell(r, 2, "自問一句：「把這條刪掉，採購處會不會因此做錯決定或漏掉一個動作？」不會，就列一般檢查或刪除。").font = F(bold=True)
ws0.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3); r += 2
ws0.cell(r, 1, "四、影響類型與層級").font = F(size=12, bold=True, color=NAVY); r += 1
r = write_block(ws0, r, [
 ["代碼", "影響類型", "預設層級"],
 ["A", "影響決標、評選或採購決策", "L1"],
 ["B", "金額影響達門檻（示範值：報價 1% 或 NT$50 萬，取低者）", "L2；足以改變排名時 L1"],
 ["C", "資金或付款安全（預付、帳戶、保證）", "L1"],
 ["D", "法規、稅務、關務或公司規章遵循", "L2；可能違法時 L1"],
 ["E", "合約責任或履約能力", "L2"],
 ["L1／L2", "L1＝影響決標或評選（會診時為紅燈）；L2＝議價或條件可處理（黃燈）。程序備忘（L3）請列一般檢查。", ""],
], head=True)
r += 1
ws0.cell(r, 1, "五、填寫範例（虛構）").font = F(size=12, bold=True, color=NAVY); r += 1
r = write_block(ws0, r, [
 ["", "不好的寫法", "好的寫法"],
 ["觸發條件", "外幣交易時注意匯率", "外幣金額達等值 NT$1,000 萬，或簽約到付款超過 6 個月"],
 ["不處理的後果", "可能有風險", "日圓升值 5%，NT$2,000 萬的合約約多付 NT$100 萬"],
 ["做什麼", "建議評估避險", "將幣別、各期付款金額與日期提供財務處，由財務處決定是否預購遠期外匯"],
 ["對誰／時點", "相關單位／適時", "財務處／決標前"],
 ["一般檢查", "請加強廠商資料控管", "首次交易廠商是否已查核登記資料（統一編號、負責人、地址、設立日期）？"],
], head=True)
r += 1
ws0.cell(r, 1, "六、欄位顏色").font = F(size=12, bold=True, color=NAVY); r += 1
for col, t in [(GRAY, "灰底：原文或既有資料，請勿直接改；要改請寫在「修改內容」"),
               (YEL, "黃底：採購處依寫法標準暫擬，請確認或修改"),
               (BLUE, "藍底：請貴部門填寫（確認結果、修改內容、備註、確認人）")]:
    ws0.cell(r, 1).fill = fill(col); ws0.cell(r, 1).border = BOX
    ws0.cell(r, 2, t).alignment = WRAP; ws0.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3); r += 1
r += 1
ws0.cell(r, 1, "七、確認結果怎麼選").font = F(size=12, bold=True, color=NAVY); r += 1
for t in ["保留：內容正確，照黃底暫擬採用", "修改：在「修改內容」寫出要改的欄位與新內容（例：「觸發條件改為…」「類別改為一般檢查」）",
          "刪除：本部門不需要這條，或與其他部門重複且由對方主責", "新增：各分頁下方留有空白列，請照同樣欄位填寫"]:
    ws0.cell(r, 1, "・"); ws0.cell(r, 2, t).alignment = WRAP; ws0.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3); r += 1
for row in ws0.iter_rows():
    for c in row:
        if c.font.name != FONT: c.font = F()

# ---------- 部門分頁 ----------
HEAD = [("編號", 8, GRAY), ("原則", 14, GRAY), ("要問的問題（原文）", 40, GRAY), ("適用情境", 18, GRAY), ("來源", 12, GRAY),
        ("檢核時點", 10, GRAY), ("觸發標籤", 16, GRAY),
        ("類別", 11, YEL), ("用途", 11, YEL), ("觸發條件", 30, YEL), ("影響類型", 8, YEL), ("影響層級", 8, YEL),
        ("不處理的後果", 30, YEL), ("做什麼", 32, YEL), ("對誰", 14, YEL), ("時點", 9, YEL), ("進階窗口", 14, YEL),
        ("寫法提醒（採購處暫判）", 38, YEL),
        ("確認結果", 10, BLUE), ("修改內容", 30, BLUE), ("備註", 20, BLUE), ("確認人", 10, BLUE)]
NCOL = len(HEAD); BLANK = 5
SHEETS = []
for d in kb["depts"]:
    name = d["name"]; ws = wb.create_sheet(name); SHEETS.append((name, d["code"], len(d["rules"])))
    ws["A1"] = f"{name}（代碼 {d['code']}）｜{len(d['rules'])} 條｜請在藍色欄位填寫"; ws["A1"].font = F(size=12, bold=True, color=NAVY)
    ws["A2"] = "黃底為採購處依寫法標準暫擬；類別為「一般檢查」者，觸發條件到時點免填。所有門檻為示範值。"; ws["A2"].font = F(color="595959")
    groups = [(1, 7, "部門原文與既有資料", GRAY), (8, 18, "依寫法標準暫擬（請確認）", YEL), (19, 22, "部門填寫", BLUE)]
    for a, b, t, col in groups:
        ws.merge_cells(start_row=3, start_column=a, end_row=3, end_column=b)
        c = ws.cell(3, a, t); c.font = F(bold=True); c.fill = fill(col); c.alignment = Alignment(horizontal="center")
    for j, (h, w, col) in enumerate(HEAD, 1):
        c = ws.cell(4, j, h); c.font = F(bold=True, color=WHITE); c.fill = fill(NAVY); c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center"); c.border = BOX
        ws.column_dimensions[L(j)].width = w
    for i, rr in enumerate(d["rules"]):
        row = 5 + i
        cat, use = rr["category"], rr["use"]
        adv = cat == "進一步建議"
        act = rr["action"] or {}
        a = (rr["trigger"], rr["impact_type"], rr["impact"], rr["consequence"], act.get("what"), act.get("to"), act.get("when")) if adv else None
        vals = [rr["id"], rr["principle"], rr["question"], rr["situation"], rr["src"], rr["step"], "、".join(rr["tags"]),
                cat, use] + (list(a) if a else ["—"] * 7) + [rr["window"] or ("（待填）" if adv else "—"), notes(rr), None, None, None, None]
        for j, v in enumerate(vals, 1):
            c = ws.cell(row, j, v); c.font = F(); c.alignment = WRAP; c.border = BOX
            c.fill = fill(HEAD[j - 1][2])
            if not adv and 10 <= j <= 17: c.fill = fill(LGRAY); c.font = F(color="A6A6A6")
        if rr["id"] in UPGRADE: ws.cell(row, 8).font = F(bold=True, color="C00000")
    last = 5 + len(d["rules"]) + BLANK - 1
    for row in range(5 + len(d["rules"]), last + 1):
        for j in range(1, NCOL + 1):
            c = ws.cell(row, j); c.border = BOX; c.fill = fill(WHITE); c.font = F(); c.alignment = WRAP
        ws.cell(row, 1, f"{d['code']}-新{row - 4 - len(d['rules'])}").font = F(color="7F7F7F")
    # 下拉選單
    for col, opts in [(8, "一般檢查,進一步建議"), (9, "事前會診,履約後查核,事前會診＋履約後"), (11, "A,B,C,D,E,—"),
                      (12, "L1,L2,—"), (16, "詢價前,議價中,決標前,送簽前,付款前,—"), (19, "保留,修改,刪除,新增")]:
        dv = DataValidation(type="list", formula1=f'"{opts}"', allow_blank=True); ws.add_data_validation(dv)
        dv.add(f"{L(col)}5:{L(col)}{last}")
    # 修改未填內容時提醒
    ws.conditional_formatting.add(f"T5:T{last}", FormulaRule(formula=[f'AND($S5="修改",LEN($T5)=0)'], fill=fill("F8CBAD")))
    ws.freeze_panes = "D5"; ws.auto_filter.ref = f"A4:{L(NCOL)}{last}"
    ws.row_dimensions[4].height = 32
    ws.sheet_view.zoomScale = 90

# ---------- 跨部門重複 ----------
wd = wb.create_sheet("跨部門重複")
wd["A1"] = "跨部門重複條目｜建議做法供各部門討論，由兩邊部門共同決定"; wd["A1"].font = F(size=12, bold=True, color=NAVY)
hd = ["條目甲", "條目乙", "重複內容", "建議做法（供討論）", "決定（兩部門填）"]
for j, h in enumerate(hd, 1):
    c = wd.cell(3, j, h); c.font = F(bold=True, color=WHITE); c.fill = fill(NAVY); c.border = BOX
for i, (a, b, t, how) in enumerate(DUP):
    for j, v in enumerate([a, b, t, how, None], 1):
        c = wd.cell(4 + i, j, v); c.font = F(); c.alignment = WRAP; c.border = BOX
        c.fill = fill(BLUE if j == 5 else YEL if j == 4 else GRAY)
for j, w in enumerate([10, 10, 28, 56, 28], 1): wd.column_dimensions[L(j)].width = w
wd.freeze_panes = "A4"

# ---------- 總覽（公式） ----------
wo = wb.create_sheet("總覽", 1)
wo["A1"] = "總覽｜各部門條目數與確認進度（自動計算）"; wo["A1"].font = F(size=12, bold=True, color=NAVY)
oh = ["部門", "代碼", "條目數", "一般檢查", "進一步建議", "事前會診", "履約後查核", "已確認", "保留", "修改", "刪除", "新增", "確認進度"]
for j, h in enumerate(oh, 1):
    c = wo.cell(3, j, h); c.font = F(bold=True, color=WHITE); c.fill = fill(NAVY); c.border = BOX; c.alignment = Alignment(horizontal="center", wrap_text=True)
for i, (name, code, n) in enumerate(SHEETS):
    row = 4 + i; s = f"'{name}'!"; last = 4 + n + BLANK
    rng = lambda col: f"{s}${col}$5:${col}${last}"
    f = [name, code, f"=COUNTA({s}$A$5:$A${4 + n})",
         f'=COUNTIF({rng("H")},"一般檢查")', f'=COUNTIF({rng("H")},"進一步建議")',
         f'=COUNTIF({rng("I")},"事前會診*")', f'=COUNTIF({rng("I")},"履約後查核")',
         f'=COUNTA({rng("S")})-L{row}', f'=COUNTIF({rng("S")},"保留")', f'=COUNTIF({rng("S")},"修改")',
         f'=COUNTIF({rng("S")},"刪除")', f'=COUNTIF({rng("S")},"新增")', f"=IF(C{row}=0,0,H{row}/C{row})"]
    for j, v in enumerate(f, 1):
        c = wo.cell(row, j, v); c.font = F(); c.border = BOX; c.alignment = Alignment(horizontal="center")
    wo.cell(row, 13).number_format = "0%"
tr = 4 + len(SHEETS)
wo.cell(tr, 1, "合計").font = F(bold=True)
for j in range(3, 13):
    c = wo.cell(tr, j, f"=SUM({L(j)}4:{L(j)}{tr - 1})"); c.font = F(bold=True); c.border = BOX; c.alignment = Alignment(horizontal="center")
c = wo.cell(tr, 13, f"=IF(C{tr}=0,0,H{tr}/C{tr})"); c.number_format = "0%"; c.font = F(bold=True); c.border = BOX
wo.cell(tr, 1).border = BOX; wo.cell(tr, 2).border = BOX
wo.cell(tr + 2, 1, "說明：「已確認」不含新增列；「事前會診」含事前會診＋履約後。進一步建議含 2 條建議改列（T-05、A-03，紅字標示）。").font = F(color="595959")
for j, w in enumerate([12, 6, 8, 9, 10, 9, 10, 8, 7, 7, 7, 7, 9], 1): wo.column_dimensions[L(j)].width = w

for w in wb.worksheets:
    w.page_setup.orientation = "landscape"; w.page_setup.paperSize = w.PAPERSIZE_A3
    w.page_setup.fitToWidth = 1; w.page_setup.fitToHeight = 0; w.sheet_properties.pageSetUpPr.fitToPage = True
for mr in ws0.merged_cells.ranges:
    ln = len(str(ws0.cell(mr.min_row, mr.min_col).value or ""))
    ws0.row_dimensions[mr.min_row].height = 16 * max(1, -(-ln // 60))
for w in [ws for ws in wb.worksheets if ws.title not in ("填寫說明", "總覽", "跨部門重複")]:
    w.print_title_rows = "4:4"
OUT.parent.mkdir(exist_ok=True)
wb.save(OUT)
print("saved", OUT, kb_layer.counts(kb["depts"]))
