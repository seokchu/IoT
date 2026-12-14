> **폐기 (2026-12-14):** 이 명세서는 `EXPERIMENT_GUIDE.md`로 대체되었다. 특히 아래의 (나) 재사용 모드는 삭제된 개념이므로 실행하지 않는다.

# 명세서 001 — 실험 에이전트 — Z-score 증류 학생의 양자화·확신도·전송 판단 측정

(2026-11-27 개정, 승인 전. 이전판: `specs/_old_2026-11-26/`)

- 사용자 의도: `specs/RESEARCH_DESIGN.md`의 가설 H1~H5를 판정할 실제 숫자를 얻는다.
- 입력: `specs/RESEARCH_DESIGN.md`, `experiments/ENV_NOTES.md`, `specs/PRIOR_WORK_CHECK.md`(함정), `experiments/baseline_lskd/`
- 승인 필요: 패키지 설치, CIFAR-100과 교사 체크포인트(`cifar_teachers.tar`, mdistiller 릴리스) 다운로드

## 1. 구현 방침
- 원본 저장소 파일을 고치지 않는다. `experiments/work/`에 학습 스크립트와 분석 스크립트(`analyze.py`)를 새로 쓰고, 저장소의 모델 정의(`mdistiller/models/cifar`), 데이터 증강, `KD.py`의 `normalize`·`kd_loss`를 가져다 쓴다. 장치는 `cuda`, `mps`, `cpu` 중 있는 것.
- 학습 설정은 `configs/cifar100/kd/resnet32x4_resnet8x4.yaml`과 `mdistiller/engine/trainer.py`를 읽고 똑같이 맞춘다: 배치 64, 240 epoch, SGD(lr 0.05, momentum 0.9, weight decay 0.0005), 150/180/210에서 lr 0.1배. 다른 점이 있으면 보고한다.
- seed를 고정한다. epoch마다 저장해 이어 학습할 수 있게 한다.
- 데이터는 `experiments/data/`, 체크포인트는 `experiments/ckpt/`.
- 비교하는 실행은 같은 장비와 같은 코드로 돌린다.

## 2. 학습할 모델 (교사: 사전 학습 ResNet32x4, 학생: ResNet8x4, 모두 seed 0, 1, 2)
| 기호 | 방법 | 정답 손실 가중치 | 증류 가중치 | 온도 | 표준화 |
|---|---|---|---|---|---|
| M0 | 증류 없음 | 1.0 | 0 | - | - |
| M1 | 표준 KD | 0.1 | 0.9 | 4 | 끔 |
| M2 | Z-score KD | 0.1 | 9 | 2 | 켬 |
| M1' | 표준화만 끈 대조군 | 0.1 | 9 | 2 | 끔 |

- 정답 손실 가중치 조절(H2): M2에서 0.5, 1.0 추가. 증류 가중치 9와 온도 2는 고정.
- 온도 변화: M2에서 base temperature 1, 3, 4 추가.
- 위 두 추가 실행은 FP32와 PTQ만 평가한다.
- 학생 학습은 27회(6,480 epoch)다.

## 3. 양자화
- 비트 구성: `w8a8`, `w4a8`(주 4비트 설정), `w4a4`(한계 시험). w는 가중치, a는 활성값.
- PTQ: 학습 이미지 1024장으로 활성값 범위를 정한다.
- QAT: FP32 학생에서 이어 미세 학습. 손실은 그 학생을 만든 손실과 같다. M0, M1, M1', M2의 세 비트 구성 (36회).
- QAT-CE: M2를 정답 손실만으로 미세 학습 (9회).
- QAT 길이와 학습률은 seed 0의 보정용 분할로만 정해 모든 방법에 같게 적용한다 (시작안: 30 epoch, lr 0.005, 코사인 감소). 평가용 분할을 보고 바꾸지 않는다.
- 새 라이브러리 없이 fake quantization을 직접 구현한다. 가중치는 채널별 대칭, 활성값은 텐서별 비대칭, 기울기는 straight-through estimator.
- 첫 층과 마지막 층은 8비트, 출력 로짓도 8비트, BatchNorm은 32비트. `notes`에 적는다.
- 자가 점검: 양자화 값의 가짓수 ≤ 2^비트, 8비트 오차 < 4비트 오차.

## 4. 분석 (`analyze.py`, 저장한 로짓만 사용)
- 각 실행과 교사의 test 로짓 10,000개를 `logits_test.npz`로 저장한다.
- 고정 seed 0으로 **보정용 5,000 / 평가용 5,000**으로 나누고 인덱스를 저장한다. 모든 설정값(온도, p, 임계값)은 보정용에서 정하고 모든 보고값은 평가용에서 잰다. 예외: top-1 정확도는 10,000장 전체.

### 4.1 판독 방식
| 이름 | 확신도 |
|---|---|
| `msp` | softmax(z)의 최댓값 |
| `msp_ts` | softmax(z/T)의 최댓값, T는 NLL 최소 |
| `std` | softmax(Z(z)/τ)의 최댓값, τ는 NLL 최소 |
| `mlpn` | MaxLogit-pNorm. 중심화 후 p-노름 정규화한 로짓의 최댓값. 정의는 arXiv:2305.15508 식 (9) 주변을 확인해 구현, p는 보정용에서 선택 |

### 4.2 지표
- 보정: ECE(15개 등간격 구간), NLL, 평균 확신도, 구간별 값. 확률인 `msp`, `msp_ts`, `std`만.
- 정답 구분력: AUROC(맞은 예측과 틀린 예측을 확신도로 가르는 정도), AURC(확신 높은 순으로 받아들일 때 오류율 곡선의 면적). 네 방식 모두.
- 로짓 표준편차 평균 (교사 포함).
- 양자화 실행: 짝이 되는 FP32(같은 방법·seed)와 샘플마다 `z_q ≈ a·z_fp + b`를 최소제곱으로 맞춰 R², a, b, 남은 오차를 기록.
- 확신도 값이 겹치는 비율(동점 비율).
- 파라미터 수, 이론적 모델 크기(KB), 연산량(MACs, 곱셈-덧셈 횟수). 계산식을 기록. **추론 속도는 재지도 주장하지도 않는다.**

### 4.3 전송 판단 (서버 모델 = 교사)
- 확신도 `s < τ`이면 서버로 보낸다.
- 전송 비율 `r = mean[s < τ]`, 시스템 정확도 `A = mean[s ≥ τ ? 학생 정답 여부 : 교사 정답 여부]`.
- 목표 전송 비율 r* = 0.1, 0.2, 0.3.
- (가) 재설정: 평가 대상 모델의 보정용에서 r*가 되는 τ를 다시 잡는다.
- (나) 재사용: 같은 방법·seed의 FP32 모델에서 정한 τ와 판독 설정(T, τ, p)을 그대로 쓴다. 편차 `r − r*`와 `A`를 함께 기록한다.

### 4.4 자가 점검 (`assert`)
- ECE, AUROC, AURC를 손으로 계산한 작은 예제와 대조.
- `std`, `mlpn` 판독이 `a·z+b`(a>0)에 대해 변하지 않음.
- FP32 모델에 (나)를 적용하면 (가)와 결과가 같음.

## 5. 실행 순서
1. 환경 준비 (승인된 것만).
2. 교사 체크포인트를 불러와 test 정확도 확인, 교사 로짓 저장.
3. M2 2 epoch 시험 → **점검 1**: epoch당 시간과 전체 예상 시간 보고 후 멈춘다. 전체는 학생 6,480 + QAT 1,350 = 7,830 epoch. 길어도 구성을 임의로 줄이지 않는다. 장비(팀원 GPU 서버 등)를 사용자에게 묻는다.
4. M2 seed 0 전체 학습 → **점검 2**: 저장소 로그의 마지막 값 76.28과 비교. 1%p 넘게 차이 나면 원인을 찾기 전에 다음으로 가지 않는다.
5. M0~M2, M1', 정답 손실 가중치 조절 → FP32 분석 → **점검 3**: H1, H2 결과 보고 후 멈춘다.
6. PTQ → QAT → QAT-CE → 온도 변화 → 전체 분석.

## 6. 산출물
- `experiments/work/` 코드
- `experiments/runs/<run_id>/{config.yaml, env.txt, train.log, results.json, logits_test.npz}`, `experiments/runs/teacher/`
- `run_id`: `<M0|M1|M1p|M2>_t<온도>_ce<가중치>_<fp32|ptq|qat|qatce>_<fp|w8a8|w4a8|w4a4>_s<seed>`
- `results.json` 키: `run_id, method, base_temp, ce_weight, kd_weight, logit_stand, teacher, student, quant, bits, seed, epochs_completed, top1_last, top1_best, logit_std, params, size_kb, macs, readouts, offload, affine_fit, tie_frac, notes`
  - `readouts.<이름>`: `{param, ece, nll, mean_conf, auroc, aurc, bins}`
  - `offload`: `[{readout, r_target, mode: "refit"|"reuse", threshold, ratio, acc_system}]`
  - 없는 값은 `null`.
- `experiments/runs/summary.csv`: 방법×양자화×판독 방식별 평균, 표준편차, seed 수. 스크립트로 다시 만들 수 있어야 한다.

## 완료 기준
- 2~3절의 모든 실행에 `results.json`이 있다. 빠진 실행은 이유와 함께 보고한다.
- H1~H5를 `RESEARCH_DESIGN.md`의 판정 기준대로 "지지 / 뚜렷하지 않음 / 반대"로 보고한다.

## 위험·모르는 것
- 학습 시간, torch 2.8에서 저장소 코드의 호환성은 실행 전에는 모른다.
- 8비트에서는 차이가 작을 수 있다. 4비트 PTQ는 정확도가 크게 무너질 수 있고, 그 경우의 보정·전송 값은 해석에 주의한다.
- 보정용 분할을 test에서 떼어 쓴다. 논문에 밝힌다.
