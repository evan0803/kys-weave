"""劇本一動畫走查：把 tools/story/story_anim.html（動畫層）放進 index.html。
  python tools/story/build_story.py          產生設計稿與離線測試檔，不動 index.html
  python tools/story/build_story.py --apply  更新 index.html（展示版）裡的動畫層；先備份到 .claude/backups
動畫層在 index.html 中以 story-anim:start／end 兩個註解框住，重跑只會換掉這一段，不會重複插入。
輸出：out/story/劇本一動畫_離線版.html（斷網可開）、out/story/story-artifact.html（claude.ai 私人成品用）"""
import re, sys, shutil, datetime
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parents[2]
INDEX = ROOT / "index.html"
S, E = "<!-- story-anim:start -->", "<!-- story-anim:end -->"
html = INDEX.read_text(encoding="utf-8")                       # 讀入時換行統一成 \n
base = re.sub(re.escape(S) + r".*?" + re.escape(E) + r"\n*", "", html, flags=re.S)
assert base.count("</body>") == 1 and S not in base
layer = (ROOT / "tools/story/story_anim.html").read_text(encoding="utf-8").strip()


def insert(auto):
    flag = "<script>window.STORY_AUTOSTART=true</script>\n" if auto else ""
    return base.replace("</body>", f"{S}\n{flag}{layer}\n{E}\n</body>")


if "--apply" in sys.argv:
    bak = ROOT / f".claude/backups/index.html.bak-{datetime.date.today():%Y%m%d}"
    bak.parent.mkdir(parents=True, exist_ok=True)
    if not bak.exists():
        shutil.copy2(INDEX, bak)
    INDEX.write_text(insert(False), encoding="utf-8", newline="\r\n")
    print("已更新 index.html；備份", bak.name, INDEX.stat().st_size)

page = insert(True)
out = ROOT / "out/story"
out.mkdir(parents=True, exist_ok=True)
art = re.sub(r"<!doctype html>\s*|</?html[^>]*>\s*|</?head>\s*|</?body>\s*|<meta charset[^>]*>\s*|<meta name=\"viewport\"[^>]*>\s*", "", page, flags=re.I)
art = art.replace("<title>遠東經緯島</title>", "<title>經緯島劇本一動畫</title>")
(out / "story-artifact.html").write_text(art, encoding="utf-8")
off = page
for rel in ("build/three.min.js", "examples/js/controls/OrbitControls.js"):
    tag = f'<script src="https://cdn.jsdelivr.net/npm/three@0.147.0/{rel}"></script>'
    assert tag in off, rel
    off = off.replace(tag, "<script>\n" + (ROOT / "node_modules/three" / rel).read_text(encoding="utf-8").replace("</script", "<\\/script") + "\n</script>")
off = re.sub(r"<link[^>]+fonts\.googleapis\.com[^>]*>\s*", "", off)
(out / "劇本一動畫_離線版.html").write_text(off, encoding="utf-8")
print("OK", len(art.encode()), len(off.encode()))
