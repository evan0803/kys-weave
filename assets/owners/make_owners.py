"""把 Evan 提供的島主總圖（2×3 格）切成六張去背全身像與六張圓形頭像。
用法：python assets/owners/make_owners.py
輸入：assets/owners/source/owners-sheet-20261114.jpg
輸出：assets/owners/{id}.webp（全身、透明背景、高 480px）、assets/owners/{id}-badge.webp（160px 圓形頭像）
      以及檢查用 out/owners-preview.png（不進版本紀錄）
"""
import sys, pathlib
from PIL import Image, ImageDraw, ImageFilter
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / 'assets/owners/source/owners-sheet-20261114.jpg'
OUT = ROOT / 'assets/owners'
# 總圖排列：上排 Eric, Jay, Jill；下排 Willy, Maurice, Evan
GRID = [['jaud', 'fin', 'aud'], ['intl', 'acct', 'proc']]
WHITE = 236          # 三個色版都 >= 此值視為白底
BADGE_BG, BADGE_RING = (238, 241, 244), (61, 74, 87)

sheet = Image.open(SRC).convert('RGB')
W, H = sheet.size
cw, ch = W / 3, H / 2


def cut(cell):
    """白底連通區域設為透明（從邊框灌水），內部白色（襯衫、鞋）保留。"""
    w, h = cell.size
    px = cell.load()
    flag = Image.new('L', (w, h), 0)
    fp = flag.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if min(r, g, b) >= WHITE:
                fp[x, y] = 255
    seeds = [(x, 0) for x in range(0, w, 8)] + [(x, h - 1) for x in range(0, w, 8)] \
        + [(0, y) for y in range(0, h, 8)] + [(w - 1, y) for y in range(0, h, 8)]
    for s in seeds:
        if fp[s] == 255:
            ImageDraw.floodfill(flag, s, 128)
    alpha = flag.point(lambda v: 0 if v == 128 else 255)
    alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    rgba = cell.convert('RGBA')
    rgba.putalpha(alpha)
    return rgba.crop(alpha.point(lambda v: 255 if v > 20 else 0).getbbox())


def badge(fig):
    w, h = fig.size
    s = int(h * 0.50)                      # 頭部約佔全身高度上半，取正方形
    sq = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    sq.alpha_composite(fig.crop((0, 0, w, s)), ((s - w) // 2, 0))
    big = 640
    bg = Image.new('RGBA', (big, big), BADGE_BG + (255,))
    head = sq.resize((int(big * 0.96), int(big * 0.96)), Image.LANCZOS)
    bg.alpha_composite(head, ((big - head.width) // 2, int(big * 0.07)))
    mask = Image.new('L', (big, big), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, big - 1, big - 1), fill=255)
    out = Image.new('RGBA', (big, big), (0, 0, 0, 0))
    out.paste(bg, (0, 0), mask)
    ImageDraw.Draw(out).ellipse((6, 6, big - 7, big - 7), outline=BADGE_RING + (255,), width=12)
    return out.resize((160, 160), Image.LANCZOS)


preview = Image.new('RGBA', (6 * 220, 520), (223, 233, 241, 255))
for r, row in enumerate(GRID):
    for c, key in enumerate(row):
        cell = sheet.crop((int(c * cw), int(r * ch), int((c + 1) * cw), int((r + 1) * ch)))
        fig = cut(cell)
        fig = fig.resize((round(fig.width * 480 / fig.height), 480), Image.LANCZOS)
        fig.save(OUT / f'{key}.webp', 'WEBP', quality=86, method=6)
        b = badge(fig)
        b.save(OUT / f'{key}-badge.webp', 'WEBP', quality=88, method=6)
        i = r * 3 + c
        small = fig.resize((round(fig.width * 300 / fig.height), 300), Image.LANCZOS)
        preview.alpha_composite(small, (i * 220 + (220 - small.width) // 2, 10))
        preview.alpha_composite(b, (i * 220 + 30, 340))
        print(key, fig.size, (OUT / f'{key}.webp').stat().st_size, (OUT / f'{key}-badge.webp').stat().st_size)
(ROOT / 'out').mkdir(exist_ok=True)
preview.save(ROOT / 'out/owners-preview.png')
print('preview: out/owners-preview.png')
