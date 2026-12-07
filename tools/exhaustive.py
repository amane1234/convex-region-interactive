#!/usr/bin/env python3
"""크기 N 이하의 모든 볼록 영역 × 모든 중앙 칸 위치를 채점한다 (작은 경우 전수 검사).

사용법:
    python3 tools/exhaustive.py 6 -- ./region_area

크기 7 이면 볼록 영역 765개, 중앙 칸 위치까지 4964가지.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen  # noqa: E402
from run_tests import JUDGE, ensure_judge  # noqa: E402


def canon(cells):
    mx = min(x for x, _ in cells)
    my = min(y for _, y in cells)
    return frozenset((x - mx, y - my) for x, y in cells)


def all_convex(n):
    level = {canon({(0, 0)})}
    found = set(level)
    for _ in range(2, n + 1):
        nxt = set()
        for p in level:
            for x, y in p:
                for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if q not in p:
                        nxt.add(canon(set(p) | {q}))
        level = nxt
        found |= nxt
    return [p for p in found if gen.connected_convex(set(p))]


def main():
    argv = sys.argv[1:]
    if '--' not in argv or argv.index('--') != 1:
        print(__doc__)
        sys.exit(1)
    n = int(argv[0])
    cmd = argv[2:]
    ensure_judge()
    polys = all_convex(n)
    print(f'볼록 영역 {len(polys)}개', file=sys.stderr)
    tmp = os.path.join(tempfile.mkdtemp(), 'r.txt')
    total = bad = 0
    for poly in sorted(polys, key=sorted):
        for c in sorted(poly):
            with open(tmp, 'w') as f:
                f.write(gen.render(set(poly), c))
            out = subprocess.run([JUDGE, tmp] + cmd, capture_output=True, text=True).stdout.strip()
            total += 1
            if not out.startswith('OK'):
                bad += 1
                if bad <= 5:
                    print('실패:', sorted(poly), 'C =', c, '->', out)
    print(f'전체 {total}가지, 실패 {bad}')


if __name__ == '__main__':
    main()
