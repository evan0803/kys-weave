"""把知識層六部門規則匯出成 out/rules.json，供實測版網頁使用。
out/ 已 gitignore：規則含部門原文，只在本機與私人成品中使用。
欄位與疊加邏輯在 kb_layer.py（2026-11-13 新增類別、用途、觸發條件、影響類型等欄位）。"""
import sys, json
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kb_layer  # noqa: E402
import dept_flows  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "out"; OUT.mkdir(exist_ok=True)
# 知識層欄位 id … src ＋ category … version_note, stages；匯出時拿掉空的 stages、改放 points（決定點陣列，2026-11-15）
FIELDS = [f for f in kb_layer.FIELDS if f != "stages"] + ["points"]

# 觸發標籤分類（2026-11-12 實測版調整，待小組討論）：
# attribute＝案件屬性，可由欄位直接判讀；risk＝風險特徵，必須有證據
RISK_TAGS = {"首次交易", "預付款", "非最低價決標", "匯款帳戶變更", "單一報價／指定廠商", "付款條件變更",
             "追加變更", "緊急採購", "空運急件", "可能屬管制品"}

out = {"version": "v0.4", "depts": kb_layer.build(), "tagTypes": {}}
# 會診群組（2026-11-15 決策）：會診時稽核處與聯稽合為一個部門；知識庫、確認稿、編號 S／U 仍分開
CONSULT_GROUP = {"aud": "稽核／聯稽", "jaud": "稽核／聯稽"}
for d in out["depts"]:
    d["consult_group"] = CONSULT_GROUP.get(d["key"], d["name"])
    for r in d["rules"]:
        r.pop("stages", None)
        r["points"] = dept_flows.points_of(r)
# 共通決定點與各會診單位預設流程階段（2026-11-15 定案；採購處正式、其餘單位示意）
out["points"] = dept_flows.POINTS
out["flows"] = dept_flows.flows()
if set(out["flows"]) != {d["consult_group"] for d in out["depts"]}:
    sys.exit("flows 的單位與 consult_group 對不上")
all_tags = sorted({t for d in out["depts"] for r in d["rules"] for t in r["tags"] if not t.startswith("（")})
unknown = RISK_TAGS - set(all_tags)
if unknown:
    sys.exit(f"RISK_TAGS 有不存在的標籤：{unknown}")
out["tagTypes"] = {t: ("risk" if t in RISK_TAGS else "attribute") for t in all_tags}
print("標籤", len(all_tags), "個：risk", sorted(RISK_TAGS), "；其餘為 attribute")

c = kb_layer.counts(out["depts"])
print("統計", c)
# 尚未合併任何部門回覆時，數字應與 v0.4 確認稿一致
if not kb_layer.STATE.exists():
    expect = {"總數": 126, "一般檢查": 104, "進一步建議": 22, "事前會診": 106, "履約後查核": 20, "停用": 0}
    if c != expect:
        sys.exit(f"統計與 v0.4 不符：{c} ≠ {expect}")

bad = [r["id"] for d in out["depts"] for r in d["rules"] if list(r) != FIELDS]
if bad:
    sys.exit(f"欄位不齊：{bad}")
# 測試時可指定輸出位置：python export_rules.py <路徑>；正式使用不帶參數，寫到 out/rules.json
p = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "rules.json"
p.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(p, c["總數"], [(d["name"], len(d["rules"])) for d in out["depts"]])
