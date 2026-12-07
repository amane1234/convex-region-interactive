CC ?= gcc
CFLAGS ?= -O2 -Wall -Wextra -std=c11

.PHONY: all test test-py exhaustive clean

all: judge region_area

judge: tools/judge.c
	$(CC) -O2 -Wall -o $@ $<

region_area: solution/region_area.c
	$(CC) $(CFLAGS) -o $@ $<

# 예제 + 무작위 300개 (C 풀이)
test: all
	@for f in examples/*.txt; do printf '%-24s ' $$f; ./judge $$f ./region_area; done
	python3 tools/run_tests.py -n 300 -- ./region_area

# Python 풀이
test-py: judge
	@for f in examples/*.txt; do printf '%-24s ' $$f; ./judge $$f python3 solution/region_area.py; done
	python3 tools/run_tests.py -n 100 -- python3 solution/region_area.py

# 크기 6 이하 모든 볼록 영역 × 모든 중앙 칸
exhaustive: all
	python3 tools/exhaustive.py 6 -- ./region_area

clean:
	rm -f judge region_area
	rm -rf failures
