import sys
from collections import deque

# 인터랙티브: 볼록 영역 넓이
# 좌표: 중앙 칸 c = (0,0), x 동쪽(+), y 남쪽(+). R = 테두리 포함 영역 (41x41 안).
#
# [도구 1] 처음 토큰으로 d^k: c 의 행/열 끝을 이분 탐색.
# [도구 2] 칸 q 의 토큰 수: Q(P+경로) - Q(P+경로의 마지막 글자 뺀 것).
#          경로 = q 에서 c 까지 곧은 구간들. 꺾이는 칸마다 "같은 방향 다음 칸"이 R 안이면
#          (그 칸에서 막혀 쌓이는 묶음이 없으므로) 마지막 걸음에 들어가는 토큰 = P 직후 q 의 토큰.
# [도구 3] 줄 묶음: w^40 → 행마다 서쪽 끝에 모임, e^m 으로 옮겨 q 에 오는 m 을 찾으면 서쪽 끝 = q.x - m.
#          동쪽 끝은 e^40 w^m.
# 1단계: c 의 열과 만나는 행들 (곧은 경로, 예측으로 시험 1회 = 질의 1번).
# 2단계: 위·아래로 한 행씩 넓히기. 행 y 가 전부 테두리면 끝. 아니면 행 y 의 원래 영역 칸 (x0,y) 를
#        찾고, 다음 행 묶음이 (x0, y±1) 에 오는 m 을 (x0,y) 를 거쳐 c 로 가는 경로로 셈.

K = 40
QLIM = 1495

cache = {}
nq = 0
out_of_budget = False


def ask(w):
    global nq, out_of_budget
    if not w:
        return 0
    if w in cache:
        return cache[w]
    if nq >= QLIM or len(w) > 250:          # 제한 넘지 않게
        out_of_budget = True
        return 0
    sys.stdout.write("? " + w + "\n")
    sys.stdout.flush()
    line = sys.stdin.readline()
    if not line:
        sys.exit(0)
    r = int(line)
    if r < 0:
        sys.exit(0)
    nq += 1
    cache[w] = r
    return r


# ---------- 지식: 알려진 행 ----------
inset = set()        # R 안이라고 아는 칸
rows = {}            # y -> (L, R)
srow = {}            # y -> 그 행의 테두리 칸 수 (묶음 크기)


def set_row(y, L, R):
    rows[y] = (L, R)
    for x in range(L, R + 1):
        inset.add((x, y))


def isin(x, y):
    return (x, y) in inset


# ---------- 도구 1 ----------
def line_extent(d):
    full = ask(d * K)
    lo, hi = 1, K                            # c 의 이웃은 항상 영역 안 → 거리 ≥ 1
    while lo < hi:
        mid = (lo + hi) // 2
        if ask(d * mid) == full:
            hi = mid
        else:
            lo = mid + 1
    return lo


# ---------- 1단계: 곧은 경로 (예측으로 시험 1회 = 질의 1번) ----------
# A(m,d) = Q(p1^K p2^m sd^d) = base(m) + Σ_{j≤d} s_j·hit_j(m),
# hit_j(m) = [m == m_j] (줄 끝이 바로 출발 칸이면 [m ≥ m_j])
class Fam:
    def __init__(self, p1, p2, sd):
        self.p1, self.p2, self.sd = p1, p2, sd
        self.m = [-1] * (K + 1)
        self.s = [0] * (K + 1)
        self.pile = [False] * (K + 1)

    def A(self, m, d):
        return ask(self.p1 * K + self.p2 * m + self.sd * d)

    def pred(self, m, d):
        v = self.A(m, 0)                    # base(m): m 마다 한 번만 실제 질의
        for j in range(1, d + 1):
            if self.m[j] >= 0 and (m == self.m[j] or (self.pile[j] and m > self.m[j])):
                v += self.s[j]
        return v

    def E(self, m, d):
        return self.A(m, d) - self.pred(m, d - 1)


def measure1(f, d, g):
    g = max(0, min(K, g))
    found, val = -1, 0
    for r in range(K + 1):
        if found >= 0 or out_of_budget:
            break
        c1, c2 = g + r, g - r
        if c1 <= K:
            e = f.E(c1, d)
            if e > 0:
                found, val = c1, e
                continue
        if r and c2 >= 0:
            e = f.E(c2, d)
            if e > 0:
                found, val = c2, e
    f.pile[d] = False
    if found > 0 and not out_of_budget:
        e = f.E(found - 1, d)
        if e > 0:                            # 줄 끝이 그 칸 → m 이 커져도 계속 참
            f.pile[d] = True
            found -= 1
            val = e
            while found > 0 and not out_of_budget:
                e = f.E(found - 1, d)
                if e <= 0:
                    break
                found -= 1
                val = e
    # 가장 작은 m 에서 찾았어도 쌓임일 수 있음 → 한 칸 더 큰 m 으로 확인
    if found >= 0 and not f.pile[d] and found < K and not out_of_budget:
        f.m[d] = -1
        if f.E(found + 1, d) > 0:
            f.pile[d] = True
    f.m[d] = found
    f.s[d] = val
    return max(found, 0)


# ---------- 2단계: 깨끗한 경로 (c 에서 거꾸로 한 번의 BFS) ----------
# 상태 (칸 t, 들어온 방향 d): 거기서 c 까지 남은 최소 길이.
# t 에서 방향을 바꾸려면 "들어온 방향 다음 칸"이 R 안이어야 함 (쌓임 방지). 되돌아가기 금지.
DX = (0, 0, -1, 1)
DY = (-1, 1, 0, 0)
DC = 'nswe'
rem = {}
nxt = {}


def can_go(x, y, din, nd):
    if nd == (din ^ 1):
        return False
    if nd != din and not isin(x + DX[din], y + DY[din]):
        return False
    return True


def compute_paths():
    rem.clear()
    nxt.clear()
    q = deque()
    for d in range(4):
        rem[(0, 0, d)] = 0
        nxt[(0, 0, d)] = -1
        q.append((0, 0, d))
    while q:
        ux, uy, nd = q.popleft()             # u 에 nd 방향으로 들어온 상태
        tx, ty = ux - DX[nd], uy - DY[nd]    # 이전 칸 t, 거기서 nd 로 나옴
        if not isin(tx, ty) or (tx == 0 and ty == 0):
            continue
        base = rem[(ux, uy, nd)] + 1
        for din in range(4):
            key = (tx, ty, din)
            if key in rem or not can_go(tx, ty, din, nd):
                continue
            rem[key] = base
            nxt[key] = nd
            q.append(key)


def path_from(qx, qy):
    """출발 칸 q 에서 c 까지의 경로 문자열 (없으면 None)"""
    best, bd = -1, -1
    for nd in range(4):
        ux, uy = qx + DX[nd], qy + DY[nd]
        if not isin(ux, uy):
            continue
        r = 0 if (ux == 0 and uy == 0) else rem.get((ux, uy, nd), -1)
        if r < 0:
            continue
        if best < 0 or r + 1 < best:
            best, bd = r + 1, nd
    if best < 0:
        return None
    out = []
    x, y, d = qx, qy, bd
    while True:
        out.append(DC[d])
        x += DX[d]
        y += DY[d]
        if x == 0 and y == 0:
            break
        d = nxt[(x, y, d)]
    return ''.join(out)


def E2(p1, p2, m, path):
    """묶음 p1^K p2^m 뒤 경로 출발 칸에 있는 토큰 수"""
    w = p1 * K + p2 * m + path
    return ask(w) - ask(w[:-1])


def measure2n(p1, p2, path, g):
    """쌓임이 없다고 확실할 때: (찾은 m, 그때의 토큰 수), 없으면 (-1, 0)"""
    g = max(0, min(K, g))
    for r in range(K + 1):
        if out_of_budget:
            break
        c1, c2 = g + r, g - r
        if c1 <= K:
            e = E2(p1, p2, c1, path)
            if e > 0:
                return c1, e
        if r and c2 >= 0:
            e = E2(p1, p2, c2, path)
            if e > 0:
                return c2, e
    return -1, 0


def find_region0(y):
    """알려진 행 y 에서 원래 영역 칸(토큰 없는 칸) 하나의 x.
    e^m 뒤 (R_y, y) 에 쌓이는 토큰 = [R_y-m, R_y] 의 테두리 칸 수 → "전부 테두리"는 m 에 대해 단조"""
    L, R = rows[y]
    compute_paths()
    path = path_from(R, y)
    if path is None:
        return None
    lo, hi = 1, R - L                        # 동쪽 끝 칸은 테두리 → m=0 은 참
    while lo < hi and not out_of_budget:
        mid = (lo + hi) // 2
        w = 'e' * mid + path
        if ask(w) - ask(w[:-1]) == mid + 1:
            lo = mid + 1
        else:
            hi = mid
    return R - lo


def main():
    L0 = -line_extent('e')
    R0 = line_extent('w')
    T0 = -line_extent('s')
    B0 = line_extent('n')

    # ---------- 1단계 ----------
    rl = {0: L0}
    rr = {0: R0}
    ss = {}
    jobs = [('w', 'e', 'n', 0, 1, B0, -L0), ('e', 'w', 'n', 1, 1, B0, R0),
            ('w', 'e', 's', 0, -1, -T0, -L0), ('e', 'w', 's', 1, -1, -T0, R0)]
    for p1, p2, sd, kind, sgn, lim, g in jobs:
        if out_of_budget:
            break
        f = Fam(p1, p2, sd)
        for d in range(1, lim + 1):
            if out_of_budget:
                break
            m = measure1(f, d, g)
            y = sgn * d
            if kind == 0:
                rl[y] = -m
                ss[y] = f.s[d]
            else:
                rr[y] = m
            g = m
    for y in range(T0, B0 + 1):
        set_row(y, rl.get(y, 0), rr.get(y, 0))
        srow[y] = ss.get(y, 0)

    # ---------- 2단계: 위·아래로 한 행씩 ----------
    for sg in (1, -1):
        if out_of_budget:
            break
        y = B0 if sg > 0 else T0
        while not out_of_budget and -K <= y + sg <= K:
            L, R = rows[y]
            if srow.get(y, 0) >= R - L + 1:   # 전부 테두리 → 그 바깥에는 행이 없음
                break
            x0 = find_region0(y)
            if x0 is None or out_of_budget:
                break
            compute_paths()
            path = path_from(x0, y)
            if path is None:
                break
            p2 = ('n' if sg > 0 else 's') + path   # (x0, y+sg) → (x0, y) → c
            Y = y + sg
            ml, sY = measure2n('w', 'e', p2, x0 - L)
            mr, _ = measure2n('e', 'w', p2, R - x0)
            if ml < 0 or mr < 0:
                break
            set_row(Y, x0 - ml, x0 + mr)
            srow[Y] = sY
            y = Y

    area = sum(R - L + 1 for L, R in rows.values())
    sys.stdout.write("! %d\n" % area)
    sys.stdout.flush()


main()
