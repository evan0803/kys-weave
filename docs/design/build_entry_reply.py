"""組出「部門入口與輕量回覆」設計稿：內嵌六張島主頭像。
python docs/design/build_entry_reply.py → docs/design/entry-reply.html
"""
import sys, base64, json, pathlib
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
root = pathlib.Path(__file__).resolve().parents[2]
tpl = (root / 'docs/design/entry-reply-template.html').read_text(encoding='utf-8')
badges = {k: 'data:image/webp;base64,' + base64.b64encode((root / f'assets/owners/{k}-badge.webp').read_bytes()).decode()
          for k in ['proc', 'fin', 'acct', 'intl', 'aud', 'jaud']}
out = tpl.replace('/*BADGE_JSON*/{}', json.dumps(badges))
dst = root / 'docs/design/entry-reply.html'
dst.write_text(out, encoding='utf-8')
print(dst, len(out))
