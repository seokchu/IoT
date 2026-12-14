# 실험 지침서 (논문 초안 v2 대응, 2026-12-14)

> **실험 범위와 실행 순서는 `specs/EXPERIMENT_GUIDE_LITE.md`(경량판)를 따른다.** 이 문서는 구현과 분석의 정의(2, 4~9절)를 위해 남겨 둔다.

이 문서는 실험 담당 팀원이 **이 문서와 논문 초안 v2만 보고** 실험을 돌리고, 결과를 논문의 표·그림·본문 숫자에 그대로 넣을 수 있도록 쓴 것이다.

- 논문 초안: `[사물인터넷]_Project2_보고서_초안_v2_오전반_8팀(밭밭특공대).hwpx` (표지 포함), `paper/build/draft_ikeee_v2.hwpx` (표지 없음)
- 초안의 모든 결과 숫자는 **예상값**이다. 출처는 `paper/build/expected_values.py`이고, 실험은 아직 한 번도 돌지 않았다.
- 이 문서가 `specs/001-experiment-runner.md`(11-27판)를 대체한다. 두 문서가 다르면 이 문서를 따른다.

## 0. 꼭 지킬 규칙

1. **논문에 들어가는 숫자의 출처는 `experiments/runs/<run_id>/results.json` 하나뿐이다.** 손으로 옮겨 적지 않는다. 10절의 스크립트 경로로만 반영한다.
2. **원하는 결과가 나올 때까지 설정을 바꾸지 않는다.** 설정은 3절과 4절에 고정되어 있다. 바꿔야 하면 바꾼 이유와 함께 보고한다.
3. **원본을 고치지 않는다.** `experiments/baseline_lskd/`는 그대로 두고 `experiments/work/`에 복사해서 고친다.
4. **외부 다운로드(CIFAR-100, 교사 체크포인트)와 패키지 설치는 장현석의 승인 후에** 한다.
5. **평가용 데이터를 보고 설정값을 고르지 않는다.** 온도, τ, p, 임계값은 모두 보정용 5,000장에서만 정한다(5절).
6. **보고하는 정확도는 마지막 epoch(240)의 값이다.** 저장소가 기록하는 `best_acc`는 시험 데이터로 고른 값이므로 논문에 쓰지 않는다.

## 1. 연구 질문과 가설

**연구 질문:** 교사가 학생 로짓의 크기를 정해 주지 않을 때(Z-score KD), 학생이 스스로 정한 확신도를 신뢰할 수 있는가? 그 신뢰는 양자화 뒤에도 유지되는가?

| 가설 | 내용 | 검증에 쓰는 실행 | 논문 위치 |
|---|---|---|---|
| H1 | 32비트에서 Z-KD 학생의 G(평균 확신도 − 정확도)와 ECE는 KD 학생, KD w/o std. 학생과 다르다. 방향은 가정하지 않는다 | M1, M1p, M2 (FP32) | Ⅳ-3, 표 4, 그림 2 |
| H2 | Z-KD에서 정답 손실 가중치 α를 키우면 로짓 표준편차와 평균 확신도가 함께 커진다 | M2, α=0.1/0.5/1.0 (FP32) | Ⅳ-4, 그림 3 |
| H3 | 양자화는 G를 바꾸며, 비트가 낮을수록 변화가 크다 | M0~M2 × PTQ/QAT × 3비트 | Ⅳ-5, 표 6, 그림 4 |
| H4 (탐색) | 양자화에 따른 로짓 변화의 상당 부분은 샘플별 크기 a와 이동 b로 설명되고, 표준화 판독은 재보정 후 ECE가 온도 보정과 다르다 | M1, M2 QAT의 일차식 분해, 판독 4종 | Ⅳ-6, Ⅳ-7, 표 7, 표 8 |
| H5 (탐색) | Δ_ECE = ECE(MSP+TS) − ECE(Std.)는 Z-KD에서 KD보다 크다 | M1, M1p, M2 × FP32/w4a8/w4a4 (QAT) | Ⅳ-7, 표 8, 그림 5 |
| 기술 분석 | 전송 비율에 따른 시스템 정확도 (가설 없음) | 모든 FP32, QAT 실행 + 교사 | Ⅳ-8, 표 9, 그림 6 |

**판정 기준 (논문 Ⅲ-7과 같다):** seed 3개에서 차이의 방향이 모두 같고, 평균 차이가 seed 간 표준편차보다 크면 "지지", 아니면 "차이가 뚜렷하지 않음". "통계적으로 유의"라고 쓰지 않는다.

## 2. 환경 준비

| 항목 | 값 |
|---|---|
| 코드 | `experiments/baseline_lskd/` (logit-standardization-KD, 커밋 `eb569ac`)를 `experiments/work/`로 복사 |
| 필요 패키지 | `torch`, `torchvision`, `yacs`, `numpy`, `scipy`, `scikit-learn`. `wandb`는 끈다(`LOG.WANDB False`) |
| 장치 | CUDA GPU 권장. 저장소에 `.cuda`가 고정된 곳(`mdistiller/distillers/{loss,MLKD,CRD}.py`, `mdistiller/engine/{utils,trainer}.py`, `tools/{train,eval}.py`)은 work 복사본에서 장치 선택으로 고친다 |
| 데이터 | CIFAR-100. 저장소 기본 경로는 `experiments/work/data/` (`mdistiller/dataset/cifar100.py`의 `get_data_folder`) |
| 교사 체크포인트 | `cifar_teachers.tar` (mdistiller 릴리스 `checkpoints`)를 work 폴더의 `download_ckpts/`에 풀어 `download_ckpts/cifar_teachers/resnet32x4_vanilla/ckpt_epoch_240.pth`가 되게 한다 |
| seed | 저장소에는 seed 고정이 없다. work 복사본의 `tools/train.py`에 `--seed` 인자를 추가하고 `random`, `numpy`, `torch`(CUDA 포함)의 seed를 모두 정한다. seed는 0, 1, 2 |

환경 정보(`python -V`, `pip freeze`, GPU 이름, CUDA 버전)를 실행마다 `env.txt`로 저장한다.

## 3. 32비트 학습 (모두 교사 ResNet32x4 → 학생 ResNet8x4)

공통 설정은 `configs/cifar100/kd/resnet32x4_resnet8x4.yaml`을 따른다: 배치 64, 240 epoch, SGD(lr 0.05, momentum 0.9, weight decay 5e-4), 150/180/210 epoch에서 lr ×0.1. 논문 표 2와 같다.

**주의: 이 저장소는 기본값이 바뀌어 있다.** `CFG.KD.TEMPERATURE = 2`, `CFG.KD.LOSS.KD_WEIGHT = 9`, `CFG.KD.LOSS.CE_WEIGHT = 0.1`이다. 그래서 표준 KD(M1)는 온도와 가중치를 **반드시 명시**해야 한다.

| 기호 | 논문 이름 | α (CE) | β (KD) | 온도 | 표준화 | 명령 (work 폴더에서) |
|---|---|---|---|---|---|---|
| M0 | Scratch | 1.0 | 0 | - | - | `python tools/train.py --cfg configs/cifar100/vanilla.yaml --seed S LOG.WANDB False` |
| M1 | KD | 0.1 | 0.9 | 4 | 끔 | `python tools/train.py --cfg configs/cifar100/kd/resnet32x4_resnet8x4.yaml --seed S KD.TEMPERATURE 4 KD.LOSS.CE_WEIGHT 0.1 KD.LOSS.KD_WEIGHT 0.9 LOG.WANDB False` |
| M1p | KD w/o std. | 0.1 | 9 | 2 | 끔 | `python tools/train.py --cfg configs/cifar100/kd/resnet32x4_resnet8x4.yaml --seed S KD.TEMPERATURE 2 KD.LOSS.CE_WEIGHT 0.1 KD.LOSS.KD_WEIGHT 9 LOG.WANDB False` |
| M2 | Z-KD | 0.1 | 9 | τ=2 | 켬 | `python tools/train.py --cfg configs/cifar100/kd/resnet32x4_resnet8x4.yaml --seed S --logit-stand --base-temp 2 --kd-weight 9 KD.LOSS.CE_WEIGHT 0.1 LOG.WANDB False` |

- **α 조절 (H2):** M2 명령에서 `KD.LOSS.CE_WEIGHT`만 0.5, 1.0으로 바꾼다. 증류 가중치 9와 τ=2는 고정한다.
- **온도 조절 (표 5):** M2 명령에서 `--base-temp`만 1, 3, 4로 바꾼다.
- 조절 실행은 FP32만 평가한다(양자화하지 않는다).
- 실행 수: (M0, M1, M1p, M2) 4개 + α 2개 + 온도 3개 = 9설정 × seed 3 = **27회, 6,480 epoch**.
- 매 epoch 체크포인트를 저장해 이어서 학습할 수 있게 한다. 학습 로그는 `train.log`로 저장한다.

**확인할 것:** 각 설정에서 저장소가 실제로 쓴 `ce_loss_weight`, `kd_loss_weight`, `temperature`, `logit_stand` 값을 첫 epoch에 출력해서 `train.log`에 남긴다. M1에서 온도가 2로 찍히면 설정이 잘못된 것이다.

## 4. 양자화

### 4.1 구현 (새 라이브러리 없이 fake quantization을 직접 구현)
| 대상 | 방식 | 논문 식 |
|---|---|---|
| 가중치 | 출력 채널별 대칭. s_c = max\|w_c\| / (2^(b−1)−1) | 식 (13), (14) |
| 활성값 | 모든 Conv2d·Linear 층의 **입력**을 텐서별 비대칭으로. s = (x_max − x_min)/(2^b − 1), 영점 p = round(−x_min/s) | 식 (11), (12) |
| 첫 Conv 층, 마지막 FC 층 | 가중치와 입력 활성값 모두 8비트 고정 | Ⅲ-4 |
| 출력 로짓 | FC 출력에 8비트 텐서별 비대칭 fake quantization | Ⅲ-4 |
| BatchNorm | 접지 않고(fold하지 않고) 32비트로 둔다 | Ⅲ-4 |
| 기울기 | straight-through estimator: 범위 [x_min, x_max] 안에서는 1, 밖에서는 0 | 식 (15) |

비트 구성: `w8a8`, `w4a8`(주 4비트 설정), `w4a4`(한계 시험). 첫·마지막 층과 로짓은 모든 구성에서 8비트이다.

### 4.2 PTQ
- 대상: M0, M1, M1p, M2의 FP32 체크포인트 × 3비트 × seed 3 = 36회 (학습 없음).
- 활성값 범위: 학습 영상에서 `numpy.random.default_rng(0).choice(50000, 1024, replace=False)`로 고른 1,024장을 **시험용 전처리(증강 없음)**로 통과시켜 층별 최솟값·최댓값을 기록한다.

### 4.3 QAT
- 대상: M0, M1, M1p, M2 × 3비트 × seed 3 = 36회. 시작점은 같은 방법·seed의 FP32 체크포인트이다.
- 손실: 그 FP32 학생을 만든 손실을 그대로 쓴다(M0는 CE, M1은 T=4 KD, M1p는 T=2 표준화 없는 KD, M2는 Z-score KD).
- 설정(고정, 조정하지 않음): 30 epoch, SGD(lr 0.005, momentum 0.9, weight decay 5e-4), 코사인 감소, 배치 64, 학습용 데이터 증강은 FP32와 같다.
- 활성값 범위: PTQ 범위로 시작하고, 학습 중에는 배치 최솟값·최댓값의 지수 이동 평균(momentum 0.9)으로 갱신하며, 평가 때는 고정한다.
- **QAT-CE:** M2 체크포인트를 정답 손실만으로(α=1, β=0) 같은 설정에서 미세 학습한다. 3비트 × seed 3 = 9회.
- QAT 합계: 45회, 1,350 epoch.

### 4.4 자가 점검 (`assert`로 남긴다)
- 양자화된 가중치의 서로 다른 값 개수 ≤ 2^b (채널별).
- 같은 모델에서 8비트 로짓 오차(32비트 대비) < 4비트 로짓 오차.
- w8a8 PTQ 정확도가 FP32보다 1%p 넘게 떨어지면 구현을 의심하고 멈춘다.

## 5. 로짓 저장과 데이터 분할

- 모든 실행(FP32, PTQ, QAT, QAT-CE)과 **교사**에 대해 시험 영상 10,000장의 로짓을 `logits_test.npz`(키: `logits` float32 [10000, 100], `labels` int64 [10000])로 저장한다. 분석은 저장한 로짓으로만 한다.
- 분할은 한 번만 만들어 모든 실행에 같이 쓴다: `perm = numpy.random.default_rng(0).permutation(10000)`, `cal = perm[:5000]`(보정용), `eval = perm[5000:]`(평가용). `experiments/runs/split.npz`에 저장한다.
- **top-1 정확도만 10,000장 전체**에서 잰다. 나머지 지표(확신도, G, ECE, AUROC, 로짓 표준편차, 일차식 분해, 전송)는 모두 평가용 5,000장에서 잰다.

## 6. 분석 정의 (`experiments/work/analyze.py`)

아래 정의는 논문 식 번호와 일치한다. 확신도 c는 판독 방식에 따라 계산한다.

### 6.1 판독 방식 (논문 Ⅲ-5)
| 이름 (results 키) | 논문 표기 | 확신도 | 매개변수 결정 (보정용 5,000장) |
|---|---|---|---|
| `msp` | MSP | max softmax(z) | 없음 |
| `msp_ts` | MSP+TS | max softmax(z/T) | T* = argmin NLL. log T ∈ [−7, 5]에서 `scipy.optimize.minimize_scalar(method="bounded")` |
| `std` | Std. | max softmax(Z(z)/τ), Z(z) = (z − mean)/std, std는 C−1로 나눈 값(저장소 `normalize`와 같음) | τ* = argmin NLL, 같은 탐색 범위 |
| `mlpn` | pNorm | max_k (z_k − μ)/‖z − μ1‖_p | p ∈ {1, 2, …, 10} 중 AURC 최소 (Cattelan & Silva의 기준). 확률이 아니므로 ECE는 `null` |

- Z-KD는 로짓이 매우 작을 수 있어 T*와 τ*가 1보다 훨씬 작을 수 있다. 탐색 범위 경계에 걸리면 `notes`에 적는다.
- **양자화 모델도 자기 보정용 데이터에서 매개변수를 다시 정한다.** 32비트에서 정한 값을 재사용하지 않는다(논문 v2에서 삭제된 개념).

### 6.2 지표
| 지표 | 정의 | 논문 |
|---|---|---|
| `top1_last` | 마지막 epoch, 10,000장 정확도(%) | 표 4, 6 |
| `acc_eval` | 평가용 5,000장 정확도(%) | G 계산용 |
| `mean_conf` | 평가용 평균 확신도(%) | 표 4, 5 |
| `gap` (G) | `mean_conf − acc_eval` (%p). 양수=과신, 음수=과소 확신 | 식 (25), 표 4, 그림 2(d), 그림 4 |
| `ece` | 15개 등간격 구간 [0,1], 마지막 구간은 1을 포함. Σ (\|B_m\|/N)·\|a_m − c_m\| (%) | 식 (27) |
| `bins10` | 신뢰도 곡선용 10개 등간격 구간의 (표본 비율, 평균 확신도, 정확도) | 그림 2(a)~(c) |
| `nll` | 평균 음의 로그 가능도 | 매개변수 결정용 |
| `auroc` | `sklearn.metrics.roc_auc_score(correct, c)` (%) | 식 (28) |
| `aurc` | 확신도 높은 순으로 받아들일 때 위험-포함률 곡선의 면적 | pNorm의 p 선택용 |
| `logit_std` | 샘플별 로짓 표준편차(C−1로 나눔)의 평균 | 표 4, 그림 3 |
| `tie_frac` | 평가용 확신도 값 중 다른 샘플과 정확히 같은 값의 비율 | 점검용 |
| `frac_below_0.5` | Z-KD MSP에서 확신도 < 0.5인 평가용 표본 비율 | Ⅳ-8 본문 |

### 6.3 일차식 분해 (양자화 실행만, H4)
- 같은 방법·seed의 FP32 로짓 z와 양자화 로짓 z_q를 평가용 샘플 i마다 최소제곱으로 맞춘다: (a_i, b_i) = argmin ‖z_q,i − a z_i − b1‖² (식 (29)).
- `mean_a`, `std_a`: 평가용 샘플에 대한 a_i의 평균과 표준편차.
- `r2` = 1 − Σ_i ‖z_q,i − a_i z_i − b_i 1‖² / Σ_i ‖z_q,i − mean(z_q,i)1‖².
- `eta` (%) = 100 × (1 − Σ_i ‖z_q,i − a_i z_i − b_i 1‖² / Σ_i ‖z_q,i − z_i‖²) (식 (30)).

### 6.4 전송 판단 (논문 Ⅲ-6, 서버 = 교사)
- 판독은 `msp`. 임계값은 **평가 대상 모델 자신의** 보정용 확신도에서 정한다: r ∈ {0.00, 0.01, …, 1.00}마다 `t = numpy.quantile(c_cal, r)`.
- 평가용에서 `offload = c_eval < t`, 실제 비율 `ratio = mean(offload)`, 시스템 정확도 `A = mean(where(offload, teacher_correct, student_correct))` (%).
- 교사의 정답 여부는 교사 `logits_test.npz`의 같은 평가용 샘플에서 계산한다.
- r = 0.1, 0.2, 0.3의 값을 따로 기록한다.

## 7. results.json 형식

실행 폴더: `experiments/runs/<run_id>/{config.yaml, env.txt, train.log, results.json, logits_test.npz}`, 교사는 `experiments/runs/teacher/`.

`run_id` = `<M0|M1|M1p|M2>_t<온도>_ce<α>_<fp32|ptq|qat|qatce>_<fp|w8a8|w4a8|w4a4>_s<seed>` (예: `M2_t2_ce0.1_qat_w4a8_s1`).

```json
{
  "run_id": "...", "method": "M2", "base_temp": 2, "ce_weight": 0.1, "kd_weight": 9, "logit_stand": true,
  "teacher": "resnet32x4", "student": "resnet8x4", "quant": "qat", "bits": "w4a8", "seed": 1,
  "epochs_completed": 30, "top1_last": 75.5, "acc_eval": 75.4, "logit_std": 0.19,
  "params": 1233540, "size_kb": 625.0, "macs": 177071104,
  "readouts": {
    "msp":    {"param": null, "ece": 70.5, "nll": 3.9, "mean_conf": 5.0, "gap": -70.4, "auroc": 85.9, "aurc": 0.08, "bins10": [[0.95, 0.046, 0.744], "..."]},
    "msp_ts": {"param": {"T": 0.031}, "...": "..."},
    "std":    {"param": {"tau": 0.27}, "...": "..."},
    "mlpn":   {"param": {"p": 2}, "ece": null, "nll": null, "mean_conf": null, "gap": null, "auroc": 86.3, "aurc": 0.07}
  },
  "affine_fit": {"mean_a": 1.18, "std_a": 0.15, "r2": 0.958, "eta": 57.0},
  "offload_curve": [{"r": 0.0, "threshold": 0.0, "ratio": 0.0, "acc_system": 75.4}, "..."],
  "tie_frac": 0.0, "frac_below_0.5": 1.0, "notes": ""
}
```
- 단위: 정확도, 확신도, ECE, AUROC, G, 시스템 정확도는 %(또는 %p). 없는 값은 `null`.
- `affine_fit`은 양자화 실행에만, `bins10`은 `msp`, `msp_ts`, `std`에만 있다.

## 8. 집계

`experiments/work/summarize.py`가 모든 `results.json`을 읽어 `experiments/runs/summary.csv`(방법 × 양자화 × 비트 × 판독별 평균, 표준편차(ddof=1), seed 수)를 다시 만든다. 손으로 고치지 않는다.

## 9. 논문에 반영하는 방법

1. `paper/build/measured_values.py`를 만든다. 이 모듈은 `summary.csv`(또는 `results.json`)를 읽어 **`expected_values.py`와 같은 이름**을 제공해야 한다. 모든 값은 seed 3개의 평균이다.

| 이름 | 형식 | 출처 (run, 키) |
|---|---|---|
| `METHODS`, `BITS`, `READOUT_BITS`, `R_GRID`, `R_STAR` | `expected_values.py`와 같은 값 | 고정 |
| `MODEL` | 그대로 복사 (모델 정의에서 계산한 값) | `params`, `macs`, `size_kb`로 검산 |
| `TEACHER` | (top1, ece, mean_conf, auroc, logit_std) | teacher, `msp` |
| `FP32[m]` | 같은 5개 값 | M0/M1/M1p/M2 `_fp32_fp_`, `msp` |
| `READOUT_Q[(m, b)]` | {"MSP": (ece, auroc), "MSP+TS": …, "Std.": …, "pNorm": (None, auroc)}, b ∈ FP32/w4a8/w4a4 | M1/M1p/M2, FP32과 `_qat_` |
| `READOUT` | `READOUT_Q`의 FP32 부분 | 같음 |
| `QUANT[(m, mode, b)]` | (top1, ece, auroc), mode ∈ PTQ/QAT | `_ptq_`, `_qat_`, `msp` |
| `QAT_CE[b]` | (top1, auroc) | `M2_..._qatce_` |
| `CE_SWEEP[α]` | (logit_std, mean_conf, top1, ece), α ∈ 0.1/0.5/1.0 | M2 `ce<α>` FP32 |
| `TEMP_SWEEP[τ]` | (top1, mean_conf, ece), τ ∈ 1/2/3/4 | M2 `t<τ>` FP32 |
| `AFFINE[(m, b)]` | (mean_a, std_a, r2, eta), m ∈ KD/Z-KD | M1/M2 `_qat_`, `affine_fit` |
| `RELIABILITY[m]` | 10개의 (표본 비율, 평균 확신도, 정확도) | M1/M1p/M2 FP32, `msp.bins10` (seed 평균) |
| `gap_fp32(m)` | G (%p). m은 방법 이름 또는 "Teacher" | `msp.gap` |
| `gap_quant(m, mode, b)` | G (%p) | `msp.gap` |
| `advantage(m, b)` | ECE(MSP+TS) − ECE(Std.) (%p) | `msp_ts.ece − std.ece`, seed별로 뺀 뒤 평균 |
| `seed_sd(kind, *key)` | 그림 오차 막대용 seed 표준편차. kind: `gap`(m, mode, b; FP32는 mode=None, b="FP32"), `std`/`conf`/`acc`(α), `adv`(m, b) | summary.csv |
| `offload_curve(m, bits="FP32", mode="QAT")` | (R_GRID, A(r) 배열 %) | `offload_curve.acc_system`, seed 평균 |
| `offload_at(m, bits, r, mode="QAT")` | A(r) (%) | 같음 |
| `check()` | 일관성 검사. 없으면 빈 함수 | - |

2. 그림과 hwpx를 다시 만든다:
```bash
cd "KCI Paper"
PAPER_VALUES=measured_values python3 figures/src/fig_results.py
cd paper/build
PAPER_VALUES=measured_values python3 build_ikeee_hwpx.py            # 표지 포함
PAPER_VALUES=measured_values python3 build_ikeee_hwpx.py --no-cover # 표지 없음
```
   - 이때 `build_ikeee_hwpx.py`의 `VERSION`을 올린다(예: `"v3"`). 이전 hwpx는 지우지 않는다.
3. 표 1~10의 숫자는 자동으로 바뀐다. **본문 문장 속 숫자와 가설 판정 문장은 자동으로 바뀌지 않는다.** 10절 표를 보고 `paper/build/content_ikeee.py`에서 직접 고친다.

## 10. 본문 숫자 대응표 (자동으로 바뀌지 않는 것)

"M2 FP32"는 `M2_t2_ce0.1_fp32_fp_s*`의 seed 평균을 뜻한다. 판독을 적지 않은 값은 `msp`이다.

| 위치 | 초안의 문장 (예상값) | 출처 |
|---|---|---|
| 초록(국·영), Ⅴ | Z-KD 정확도 76.6%, 표준 증류보다 3.3%p 높음 | M2 FP32 `top1_last`; M2 − M1 |
| 초록, Ⅴ | 평균 확신도 4.8% | M2 FP32 `mean_conf` |
| 초록, Ⅴ | α 0.1→1.0에서 평균 확신도 38.2% | M2 `ce1.0` FP32 `mean_conf` |
| 초록, Ⅴ | 4비트 가중치 학생의 ECE: 표준화 1.8%, 온도 보정 4.4% | M2 `qat_w4a8` `std.ece`, `msp_ts.ece` |
| 초록 | "샘플별 로짓 변화의 상당 부분은 크기와 이동" | M2 `qat_w4a8` `eta` (57%) |
| Ⅴ | AUROC 86.4% | M2 FP32 `auroc` |
| Ⅴ | PTQ w4a4에서 Z-KD의 G 변화 18.6%p | M2 `ptq_w4a4` `gap` − M2 FP32 `gap` |
| Ⅳ-1 | 파라미터 6.0배, MAC 6.1배, 4비트 크기 13% | `MODEL` (교사/학생 비, 학생 w4/fp32) |
| Ⅳ-3 | 76.6%, Scratch·KD·대조보다 4.1·3.3·2.4%p 높음 | `top1_last` 차이 |
| Ⅳ-3 | 평균 확신도 4.8%, G −71.8%p, ECE 71.8% | M2 FP32 |
| Ⅳ-3 | 표본의 96%가 확신도 0.1 미만, 그 구간 정확도 약 76% | M2 FP32 `bins10[0]` |
| Ⅳ-3 | KD G +1.8%p, 대조 G +6.4%p | M1, M1p FP32 `gap` |
| Ⅳ-3 | 로짓 표준편차 0.16, 대조 3.12, 교사 3.31, "약 20분의 1" | `logit_std` |
| Ⅳ-3 | AUROC 86.4%로 네 학생 중 최고 | M0~M2 FP32 `auroc` |
| Ⅳ-3 | "H1은 지지되며, 그 방향은 과소 확신이다" | 1절 판정 기준 |
| Ⅳ-4 | 로짓 표준편차 0.16/0.55/0.96, 평균 확신도 4.8/18.4/38.2% | `CE_SWEEP` |
| Ⅳ-4 | ECE 71.8→37.1%, 정확도 76.6→75.3% | `CE_SWEEP` |
| Ⅳ-4 | "H2는 지지된다", α=1.0에서도 교사(3.31)보다 작음 | 판정 기준, `TEACHER` |
| Ⅳ-4 | 정확도는 τ=2에서 최고, 최대 0.8%p 차이, 확신도 차이 0.5%p | `TEMP_SWEEP` (최댓값 − 최솟값) |
| Ⅳ-5 | w8a8 정확도 감소 0.4%p 이내 | 모든 방법·PTQ/QAT의 (FP32 − w8a8) 최댓값 |
| Ⅳ-5 | Z-KD w4a8: PTQ 6.5%p 감소, QAT 1.1%p 감소; w4a4 PTQ 18.0%p 감소 | M2 `QUANT` − FP32 |
| Ⅳ-5 | "Z-KD는 모든 구성에서 정확도 최고" | `QUANT` |
| Ⅳ-5 | PTQ w4a4의 G 변화: KD 8.0, 대조 10.3, Scratch 10.5, Z-KD 18.6%p | `gap_quant − gap_fp32` |
| Ⅳ-5 | QAT w4a4의 G 변화 1.4~4.0%p | 같음 (QAT, 최솟값~최댓값) |
| Ⅳ-5 | "H3은 지지된다" | 판정 기준 |
| Ⅳ-5 | Z-KD ECE 71.8%(FP32)→53.2%(w4a4 PTQ), 확신도 5% 안팎 | M2 `ece`, `mean_conf` |
| Ⅳ-5 | "AUROC는 모든 모델에서 비트가 낮을수록 감소" | `QUANT` |
| Ⅳ-5 | QAT-CE 74.4%(w4a8), 71.1%(w4a4) vs 증류 유지 75.5%, 73.0% | `QAT_CE`, M2 `QUANT` QAT |
| Ⅳ-6 | Z-KD w4a8: a 평균 1.18, 표준편차 0.15, η 57%; KD η 31%, KD a 표준편차 0.06 | `AFFINE` |
| Ⅳ-7 | Z-KD ECE: MSP 71.8, TS 3.6, Std 1.4 (FP32); 4.4·1.8 (w4a8); 6.1·2.6 (w4a4) | `READOUT_Q` |
| Ⅳ-7 | Z-KD 이득 2.2/2.6/3.5%p; KD와 대조 −1.8~−1.4%p | `advantage` |
| Ⅳ-7 | "H4와 H5는 지지된다", AUROC 차이 0.5%p 이내 | 판정 기준, `READOUT_Q` AUROC 최대차 |
| Ⅳ-8 | 교사 단독 79.4% | `TEACHER` top1 (평가용 기준이면 teacher `acc_eval`) |
| Ⅳ-8 | 최대 시스템 정확도 지점 40~56% | 각 방법 FP32 곡선의 argmax |
| Ⅳ-8 | Z-KD는 10%, KD는 약 23%에서 교사 단독 정확도 도달 | FP32 곡선이 교사 정확도 이상이 되는 첫 r |
| Ⅳ-8 | r*=20%: Z-KD 81.0/80.2/78.7% (FP32/w4a8/w4a4) | `offload_at` |
| Ⅳ-8 | r*=10, 30%: Z-KD 79.5, 81.7%; KD 76.8, 80.4% | `offload_at` FP32 |
| Ⅳ-8 | "확신도 0.5 미만 전송 시 거의 모든 입력 전송" | M2 FP32 `frac_below_0.5` |
| Ⅳ-9 | ECE 3.6→1.4%(32비트), 4.4→1.8%(w4a8); pNorm AUROC 차 0.1%p 이내; 정확도 3.3%p | `READOUT_Q`, `FP32` |

**가설이 지지되지 않으면 문장을 이렇게 바꾼다** (설정은 바꾸지 않는다):
- H1 방향이 과신이면: Ⅳ-3, 초록, Ⅴ의 "과소 확신"을 "과신"으로 바꾸고 그림 2(d) 해석을 고친다. 차이가 뚜렷하지 않으면 "Z-score 증류는 확신도를 크게 바꾸지 않았다"로 쓴다.
- H2가 아니면: "정답 손실이 로짓 크기를 정한다"는 Ⅲ-3의 수식 결론은 유지하되, Ⅳ-4와 Ⅴ에서 "실험에서는 확인되지 않았다"로 쓰고 가중치 감쇠 등 다른 요인을 한계에 적는다.
- H3이 아니면: "양자화는 G를 뚜렷하게 바꾸지 않았다"로 쓴다.
- H4·H5가 아니면: "온도 보정으로 충분하며 표준화 판독의 이점은 Z-score 증류와 무관하다"로 쓰고, 기여 셋째 문장(Ⅰ장)과 Ⅳ-9, Ⅴ의 지침을 고친다.

## 11. 실행 순서와 멈춤 지점

1. 환경 준비(승인된 것만) → 교사 로짓 저장. 교사 정확도가 79.42%(Sun et al. 표 2)와 0.5%p 넘게 다르면 멈추고 보고한다.
2. **점검 1:** M2 seed 0을 2 epoch 시험 실행하고 epoch당 시간, 전체 예상 시간(FP32 6,480 + QAT 1,350 = 7,830 epoch)을 보고한 뒤 멈춘다.
3. **점검 2:** M2 seed 0 전체 학습. `top1_last`를 저장소 로그(`logs/KD/kd,resnet32x4,resnet8x4,2,9.txt`, 마지막 76.28, best 76.66)와 비교한다. 1%p 넘게 다르면 원인을 찾기 전에 진행하지 않는다. 이때 M2의 `mean_conf`와 `gap`도 함께 보고한다(H1의 방향을 가장 먼저 알 수 있다).
4. **점검 3:** M0, M1, M1p, M2와 α·온도 조절의 FP32를 모두 마치고 H1, H2 판정을 보고한 뒤 멈춘다.
5. PTQ → QAT → QAT-CE → 전체 분석 → H3~H5와 전송 분석 보고.

**시간이 모자랄 때의 우선순위** (오늘 안에 모두 못 돌릴 가능성이 크다. 구성을 줄였으면 줄인 내용을 반드시 보고한다):
| 단계 | 실행 | 이것으로 판정 가능한 것 |
|---|---|---|
| A (필수) | M1, M1p, M2 FP32 seed 0; M2 α=0.5, 1.0 seed 0; 세 모델의 PTQ 3비트; M1, M2의 QAT w4a8 | H1, H2의 방향, H3(PTQ), H4·H5(w4a8) |
| B | A의 seed 1, 2 | 판정 기준(3 seed) 적용 |
| C | M0, 나머지 QAT, QAT-CE, 온도 조절 | 표 5, 표 6 전체, 표 9 |

A만 끝났으면 논문에 "seed 1개" "판정은 예비 결과"라고 적고, 판정 기준 문장(Ⅲ-7)을 그에 맞게 고친다.

## 12. 결과 보고 형식

```
## 결과 보고 (실험)
상태: 완료 | 일부 완료 | 결정 필요 | 실패
한 줄 요약:
산출물: <경로 목록>
근거: <실행한 명령, 로그 경로>
가설 판정: H1~H5 각각 지지 / 뚜렷하지 않음 / 반대 (seed 수 명시)
설정에서 달라진 점과 이유:
확인하지 못한 것 / 가정:
```
