"""把島主設計稿組成單一 HTML：內嵌六張島嶼插畫與六位島主圖片（base64）。
先跑 python assets/owners/make_owners.py 產生島主圖，再跑
python docs/design/build_owners.py → docs/design/island-owners.html
"""
import sys, base64, json, pathlib
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

root = pathlib.Path(__file__).resolve().parents[2]
tpl = (root / 'docs/design/owners-template.html').read_text(encoding='utf-8')
b64 = lambda p: 'data:image/webp;base64,' + base64.b64encode(p.read_bytes()).decode()
keys = ['proc', 'fin', 'acct', 'intl', 'aud', 'jaud']
islands = {k: b64(root / f'assets/islands/{k}.webp') for k in keys}
owners = {k: {'full': b64(root / f'assets/owners/{k}.webp'), 'badge': b64(root / f'assets/owners/{k}-badge.webp')} for k in keys}
out = tpl.replace('/*IMG_JSON*/{}', json.dumps(islands)).replace('/*OWNER_JSON*/{}', json.dumps(owners))
dst = root / 'docs/design/island-owners.html'
dst.write_text(out, encoding='utf-8')
print(dst, len(out))
