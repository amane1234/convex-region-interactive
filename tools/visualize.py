#!/usr/bin/env python3
"""영역과 토큰 움직임을 글자 그림으로 보여 주는 도구.

사용법:
    python3 tools/visualize.py examples/sample.txt                 # 영역 + 테두리 + 토큰
    python3 tools/visualize.py examples/sample.txt ssssswww        # 명령 실행 결과와 응답
    python3 tools/visualize.py examples/sample.txt wwwwe --steps   # 한 걸음씩
    python3 tools/visualize.py examples/sample.txt "w*40 e*3 n*2"  # 반복 표기 가능

기호:
    C  중앙 칸      #  원래 영역 칸      +  테두리 칸 (토큰 없음)
    1-9  그 칸의 토큰 수 (10개 이상은 *)
"""
import re
import sys

D = {'n': (0, -1), 's': (0, 1), 'w': (-1, 0), 'e': (1, 0)}


def load(path):
    region, c = set(), None
    y = 0
    with open(path) as f:
        for line in f:
            if line.startswith('%'):
                continue
            line = line.rstrip('\r\n')
            if not line and y == 0:
                continue
            for x, ch in enumerate(line):
                if ch in '#C':
                    region.add((x, y))
                if ch == 'C':
                    c = (x, y)
            y += 1
    border = set()
    for x, y in region:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (x + dx, y + dy)
                if q not in region:
                    border.add(q)
    return region, border, c


def expand_word(s):
    """'w*40 e*3 n' 같은 반복 표기를 펼침"""
    out = []
    for tok in s.split():
        m = re.fullmatch(r'([nswe]+)\*(\d+)', tok)
        out.append(m.group(1) * int(m.group(2)) if m else tok)
    return ''.join(out)


def draw(region, border, c, tokens):
    R = region | border
    xs = [x for x, _ in R]
    ys = [y for _, y in R]
    cnt = {}
    for t in tokens:
        cnt[t] = cnt.get(t, 0) + 1
    lines = []
    for y in range(min(ys), max(ys) + 1):
        row = []
        for x in range(min(xs), max(xs) + 1):
            p = (x, y)
            if p in cnt:
                k = cnt[p]
                row.append(str(k) if k < 10 else '*')
            elif p == c:
                row.append('C')
            elif p in region:
                row.append('#')
            elif p in border:
                row.append('+')
            else:
                row.append(' ')
        lines.append(' '.join(row))
    return '\n'.join(lines)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    region, border, c = load(sys.argv[1])
    R = region | border
    word = expand_word(sys.argv[2]) if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else ''
    steps = '--steps' in sys.argv
    tokens = sorted(border)
    print(f'원래 영역 {len(region)}칸, 테두리 {len(border)}칸, 답(넓이) = {len(R)}')
    print(draw(region, border, c, tokens))
    if not word:
        return
    total = 0
    for i, ch in enumerate(word):
        dx, dy = D[ch]
        moved_in = 0
        nxt = []
        for x, y in tokens:
            q = (x + dx, y + dy)
            if q in R:
                if q == c:
                    moved_in += 1
                nxt.append(q)
            else:
                nxt.append((x, y))
        tokens = nxt
        total += moved_in
        if steps:
            print(f'\n[{i + 1}] {ch}  이번 걸음에 중앙 칸으로 들어온 토큰 {moved_in}, 누적 {total}')
            print(draw(region, border, c, tokens))
    if not steps:
        print(f'\n명령 {len(word)}글자 실행 후:')
        print(draw(region, border, c, tokens))
    print(f'\n응답 = {total}')


if __name__ == '__main__':
    main()
