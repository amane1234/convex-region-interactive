# 볼록 영역 넓이 구하기 (인터랙티브) — 풀이 · 해설 · 도구

격자 위 볼록 영역을 테두리의 토큰 움직임만으로 알아내는 인터랙티브 문제의 풀이, 해설, 그리고 직접 실험해 볼 수 있는 로컬 도구 모음입니다.

- **온라인 저지:** [QOJ 7836](https://qoj.ac/problem/7836) 에서 제출해 볼 수 있습니다.
- **문제:** 중앙 칸으로 토큰이 들어간 횟수만 알려 주는 질의(최대 1500번, 길이 250)로, 테두리를 포함한 영역의 넓이를 구한다.
- **해설:** [docs/explanation.md](docs/explanation.md)
- **난이도(체감):** Codeforces 2900~3200 정도. 응답 하나로 "특정 칸의 토큰 수"를 뽑는 도구를 만드는 것과, 대각선 모양 영역을 처리하는 것이 핵심입니다.

## 폴더 구조

```
solution/
  region_area.c      C 풀이 (C11)
  region_area.py     Python 풀이 (같은 알고리즘)
docs/
  explanation.md     해설 (도구, 알고리즘, 질의 수 분석, 안 되는 방법들)
tools/
  judge.c            로컬 인터랙티브 채점기
  gen.py             무작위 볼록 영역 생성기 (6종)
  run_tests.py       여러 영역 한꺼번에 채점, 실패 영역 저장
  exhaustive.py      작은 영역 전수 검사
  visualize.py       영역·테두리·토큰 움직임을 글자 그림으로 보기
examples/            예제 영역 (문제 그림, 대각선 띠, 마름모)
```

## 온라인 저지에 제출하기

[QOJ 7836](https://qoj.ac/problem/7836) 에 `solution/region_area.c`(C11) 또는 `solution/region_area.py`(Python 3)를 그대로 제출하면 됩니다. 제출 전에 아래 로컬 도구로 먼저 확인해 보는 것을 권합니다.

## 빠른 시작

```sh
make                 # 채점기(judge)와 C 풀이(region_area) 컴파일
make test            # 예제 + 무작위 300개 채점 (C)
make test-py         # Python 풀이 채점
make exhaustive      # 크기 6 이하 모든 볼록 영역 × 모든 중앙 칸
```

### 채점기로 한 영역 돌려 보기

```sh
./judge examples/sample.txt ./region_area
# OK ans=29 true=29 nq=79 maxlen=51

./judge -v examples/sample.txt python3 solution/region_area.py   # 질의와 응답을 하나씩 보기
```

영역파일은 원래 영역만 그립니다. `#` = 영역 칸, `C` = 중앙 칸, 그 밖의 문자 = 빈 칸이고, `%`로 시작하는 줄은 주석입니다. 테두리는 채점기가 붙이고, 볼록 조건과 41×41 제한도 검사합니다.

```
...#
.###
####
.C..
```

### 토큰 움직임 보기

```sh
python3 tools/visualize.py examples/sample.txt                  # 영역 + 테두리 + 토큰
python3 tools/visualize.py examples/sample.txt ssssswww         # 실행 후 위치와 응답
python3 tools/visualize.py examples/sample.txt "w*40 e*2" --steps   # 한 걸음씩, 반복 표기 가능
```

`C` 중앙 칸, `#` 원래 영역, `+` 토큰 없는 테두리, 숫자 = 그 칸의 토큰 수입니다. 행 묶음(`w*40`)이 어떻게 생기는지 눈으로 확인할 때 유용합니다.

### 무작위 / 극단적인 영역으로 시험

```sh
python3 tools/gen.py --type band --seed 3                # 대각선 띠 하나 보기
python3 tools/gen.py --count 100 --out tests/jumpy --type jumpy
python3 tools/run_tests.py -n 1000 --type jumpy -- ./region_area
python3 tools/run_tests.py --dir examples -- python3 solution/region_area.py
```

틀린 경우 그 영역이 `failures/`에 저장되므로 `./judge -v failures/xxx.txt ./region_area`로 다시 따라가 볼 수 있습니다. 직접 만든 풀이도 `--` 뒤에 실행 명령만 바꿔 넣으면 같은 방식으로 채점됩니다.

## 풀이 한눈에 보기

1. 처음 상태에서 `e^k`, `w^k`, `n^k`, `s^k`를 이분 탐색해서 중앙 칸의 행·열 끝을 구한다.
2. `Q(P+경로) − Q(P+경로[:-1])` = "P 직후 경로 출발 칸의 토큰 수". 경로가 꺾이는 칸마다 같은 방향 다음 칸이 영역 안이어야 한다.
3. `w^40`으로 행마다 토큰을 서쪽 끝에 모으고 `e^m`으로 옮겨, 아는 칸에 도착하는 m 으로 행 끝을 잰다.
4. 중앙 칸의 열과 만나는 행부터 재고, 그 바깥은 "원래 영역 칸 찾기 → 바로 옆 행 재기"로 한 행씩 넓힌다. 행이 전부 테두리면 멈춘다.

질의 수는 이론상 약 1360번 이하이고, 실제 테스트에서는 최대 약 640번이었습니다. 자세한 근거는 [해설](docs/explanation.md)에 있습니다.
