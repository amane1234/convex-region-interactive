#!/usr/bin/env python3
"""무작위 볼록 영역 생성기.

원래 볼록 영역(테두리 제외)을 영역파일 형식('#', 'C', '.')으로 만든다.
테두리까지 41x41 안에 들어가도록 원래 영역은 39x39 안으로 제한한다.

사용법:
    python3 tools/gen.py                        # 무작위 1개를 화면에 출력
    python3 tools/gen.py --type band --seed 3   # 종류 지정
    python3 tools/gen.py --count 100 --out tests/random   # 파일 100개 저장

종류 (--type):
    random   행마다 구간, 서쪽 끝은 골짜기·동쪽 끝은 산 모양 (일반적인 볼록 영역)
    jumpy    random 과 같지만 행 끝이 크게 튐 (계단이 가파른 경우)
    band     대각선 띠 (중앙 칸의 행·열과 만나지 않는 칸이 많음)
    diamond  마름모/비대칭 마름모
    stairs   정사각형 여러 개를 계단처럼 이은 모양
    rect     직사각형
    any      위 중 무작위
"""
import argparse
import os
import random

MAXW = 39


def connected_convex(cells):
    rows, cols = {}, {}
    for x, y in cells:
        rows.setdefault(y, []).append(x)
        cols.setdefault(x, []).append(y)
    for v in list(rows.values()) + list(cols.values()):
        if max(v) - min(v) + 1 != len(v):
            return False
    start = next(iter(cells))
    seen, stack = {start}, [start]
    while stack:
        x, y = stack.pop()
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if q in cells and q not in seen:
                seen.add(q)
                stack.append(q)
    return len(seen) == len(cells)


def unimodal(n, big):
    """한 지점에서 양쪽으로 갈수록 커지는 수열 (0 이상)"""
    p = random.randint(0, n - 1)
    a = [0] * n
    steps = [0] * random.randint(0, 4) + list(range(1, big + 1))
    for i in range(p - 1, -1, -1):
        a[i] = a[i + 1] + random.choice(steps)
    for i in range(p + 1, n):
        a[i] = a[i - 1] + random.choice(steps)
    return a


def gen_rows(big):
    h = random.randint(1, MAXW)
    lo, hi = unimodal(h, big), unimodal(h, big)
    width = random.randint(0, MAXW - 1)
    cells = set()
    for y in range(h):
        a, b = lo[y], width - hi[y]
        if a > b:
            return None
        cells.update((x, y) for x in range(a, b + 1))
    return cells


def gen_band():
    n = random.randint(3, MAXW)
    th = random.randint(1, 8)
    steps = random.choice([[1], [0, 1], [0, 0, 1], [1, 2], [2], [0, 3], [0, 0, 5]])
    cells, x = set(), 0
    for y in range(n):
        cells.update((x + k, y) for k in range(th))
        x += random.choice(steps)
    if random.random() < 0.5:
        cells = {(-x, y) for x, y in cells}
    return cells


def gen_diamond():
    r1, r2 = random.randint(1, 19), random.randint(1, 19)
    return {(x, y) for x in range(-19, 20) for y in range(-19, 20) if abs(x) * r2 + abs(y) * r1 <= r1 * r2}


def gen_stairs():
    w, h = random.randint(2, 8), random.randint(2, 8)
    cells, x, y = set(), 0, 0
    while x + w <= MAXW and y + h <= MAXW:
        cells.update((x + i, y + j) for i in range(w) for j in range(h))
        x += random.randint(1, w - 1)
        y += random.randint(1, h - 1)
    if random.random() < 0.5:
        cells = {(-x, y) for x, y in cells}
    return cells


def gen_rect():
    return {(x, y) for x in range(random.randint(1, MAXW)) for y in range(random.randint(1, MAXW))}


GENS = {
    'random': lambda: gen_rows(random.choice([1, 2, 3])),
    'jumpy': lambda: gen_rows(random.choice([5, 10, 20, 38])),
    'band': gen_band,
    'diamond': gen_diamond,
    'stairs': gen_stairs,
    'rect': gen_rect,
}


def make(kind):
    while True:
        k = random.choice(list(GENS)) if kind == 'any' else kind
        cells = GENS[k]()
        if not cells or not connected_convex(cells):
            continue
        xs = [x for x, _ in cells]
        ys = [y for _, y in cells]
        if max(xs) - min(xs) >= MAXW or max(ys) - min(ys) >= MAXW:
            continue
        mx, my = min(xs), min(ys)
        cells = {(x - mx, y - my) for x, y in cells}
        c = random.choice(sorted(cells))
        return cells, c, k


def render(cells, c):
    w = max(x for x, _ in cells) + 1
    h = max(y for _, y in cells) + 1
    out = []
    for y in range(h):
        out.append(''.join('C' if (x, y) == c else ('#' if (x, y) in cells else '.') for x in range(w)).rstrip('.'))
    return '\n'.join(out) + '\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--type', default='any', choices=list(GENS) + ['any'])
    ap.add_argument('--seed', type=int, default=None)
    ap.add_argument('--count', type=int, default=1)
    ap.add_argument('--out', default=None, help='저장할 폴더 (없으면 화면 출력)')
    a = ap.parse_args()
    random.seed(a.seed)
    if a.out:
        os.makedirs(a.out, exist_ok=True)
    for i in range(a.count):
        cells, c, k = make(a.type)
        text = f'% type={k} cells={len(cells)}\n' + render(cells, c)
        if a.out:
            with open(os.path.join(a.out, f'{k}_{i:04d}.txt'), 'w') as f:
                f.write(text)
        else:
            print(text)


if __name__ == '__main__':
    main()
