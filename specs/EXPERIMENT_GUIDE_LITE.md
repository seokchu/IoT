# 실험 지침서 — 최소판 (2026-12-14, Paper Review 재사용)

이 문서는 RTX 5090 서버에서 **Paper Review 확장 실험을 최대한 그대로 다시 쓰고, 학습 없는 최소한의 분석만 더해** 논문 실험을 마무리하기 위한 지침이다. 실험 범위, 정의, 실행 순서는 모두 이 문서를 따른다. `specs/EXPERIMENT_GUIDE.md`(v2 지침서)는 참고용이며, 두 문서가 다르면 이 문서가 우선한다.

## 0. 원칙

1. **새로 학습하지 않는다.** Paper Review 때 학습한 학생 6개(2개 방법 × seed 42, 43, 44)만 쓴다. 이 범위에서 seed 3개를 모두 채울 수 있는 분석만 논문에 넣는다.
2. **Paper Review 노트북의 코드를 그대로 쓰고, 1절의 변경만 한다.** 원본 노트북은 고치지 않고 복사본(`확장실험_KCI.ipynb`)에서 작업한다. 결과는 새 폴더 `results_kci/`에 저장하고, 기존 `results/`, `results_ext/`는 읽기만 한다.
3. **논문 숫자의 출처는 `results.json`뿐이다.** 노트북 화면이나 CSV의 숫자를 손으로 옮기지 않는다(5절).
4. **Paper Review에서 이미 계산된 숫자는 논문에 쓰지 않는다.** 그 숫자는 `student_best`(시험 데이터로 고른 체크포인트) 기준이기 때문이다. 같은 코드를 `student_latest`(240 epoch 끝)로 다시 돌린 값만 쓴다.
5. 보정 온도, τ, 임계값은 모두 보정용 절반에서 정하고, 지표는 평가용 절반에서 잰다(3절). 정확도(top-1)만 10,000장 전체에서 잰다.

## 1. Paper Review에서 재사용하는 것

| 항목 | Paper Review 위치 | 이번에 하는 일 |
|---|---|---|
| 학생 6개 (M1p = 표준화 없는 KD, M2 = Z-score KD; T=τ=2, CE 0.1, KD 9; seed 42·43·44) | `results/cifar100_baselines/{baseline_KD_g1, zscore_KD}`, `results_ext/cifar100_baselines/{baseline_KD_s43, baseline_KD_s44, zscore_KD_s43, zscore_KD_s44}` | 각 폴더의 `student_latest`를 불러온다 |
| 교사 ResNet32x4 | `logit-standardization-KD/download_ckpts/...` | 그대로 |
| 데이터와 보정용 1,024장 | 확장실험 04번 셀 | 그대로 |
| 가중치 양자화 W8/W6/W4/W3 (채널별 대칭 fake quantization, 활성값 FP32) | 07번 셀 | 그대로 다시 실행 |
| INT8 정적 양자화 (PyTorch FX, x86, W8A8 실제 정수 연산, CPU) | 08번 셀 | 그대로 다시 실행 |
| 크기, CPU 지연 시간, 파라미터, MAC | 09번 셀 | 그대로 다시 실행 |
| 로짓·활성값 범위 분석 | 10번 셀 | 그대로 다시 실행 |
| fc만 FP32로 둔 INT8 | 08-1번 셀 | 그대로 다시 실행 |
| 온도 보정(TS) 재분석, 보정용·평가용 분할 | 11-1번 셀 | 2절 E3처럼 확장 |

이름 대응: Paper Review의 "Vanilla KD"가 논문의 **KD w/o std.(M1p, 대조군)**이고, "Z-score KD"가 **Z-KD(M2)**이다. 두 모델은 손실 가중치와 온도가 같고 표준화 여부만 다르다.

## 2. 복사본에서 바꿀 것 (E1~E5)

**E1. 체크포인트를 `student_latest`로 바꾼다.**
- 05번 셀 `load_student`의 `"student_best"`를 `"student_latest"`로 바꾼다.
- 06번 셀의 점검을 바꾼다. `worklog.txt`에서 **epoch 240의 `test_acc`**를 읽어 평가 결과와 0.05%p 이내인지 확인한다. 기존 `best_acc` 비교는 지운다.
- 점검: M2 seed 42의 top-1을 저장소 로그(마지막 epoch 76.28)와 비교한다. 1%p 넘게 다르면 멈추고 보고한다.
- 02번 셀에서 `EXT_DIR`를 `BASE_DIR / "results_kci"`로 바꾼다. 단, 1절의 체크포인트 경로(`RUNS`)는 원래 위치를 가리키게 고정한다.

**E2. 지표를 추가한다** (05번 셀 `compute_metrics`).
- `auroc`: `sklearn.metrics.roc_auc_score(correct, conf) × 100`. correct는 예측이 맞았는지(0/1), conf는 최대 softmax 확률이다.
- `gap` (G) = 평균 확신도 − 정확도 (%p). 양수는 과신, 음수는 과소 확신이다.

**E3. 판독 방식 비교를 모든 정밀도로 넓힌다** (11-1번 셀).
- 대상 정밀도: FP32, W8, W6, W4, W3, INT8 static. 기존 셀은 FP32와 INT8만 다룬다.
- 판독 방식 세 가지를 모두 같은 보정용·평가용 분할(기존 `perm`, seed 0, 5,000장씩)로 계산한다.
  - `msp`: softmax(z)의 최댓값.
  - `msp_ts`: softmax(z/T)의 최댓값. T는 보정용 절반에서 NLL이 최소인 값이다(기존 `fit_temperature`, 탐색 범위 0.001~10).
  - `std`: softmax(Z(z)/τ)의 최댓값. Z(z) = (z − 평균)/(표준편차 + 1e-7)이다(기존 `standardize`). τ도 `fit_temperature`와 같은 방법으로 보정용 절반에서 정한다. 기존의 τ=2 고정값(`ece_std_tau2`)은 참고로 남긴다.
- 판독마다 평가용 절반에서 `ece`(15구간), `mean_conf`, `gap`, `auroc`를 기록하고, 정한 T와 τ도 기록한다.
- T나 τ가 탐색 범위의 끝(0.001 또는 10)에 걸리면 `notes`에 적는다.

**E4. 전송 판단 분석을 추가한다** (새 셀, 학습 없음).
- 상황: 기기의 학생이 낸 확신도가 임계값보다 낮으면 그 입력을 교사가 있는 서버로 보낸다.
- 목표 전송 비율 r* ∈ {10%, 20%, 30%}. 판독 방식 `msp`, `msp_ts`, `std` 각각에 대해 계산한다.
- **임계값 재설정:** 평가 대상 모델 자신의 보정용 확신도에서 `t = numpy.quantile(c_cal, r*)`로 정한다. 평가용에서 실제 전송 비율과 시스템 정확도를 잰다.
  - 시스템 정확도 = mean(전송한 입력은 교사의 정답 여부, 나머지는 학생의 정답 여부) × 100.
- **임계값 재사용:** 같은 방법·seed의 FP32 모델에서 정한 T, τ, 임계값 t를 양자화 모델에 그대로 적용한다. 평가용에서 실제 전송 비율을 재고, 편차(실제 비율 − r*, %p)와 시스템 정확도를 기록한다.
- 교사의 정답 여부는 같은 평가용 샘플에서 계산한다.

**E5. 결과를 저장한다** (마지막 새 셀).
- (방법, seed, 정밀도)마다 `results_kci/runs/<run_id>/`에 두 파일을 쓴다.
  - `logits_test.npz`: 키 `logits`(float32 [10000, 100]), `labels`(int64 [10000]).
  - `results.json`: 3절의 키.
- 교사는 `results_kci/runs/teacher/`에 같은 형식으로 쓴다.
- `run_id` = `<M1p|M2>_t2_ce0.1_<quant>_<bits>_s<seed>`.
  - quant와 bits의 조합: `fp32_fp`, `ptq_w8`, `ptq_w6`, `ptq_w4`, `ptq_w3`(가중치만 양자화), `int8_w8a8`(FX 정적 양자화).
  - 예: `M2_t2_ce0.1_ptq_w4_s43`.
- 모든 `results.json`을 읽어 `results_kci/runs/summary.csv`(방법 × quant × bits × 판독별 평균, 표준편차(ddof=1), seed 수)를 만든다.
- 끝나면 `results_kci/` 폴더 전체를 `KCI Paper/experiments/runs/`로 옮긴다. 체크포인트는 옮기지 않는다.

## 3. results.json 키

```json
{
  "run_id": "M2_t2_ce0.1_ptq_w4_s43", "method": "M2", "base_temp": 2, "ce_weight": 0.1, "kd_weight": 9,
  "logit_stand": true, "quant": "ptq", "bits": "w4", "seed": 43, "checkpoint": "student_latest",
  "top1": 0.0, "top5": 0.0, "logit_std": 0.0,
  "readouts": {
    "msp":    {"param": null,         "ece": 0.0, "nll": 0.0, "mean_conf": 0.0, "gap": 0.0, "auroc": 0.0},
    "msp_ts": {"param": {"T": 0.0},   "ece": 0.0, "nll": 0.0, "mean_conf": 0.0, "gap": 0.0, "auroc": 0.0},
    "std":    {"param": {"tau": 0.0}, "ece": 0.0, "nll": 0.0, "mean_conf": 0.0, "gap": 0.0, "auroc": 0.0},
    "std_tau2": {"ece": 0.0}
  },
  "offload": {
    "msp":    {"0.1": {"recal_ratio": 0.0, "recal_acc": 0.0, "reuse_ratio": 0.0, "reuse_dev": 0.0, "reuse_acc": 0.0}, "0.2": {}, "0.3": {}},
    "msp_ts": {},
    "std":    {}
  },
  "efficiency": {"params": 0, "macs": 0, "size_mb": 0.0, "latency_1t_ms": null, "latency_4t_ms": null},
  "notes": ""
}
```

- 단위: 정확도, 확신도, ECE, AUROC, G, 전송 비율, 시스템 정확도는 %(또는 %p)다. 없는 값은 `null`이다.
- `top1`, `top5`는 10,000장 전체에서 잰다. 나머지는 평가용 5,000장에서 잰다.
- FP32 실행에서는 `offload`의 `reuse_*`가 `recal_*`와 같다.
- 지연 시간은 seed 42에서만 재므로 다른 seed는 `null`이다.
- 양자화 실행의 `notes`에는 "가중치만 양자화, 활성값 FP32" 또는 "FX 정적 INT8, CPU"를 적는다.

## 4. 가설과 판정

**연구 질문:** 교사가 학생 로짓의 크기를 정해 주지 않을 때(Z-score 증류), 학생이 스스로 정한 확신도를 신뢰할 수 있는가? 그 신뢰는 양자화 뒤에도 유지되는가?

| 가설 | 내용 | 쓰는 값 |
|---|---|---|
| H1 | 32비트에서 M2의 G와 ECE는 M1p와 다르다 (방향은 가정하지 않는다) | FP32 `msp`의 `gap`, `ece` |
| H2 | 같은 α에서 M2의 로짓 표준편차는 M1p보다 작다 | FP32 `logit_std` |
| H3 | 양자화는 G를 바꾸며, 비트가 낮을수록 변화가 크다 | `ptq_w8`~`ptq_w3`, `int8_w8a8`의 `gap` − FP32 `gap` |
| H4 | 표준화 판독(Std.)이 온도 보정(TS)보다 ECE를 줄이는 폭, 즉 ECE(TS) − ECE(Std.)는 M2에서 M1p보다 크다. 이 관계는 양자화 후에도 유지된다 | 모든 정밀도의 `msp_ts.ece − std.ece` (seed별로 뺀 뒤 평균) |
| 기술 분석 | FP32에서 정한 임계값을 양자화 모델에 재사용하면 전송 비율이 목표에서 얼마나 벗어나는가, 판독 방식에 따라 다른가 | `offload`의 `reuse_dev`, `recal_acc` |

- **판정 기준:** seed 3개에서 차이의 방향이 모두 같고, 평균 차이가 seed 간 표준편차보다 크면 "지지"다. 아니면 "차이가 뚜렷하지 않음"이다. "통계적으로 유의"라고 쓰지 않는다.
- **H2의 메커니즘:** "로짓 크기를 키우는 기울기는 정답 손실에서만 나오고, 그 세기는 α에 비례한다"는 부분은 논문 식 (10)의 유도로만 제시한다. α를 바꾼 실험은 하지 않으므로 한계 절에 추후 과제로 적는다.

## 5. 실행 순서

1. `확장실험.ipynb`를 `확장실험_KCI.ipynb`로 복사한다. 2절의 E1~E5를 적용한다.
2. 새 커널에서 01, 02, 04, 05, 06번 셀을 실행한다. 03번(학습) 셀은 **실행하지 않는다.**
3. 06번 점검(E1)을 통과하지 못하면 멈추고 보고한다. 교사 top-1이 79.42%와 0.5%p 넘게 다를 때도 멈춘다.
4. 07, 08, 09, 10, 08-1, 11-1(E3) 셀과 E4, E5 셀을 차례로 실행한다.
5. 08번 점검: INT8 정확도가 FP32보다 3%p 넘게 떨어지면 멈추고 보고한다. Paper Review에서는 이 감소가 약 1%p였다.
6. `summary.csv`를 확인하고 H1~H4 판정과 전송 분석을 보고한다(6절 형식).

학습이 없으므로 전체가 GPU 1장에서 수십 분 안에 끝날 것으로 예상한다. 이 시간은 재 본 값이 아니다.

## 6. 결과 보고 형식

```
## 결과 보고 (실험)
상태: 완료 | 일부 완료 | 결정 필요 | 실패
한 줄 요약:
산출물: <경로 목록>
근거: <실행한 노트북, 셀 번호>
가설 판정: H1~H4 각각 지지 / 뚜렷하지 않음 / 반대 (seed 수 명시)
student_best 기준(Paper Review)과 달라진 숫자: <주요 항목만>
확인하지 못한 것 / 가정:
```

## 7. 논문에서 바뀌는 것

| 초안 v2 | 바꿀 내용 |
|---|---|
| 비교 모델 4종 (Scratch, KD, 대조군, Z-KD) | 대조군과 Z-KD 2종. "표준화 효과만 분리하기 위해 표준화 여부만 다른 두 학생을 비교한다"고 쓴다. 정확도 향상은 원 논문 수치를 인용한다 |
| 양자화: 활성값까지 양자화한 w8a8/w4a8/w4a4, PTQ와 QAT | 가중치만 양자화한 W8/W6/W4/W3(PTQ)과 FX 정적 INT8(W8A8, 실제 정수 연산). Ⅲ-4의 활성값 양자화 식, STE 식 (15), QAT 설명을 지운다 |
| 일차식 분해(표 8), pNorm 판독 | 지운다 |
| α 조절(그림 2), τ 조절(표 6), QAT-CE | 지운다. α는 식 (10) 유도로만 남긴다 |
| "지연 시간과 에너지는 측정하지 않는다" | 서버 CPU에서 잰 지연 시간(배치 1, 스레드 1·4)을 넣는다. 실제 IoT 기기 측정이 아니라는 점을 밝힌다 |
| 한계 절 | 데이터셋과 교사·학생 조합이 하나뿐이다. α·τ 검증, 활성값 4비트 양자화, QAT를 하지 않았다. 에너지는 측정하지 않았다 |

논문 반영 스크립트(`paper/build/measured_values.py`)와 본문 문장은 실험 결과가 나온 뒤 별도 명세서로 정한다.
