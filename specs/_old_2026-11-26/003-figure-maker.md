# 명세서 003 — 그림 에이전트 — 구조도와 결과 그래프

- 사용자 의도: 논문의 방법과 결과를 한눈에 이해할 수 있는 그림을 만든다.
- 입력: `paper/TEMPLATE_NOTES.md`, `specs/000-HANDOFF.md`, `specs/001-experiment-runner.md`(설정과 `results.json` 키), `experiments/runs/`
- 공통 규칙: 그림 안 글자는 영문, 흑백 인쇄에서도 구분, 한 단 폭 78 mm 기준, 인쇄 시 글자 7 pt 이상

## 만들 그림 (우선순위 순)
| 번호 | 파일 이름 | 보여줄 것 | 시작 조건 |
|---|---|---|---|
| F1 | `fig_pipeline` | 교사(ResNet32x4) → 증류(Z-score 표시) → 학생(ResNet8x4) → PTQ / QAT 두 갈래 → 평가(Accuracy, ECE, temperature scaling) | 바로 |
| F2 | `fig_reliability` | 신뢰도 곡선(확신도 대 실제 정확도). M0, M1, M2 × FP32, 4비트. 완전 보정 대각선 포함 | 001의 해당 결과 |
| F3 | `fig_bits` | x축 비트(32, 8, 4), y축 정확도와 ECE를 **위아래 두 칸**으로 (한 칸에 y축 두 개 금지). 방법별 선 모양·마커 구분, PTQ와 QAT 구분, 표준편차 막대 | 001 완료 |
| F4 (지면이 되면) | `fig_temperature` | base temperature별 정확도와 ECE (M2) | 보조 실험 완료 |

- F2, F3의 스크립트는 미리 써 둘 수 있다. 시험용 가짜 데이터는 scratchpad에서만 쓰고 `figures/`에 그림으로 남기지 않는다.
- F2는 seed 0 하나를 쓸지 seed 평균을 쓸지 정해 보고에 적는다. 표본이 적은 구간(예: 50개 미만)은 흐리게 표시하거나 표본 수를 함께 보여준다.
- F1에는 숫자를 넣지 않는다.

## 산출물
`figures/src/<이름>.py`, `figures/<이름>.pdf`, `figures/<이름>.png`(300 dpi), F1은 `.svg`도

## 완료 기준
- PNG를 열어 겹침·잘림이 없음을 확인한다.
- 그래프의 값 몇 개를 `results.json`과 대조해 일치함을 보고한다.
- 그림마다 캡션 초안(국문 1줄, 영문 1줄)을 보고에 담아 논문 작성 에이전트에 넘긴다.
