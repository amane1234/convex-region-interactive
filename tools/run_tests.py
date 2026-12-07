#!/usr/bin/env python3
"""풀이를 여러 영역에 대해 한꺼번에 채점한다.

사용법:
    python3 tools/run_tests.py -- ./region_area                       # 무작위 200개
    python3 tools/run_tests.py -n 1000 --type jumpy -- ./region_area
    python3 tools/run_tests.py --dir examples -- python3 solution/region_area.py

'--' 뒤에 풀이 실행 명령을 쓴다. 채점기(./judge)가 없으면 tools/judge.c 를 먼저 컴파일한다.
틀리거나 잘못된 경우 그 영역을 failures/ 에 저장하므로, 나중에
    ./judge -v failures/xxx.txt ./region_area
로 질의를 하나씩 따라가 볼 수 있다.
"""
import argparse
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gen  # noqa: E402

JUDGE = os.path.join(ROOT, 'judge')


def ensure_judge():
    src = os.path.join(HERE, 'judge.c')
    if not os.path.exists(JUDGE) or os.path.getmtime(JUDGE) < os.path.getmtime(src):
        subprocess.run(['gcc', '-O2', '-o', JUDGE, src], check=True)


def run_one(path, cmd):
    out = subprocess.run([JUDGE, path] + cmd, capture_output=True, text=True).stdout.strip()
    return out


def main():
    argv = sys.argv[1:]
    if '--' not in argv:
        print(__doc__)
        sys.exit(1)
    i = argv.index('--')
    ap = argparse.ArgumentParser()
    ap.add_argument('-n', type=int, default=200)
    ap.add_argument('--type', default='any', choices=list(gen.GENS) + ['any'])
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--dir', default=None, help='이 폴더의 영역파일만 채점')
    a = ap.parse_args(argv[:i])
    cmd = argv[i + 1:]
    ensure_judge()
    random.seed(a.seed)

    files = []
    tmpdir = tempfile.mkdtemp()
    if a.dir:
        files = [os.path.join(a.dir, f) for f in sorted(os.listdir(a.dir)) if f.endswith('.txt')]
    else:
        for k in range(a.n):
            cells, c, kind = gen.make(a.type)
            p = os.path.join(tmpdir, f'{kind}_{k:05d}.txt')
            with open(p, 'w') as f:
                f.write(f'% type={kind} cells={len(cells)}\n' + gen.render(cells, c))
            files.append(p)

    stat, max_nq, max_len, bad = {}, 0, 0, []
    for k, p in enumerate(files):
        out = run_one(p, cmd)
        verdict = out.split()[0] if out else 'NOOUT'
        stat[verdict] = stat.get(verdict, 0) + 1
        if verdict == 'OK':
            kv = dict(t.split('=') for t in out.split()[1:])
            max_nq = max(max_nq, int(kv['nq']))
            max_len = max(max_len, int(kv['maxlen']))
        else:
            os.makedirs(os.path.join(ROOT, 'failures'), exist_ok=True)
            dst = os.path.join(ROOT, 'failures', os.path.basename(p))
            with open(p) as fi, open(dst, 'w') as fo:
                fo.write(fi.read())
            bad.append((dst, out))
        if (k + 1) % 50 == 0:
            print(f'  {k + 1}/{len(files)} ...', file=sys.stderr)

    print('결과:', stat)
    print(f'최대 질의 수: {max_nq} / 1500, 최대 질의 길이: {max_len} / 250')
    for p, out in bad[:10]:
        print('  실패:', p, '->', out)


if __name__ == '__main__':
    main()
