# 명세서 001 — 실험 에이전트 — Z-score 증류 학생의 양자화 정확도·보정 측정

- 사용자 의도: 추천 주제로 실험해 논문에 쓸 수 있는 실제 숫자를 얻는다.
- 필요한 이유: `specs/000-HANDOFF.md`의 질문 1~3에 답한다.
- 입력: `experiments/ENV_NOTES.md`, `specs/PRIOR_WORK_CHECK.md`(함정), `experiments/baseline_lskd/`
- 승인 필요: 패키지 설치, CIFAR-100과 교사 체크포인트(`cifar_teachers.tar`, mdistiller 릴리스) 다운로드

## 1. 구현 방침
- 원본 저장소의 7개 파일을 고치지 않는다. `experiments/work/`에 **작은 학습 스크립트를 새로 쓰고**, 저장소의 모델 정의(`mdistiller/models/cifar`), 데이터 증강, `KD.py`의 `normalize`·`kd_loss`를 가져다 쓴다. 장치는 `mps` 또는 `cpu`를 고른다.
- 학습 설정은 `configs/cifar100/kd/resnet32x4_resnet8x4.yaml`과 `mdistiller/engine/trainer.py`를 읽고 똑같이 맞춘다: 배치 64, 240 epoch, SGD(lr 0.05, momentum 0.9, weight decay 0.0005), 150/180/210에서 lr 0.1배. 읽은 코드와 다른 점이 있으면 보고한다.
- seed를 고정한다(저장소에는 없음). 중단 후 이어 학습할 수 있게 epoch마다 저장한다.
- 데이터와 체크포인트는 `experiments/data/`, `experiments/ckpt/`에 둔다.

## 2. 학습할 모델 (교사: 사전 학습 ResNet32x4, 학생: ResNet8x4)
| 기호 | 방법 | 정답 손실 가중치 | 증류 가중치 | 온도 | 표준화 |
|---|---|---|---|---|---|
| M0 | 증류 없음 | 1.0 | 0 | - | - |
| M1 | 표준 KD | 0.1 | 0.9 | 4 | 끔 |
| M2 | Z-score KD | 0.1 | 9 | 2 | 켬 |
| M1' (보조) | 표준화만 끈 대조군 | 0.1 | 9 | 2 | 끔 |

- M1' 이유: M1과 M2는 가중치와 온도도 다르다. **표준화의 효과만** 분리하려면 M1'이 필요하다.
- M0~M2는 seed 3개(0, 1, 2). M1'은 seed 1개부터, 시간이 되면 3개.
- 온도 변화 분석(수행계획서 4번 항목): M2에서 base temperature 1, 3, 4 추가 (2는 이미 있음), seed 0.

## 3. 양자화
| 기호 | 내용 |
|---|---|
| FP32 | 양자화 없음 |
| PTQ-8, PTQ-4 | 학습 후 양자화. 학습 이미지 1024장으로 활성값 범위를 정함 |
| QAT-8, QAT-4 | FP32 학생에서 이어서 미세 학습. 손실은 그 학생을 만든 손실과 동일(M2는 Z-score KD, M1은 표준 KD, M0은 정답 손실) |
| QAT-CE (보조) | M2 학생을 정답 손실만으로 미세 학습 (증류의 효과 분리) |

- 새 라이브러리를 넣지 말고 **fake quantization**(32비트 연산 안에서 반올림만 흉내 내는 방식)을 직접 구현한다. 가중치는 채널별 대칭, 활성값은 텐서별 비대칭, QAT의 기울기는 straight-through estimator(반올림을 건너뛰어 기울기를 전달하는 방법)를 쓴다.
- 첫 층과 마지막 층은 8비트로 둔다. BatchNorm은 32비트로 둔다. 두 가지 모두 결과의 `notes`와 보고에 적는다.
- QAT 미세 학습 길이와 학습률은 시험 후 정해 **모든 방법에 같게** 적용한다 (시작안: 30 epoch, lr 0.005, 코사인 감소).
- 자가 점검 코드(`assert`)를 남긴다: 양자화 값의 가짓수 ≤ 2^비트, 8비트 오차 < 4비트 오차.

## 4. 지표
- test 정확도(top-1): 10,000장 전체. 마지막 epoch 값이 기본, 최고값도 기록.
- 테스트 10,000장을 고정 seed 0으로 **보정용 5,000 / 평가용 5,000**으로 나눈다. 인덱스를 파일로 저장한다.
- 평가용 5,000에서: ECE(15개 등간격 구간), NLL(정답에 대한 음의 로그 확률), 평균 확신도, 정확도, 구간별(신뢰도 곡선용) 값.
- 온도 보정: 보정용 5,000에서 NLL이 최소인 온도 T 하나를 찾고, 평가용에서 ECE·NLL을 다시 잰다.
- 파라미터 수, 이론적 모델 크기(KB, 계산식을 기록). **추론 속도는 재지도 주장하지도 않는다** (fake quantization이므로).
- 학생 로짓의 표준편차 평균(로짓 크기 가설 확인용). 교사 값도 한 번 잰다.
- ECE 계산 함수는 손으로 계산한 작은 예제로 `assert` 점검한다.

## 5. 실행 순서
1. 환경 준비 (승인된 것만). 필요한 패키지는 import 오류로 확인해 목록을 보고한다.
2. 교사 체크포인트를 불러와 test 정확도를 잰다. 불러오기가 맞는지 확인하는 용도다.
3. M2를 2 epoch 시험 → **점검 1**: epoch당 시간, 전체 예상 시간 보고 후 멈춘다.
   - 전체 epoch 수 = 학생 학습(실행 수 × 240) + QAT(실행 수 × 30)
   - 너무 길면 선택지를 제시한다: (a) 외부 GPU, (b) 모든 방법의 epoch와 감소 시점을 같은 비율로 단축, (c) seed 수 축소. 임의로 정하지 않는다.
4. M2 seed 0 전체 학습 → **점검 2**: 저장소 로그의 마지막 값 76.28과 비교.
5. M0, M1, M2 나머지 → FP32 지표 → **점검 3**: ECE와 로짓 표준편차 비교 보고 후 멈춘다.
6. PTQ → QAT → 온도 보정 → 보조 실험(M1', QAT-CE, 온도 변화).

## 6. 산출물
- `experiments/work/` 코드, `experiments/runs/<run_id>/{config.yaml, env.txt, train.log, results.json, logits_test.npz}`
- `run_id` 형식: `<M0|M1|M1p|M2>_t<온도>_<fp32|ptq8|ptq4|qat8|qat4|qatce8|qatce4>_s<seed>`
- `results.json` 키: `run_id, method, base_temp, ce_weight, kd_weight, logit_stand, teacher, student, quant, bits, seed, epochs_completed, top1_last, top1_best, ece, nll, mean_conf, acc_eval, temp_scale_T, ece_ts, nll_ts, logit_std, params, size_kb, bins, bins_ts, notes`
  - `bins`, `bins_ts`: `[{"conf":…, "acc":…, "count":…}, …]` 15개. 없는 값은 `null`.
- `experiments/runs/summary.csv`: 방법×양자화별 평균, 표준편차, seed 수

## 완료 기준
- 표의 필수 실행(M0, M1, M2 × FP32/PTQ/QAT × 8·4비트)에 `results.json`이 있고, `summary.csv`가 그것에서 스크립트로 다시 만들어진다.
- 빠진 실행은 이유와 함께 목록으로 보고한다.

## 위험·모르는 것
- M1(MPS)의 학습 시간, torch 2.8에서 저장소 코드의 호환성은 실행 전에는 모른다.
- 8비트에서는 방법 간 차이가 작을 수 있다. 4비트 PTQ는 정확도가 크게 무너질 수 있고, 그 경우의 ECE는 해석에 주의한다.
