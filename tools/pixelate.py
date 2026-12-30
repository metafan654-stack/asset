#!/usr/bin/env python3
"""NAI(또는 아무) 일러스트를 게임용 도트로 바꾸는 변환기.

사용 예:
  python3 tools/pixelate.py in.webp out.png --height 96            # 초상화
  python3 tools/pixelate.py in.png out.png --height 48 --cutout   # 스프라이트(배경 제거)

단계: (선택) 배경 제거 → 축소(색 평균) → 고정 팔레트로 색 줄이기 → (선택) 외곽선 → 미리보기 확대본 저장
"""
import argparse
from PIL import Image, ImageFilter
import numpy as np

# 〈심연의 계단〉 고정 팔레트 44색: 차갑고 탁한 바탕 + 성화(주황)·저주(보라)·심연(붉은) 포인트
PALETTE = [
    '#0c0a10', '#17121d', '#241b2e', '#352840', '#4a3a58', '#665374', '#8a7896', '#b4a6bc',
    '#e6dee8', '#1c2226', '#2f3a40', '#4a5a60', '#748890', '#a8b8bc',  # 차가운 회색·강철
    '#3a2418', '#5c3a26', '#8a5a3a', '#b8865a', '#e0b48a', '#f6dcc0',  # 가죽·피부
    '#1e2a1a', '#34482a', '#58703c', '#8aa05a',                          # 이끼·늪
    '#7a2a14', '#c0581e', '#f08a3c', '#ffd07a',                          # 성화
    '#3a1450', '#7a3ab0', '#c07bff',                                     # 저주
    '#8a1c2e', '#e0434f',                                                # 심연·핏빛
    '#f0c9a8', '#d8a080', '#a86a50',                                     # 피부 중간톤
    '#2a4a7a', '#5fa8ff', '#bfe0ff',                                     # 눈·서리
    '#3a0c18', '#5e1426', '#a8243a', '#ff2a3a',                          # 진홍 망토·심연의 빛
]

def hex2rgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def pal_image(pal):
    p = Image.new('P', (1, 1)); flat = []
    for c in pal: flat += list(hex2rgb(c))
    flat += flat[:3] * (256 - len(pal)); p.putpalette(flat); return p

def cutout(im, tol=38):
    """모서리 색과 비슷한 배경을 투명하게 (단색 배경으로 뽑았을 때)."""
    a = np.asarray(im.convert('RGB')).astype(int); h, w, _ = a.shape
    # 배경색 = 위쪽 테두리 줄의 중앙값 (아래쪽은 바닥·그림자가 닿는 경우가 많다)
    bg = np.median(np.concatenate([a[0], a[:, 0][: h // 2], a[:, -1][: h // 2]]), axis=0)
    d = np.sqrt(((a - bg) ** 2).sum(-1)); mask = (d > tol).astype(np.uint8) * 255
    m = Image.fromarray(mask).filter(ImageFilter.MedianFilter(5))
    out = im.convert('RGBA'); out.putalpha(m); return out

def despeckle(idx, passes=2):
    """상하좌우 넷이 모두 같은 색인데 혼자 다른 점(노이즈)을 이웃 색으로 바꾼다."""
    a = idx.copy()
    for _ in range(passes):
        up, dn = np.roll(a, 1, 0), np.roll(a, -1, 0); lf, rt = np.roll(a, 1, 1), np.roll(a, -1, 1)
        lone = (up == dn) & (dn == lf) & (lf == rt) & (a != up)
        a = np.where(lone, up, a)
        # 셋이 같고 나 혼자 다르면 그 색으로 (가는 선은 남기도록 대각선 확인)
        maj = ((up == lf) & (lf == rt) & (a != up)) | ((dn == lf) & (lf == rt) & (a != dn))
        diag = np.roll(np.roll(a, 1, 0), 1, 1)
        a = np.where(maj & (diag != a), np.where((up == lf), up, dn), a)
    return a.astype(np.uint8)

def shift(a, dy, dx):
    """np.roll과 달리 반대편으로 넘어가지 않는 이동 (빈 곳은 False/0)."""
    out = np.zeros_like(a); h, w = a.shape[:2]
    out[max(dy,0):h+min(dy,0), max(dx,0):w+min(dx,0)] = a[max(-dy,0):h+min(-dy,0), max(-dx,0):w+min(-dx,0)]
    return out

def clean_alpha(al):
    """축소하면 연기·머리카락 끝이 점처럼 흩어진다: 이웃이 1개 이하인 점은 지우고, 사방이 막힌 구멍은 메운다."""
    a = al.copy()
    for _ in range(2):
        n = sum(shift(a, dy, dx) for dy, dx in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)))
        a = np.where(a & (n <= 2), False, a)
        n4 = sum(shift(a, dy, dx) for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)))
        a = np.where(~a & (n4 >= 4), True, a)
    return a

def keep_lines(src, size, line=34):
    """평균 축소는 눈매·머리카락 선을 뭉갠다. 원본을 조금 선명하게 한 뒤 LANCZOS로 줄이고,
    칸 안에 진한 선이 지나가면(평균보다 확 어두운 픽셀) 그 칸은 어두운 색을 쓴다."""
    k = max(1, round(src.height / size[1]))
    sharp = src.filter(ImageFilter.UnsharpMask(radius=max(1, k // 2), percent=120, threshold=2))
    base = np.asarray(sharp.resize(size, Image.LANCZOS)).astype(float)
    mn = np.asarray(src.filter(ImageFilter.MinFilter(3 if k < 6 else 5)).resize(size, Image.BOX)).astype(float)
    lum = lambda a: a @ [.3, .59, .11]
    m = (lum(base) - lum(mn)) > line
    out = np.where(m[..., None], mn * .85 + base * .15, base)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

def pixelate(im, height, outline=True, contrast=1.08, outline_color=None):
    im = im.convert('RGBA'); w = round(im.width * height / im.height)
    k = im.height / height
    if im.getextrema()[3][0] < 255:  # 투명 배경이 있으면: 출력 1픽셀보다 가는 연기·털을 미리 걷어낸다
        n = max(3, int(k * .8) | 1)
        al = im.split()[-1].filter(ImageFilter.MinFilter(n)).filter(ImageFilter.MaxFilter(n)); im.putalpha(al)
    rgbA = np.asarray(im).astype(float); vis = rgbA[..., 3] > 0
    if vis.any():  # 그림 부분만 기준으로 밝기 범위를 넓힌다 (어두운 그림이 탁해지지 않게)
        lum = rgbA[..., :3] @ [.3, .59, .11]; lo, hi = np.percentile(lum[vis], [2, 99])
        if hi - lo > 20:
            rgbA[..., :3] = np.clip((rgbA[..., :3] - lo) * (235 / (hi - lo)) + 10, 0, 255)
            im = Image.fromarray(rgbA.astype(np.uint8), 'RGBA')
    small = im.resize((w, height), Image.BOX)  # 칸마다 색 평균 (알파용)
    rgb = keep_lines(im.convert('RGB'), (w, height))
    if contrast != 1:
        a = np.asarray(rgb).astype(float); a = (a - 128) * contrast + 128
        rgb = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    q = rgb.quantize(palette=pal_image(PALETTE), dither=Image.Dither.NONE)
    q = Image.fromarray(despeckle(np.asarray(q))).convert('P'); q.putpalette(pal_image(PALETTE).getpalette())
    q = q.convert('RGBA')
    alpha = np.asarray(small.split()[-1]) > 110
    alpha = clean_alpha(alpha)
    arr = np.asarray(q).copy(); arr[..., 3] = np.where(alpha, 255, 0)
    if outline:
        sol = alpha; edge = np.zeros_like(sol)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            edge |= shift(sol, dy, dx)
        edge &= ~sol
        arr[edge] = (*hex2rgb(outline_color or PALETTE[0]), 255)
    return Image.fromarray(arr)

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--height', type=int, default=96)
    ap.add_argument('--cutout', action='store_true', help='단색 배경 제거')
    ap.add_argument('--no-outline', action='store_true')
    ap.add_argument('--outline-color', type=str, default='', help='외곽선 색 (어두운 배경에 놓일 그림은 #5e1426 등)')
    ap.add_argument('--crop', type=str, default='', help='x,y,w,h 로 먼저 자르기')
    ap.add_argument('--preview', type=int, default=4, help='확대 미리보기 배율 (0이면 저장 안 함)')
    a = ap.parse_args()
    im = Image.open(a.src)
    if a.crop:
        x, y, w, h = map(int, a.crop.split(',')); im = im.crop((x, y, x + w, y + h))
    if a.cutout: im = cutout(im)
    px = pixelate(im, a.height, outline=a.cutout and not a.no_outline, outline_color=a.outline_color or None)
    px.save(a.dst)
    if a.preview:
        px.resize((px.width * a.preview, px.height * a.preview), Image.NEAREST).save(a.dst.rsplit('.', 1)[0] + f'_x{a.preview}.png')
    print(a.dst, px.size)
