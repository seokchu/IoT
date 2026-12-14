# KCI Paper: Z-score 증류 학생의 확신도와 양자화 (8조 밭밭특공대)

사물인터넷 Project 2의 **KCI 도전** 결과물입니다. 한국전기전자학회 논문지 템플릿으로 쓴 논문과, 그 논문의 모든 수치를 만든 실험 코드·결과를 담았습니다.
Paper Review(구현체 재현과 1차 확장 실험)는 [`main` 브랜치](https://github.com/seokchu/IoT/tree/main)에 있습니다.

| 항목 | 내용 |
|---|---|
| 주제 | 경량화(모델 압축) — 지식 증류 + 양자화 |
| 연구 질문 | 교사가 로짓 크기를 정해 주지 않는 Z-score KD에서, 학생이 스스로 정한 확신도를 믿을 수 있는가? 그 신뢰는 양자화 뒤에도 유지되는가? |
| 논문 | `paper/build/draft_ikeee_v4.hwpx` (2026-12-14, 실측값 반영 최종판, 표지 제외) |
| 실험 환경 | RTX 5090 (GPU 1장), Python 3.11, PyTorch 2.8.0 + CUDA 12.8 |

## 1. 선정 논문과 원본 저장소

- **논문**: Shangquan Sun, Wenqi Ren, Jingzhi Li, Rui Wang, Xiaochun Cao, "Logit Standardization in Knowledge Distillation," *CVPR 2024*. DOI: [10.1109/CVPR52733.2024.01489](https://doi.org/10.1109/CVPR52733.2024.01489)
- **원본 저장소**: <https://github.com/sunshangquan/logit-standardization-KD> (사용한 커밋 `eb569ac`, `mdistiller` 기반)
- 핵심 아이디어: 교사와 학생의 로짓을 각각 Z-score로 표준화한 뒤 KL 증류를 하여, 학생이 교사의 로짓 *크기*까지 따라 할 필요를 없앤다.

## 2. 기존 연구 대비 무엇을 바꾸었고, 무엇이 좋아졌나

| | 원 논문 (Sun et al., 2024) | 이 연구 |
|---|---|---|
| 보는 것 | FP32 학생의 정확도 | 정확도 + **학생 확신도의 신뢰성**(ECE, 확신도−정확도 G, AUROC) |
| 압축 | 증류만 | 증류 후 **양자화**: 가중치 W8/W6/W4/W3, 실제 정수 연산 INT8(W8A8) |
| 로짓 크기 | 다루지 않음 | 표준화 손실은 학생 로짓 크기에 불변 → **크기를 정하는 것은 정답 손실(CE)뿐**임을 수식으로 보이고, CE 가중치 α를 바꾸는 실험으로 확인 |
| 확신도 판독 | softmax(MSP) | MSP, 온도 보정(TS), **표준화 판독(Std.)** 비교 |
| 응용 | 분류 정확도 | IoT 협력 추론: 확신 낮은 입력만 서버(교사)로 보내는 **전송 판단** 모의실험 |
| 통계 | 4회 평균 | seed 42·43·44, "세 seed 방향 일치 + 평균 차이 > seed 표준편차"일 때만 지지 |

**좋아진 점과 새로 밝힌 점** (CIFAR-100, ResNet32×4 → ResNet8×4, 3 seed 평균)

1. Z-score KD 학생은 대조 학생보다 정확도가 높지만(76.0% 대 73.8%) 평균 확신도가 2.2%에 불과해 ECE가 74.0%입니다. 원 논문의 정확도 지표로는 드러나지 않던 문제입니다.
2. **표준화 판독**을 쓰면 Z-score KD 학생의 ECE가 온도 보정의 8.3%보다 낮은 **3.9%**가 되고, 이 이득은 W8~W3와 INT8 양자화 뒤에도 유지됩니다(표 6).
3. 정답 손실 가중치 α를 0.1→1.0으로 키우면 정확도 손해 없이(76.0→76.3%) 평균 확신도가 2.2%→74.5%로 올라갑니다. 수식 예측(크기 기울기 ∝ α)과 일치합니다(H5).
4. 전송 비율 20%에서 시스템 정확도는 Z-score KD가 FP32 78.7%, W4 76.2%, INT8 78.5%로 대조 학생(78.1%, 73.1%, 77.7%)보다 높습니다.
5. INT8로 학생 크기가 4.97 MB→1.28 MB, CPU 지연(1스레드)이 4.19 ms→1.36 ms로 줄었습니다(교사 29.84 MB, 26.84 ms).

지지되지 않은 가설도 논문에 그대로 적었습니다(H6, H7의 일부). 판정과 수치는 `paper/build/measured_values.py`와 논문 표 4~10에 있습니다.

## 3. 수행 내역: 구동 · 수정 · 확장

| 구분 | 한 일 | 위치 |
|---|---|---|
| **구동** | 원본 구현체로 KD / Z-score KD 학생을 seed 42·43·44로 학습(240 epoch), 원 논문 정확도 재현 | `main` 브랜치 `reproduction/`, `extension/` |
| **수정** | 학습 런처 수정: yacs 설정의 KD/CE 가중치 int→float 강제(소수 가중치 실행 가능), seed 고정, 백그라운드 실행과 GPU 선택(다른 사용자가 쓰는 GPU 회피) | `experiments/kci.py`, `experiments/notebooks/추가실험_KCI.ipynb` 6절 |
| **확장 1** (최소판) | 6개 학생 × {FP32, W8/W6/W4/W3, INT8, fc만 FP32인 INT8} 평가, 판독 3종(MSP/TS/Std.)의 T·τ를 보정용 절반에서 맞추고 평가용 절반에서 측정, 전송 판단(r*=10/20/30%), 효율 측정 | `experiments/notebooks/확장실험_KCI_결과.ipynb` |
| **확장 2** (추가 실험) | A: 샘플별 로짓 크기 분석(cv, AUROC, 양자화 후 크기·이동 적합) / B: Z-score KD를 α=0.5, 1.0 × 3 seed 새로 학습·평가 | `experiments/notebooks/추가실험_KCI.ipynb` |
| **논문** | 실측값 모듈로 그림 재생성, v3 초안에 실측값·새 절(7, 8절)·표 9, 10 반영 → v4 | `paper/build/` , `figures/` |

## 4. 실행 방법

### 4.1 환경

- NVIDIA GPU 1장 (CUDA), Linux. 학생 1회 학습(240 epoch)은 RTX 5090에서 약 25~30분.
- Python 3.11, `torch==2.8.0`(cu128), `torchvision`, `yacs`, `wandb`(구현체 요구 패키지), `numpy`, `pandas`, `scikit-learn`, `matplotlib`. 서버의 전체 패키지 목록은 `experiments/kci_exp/env.txt`.

### 4.2 데이터와 체크포인트

- **CIFAR-100**: 첫 실행 때 torchvision이 `logit-standardization-KD/data/`에 자동으로 내려받습니다.
- **교사 ResNet32×4**: 원본 README대로 [mdistiller 릴리스](https://github.com/megvii-research/mdistiller/releases/tag/checkpoints)의 `cifar_teachers.tar`를 `logit-standardization-KD/download_ckpts/`에 풉니다.
- **학생 6개(KD, Z-score KD × seed 3개)**: `main` 브랜치의 재현·확장 노트북이 `results/`, `results_ext/`에 만듭니다. 체크포인트와 데이터는 용량 때문에 저장소에 없습니다.

### 4.3 작업 폴더 배치

노트북은 모두 **같은 작업 폴더**에서 실행한다고 가정합니다.

```
<작업 폴더>/
├── logit-standardization-KD/   git clone 후 git checkout eb569ac
├── results/  results_ext/      main 브랜치 노트북이 만든 학생 체크포인트
├── 확장실험_KCI_결과.ipynb       ← experiments/notebooks/
├── 추가실험_KCI.ipynb
└── results_kci/                실행하면 생김
```

```bash
git clone https://github.com/sunshangquan/logit-standardization-KD
git -C logit-standardization-KD checkout eb569ac
cp <이 저장소>/experiments/notebooks/*.ipynb <이 저장소>/experiments/kci.py .
```

### 4.4 실행 순서

| 순서 | 노트북 | 하는 일 | 시간 (RTX 5090) |
|---|---|---|---|
| 0 | `main`: `reproduction/KD_experiment.ipynb` → `extension/KD_extension_v3.ipynb` | 구현체·교사·데이터 준비, 학생 6개 학습 | 약 3시간 |
| 1 | `확장실험_KCI_결과.ipynb` | 03번(학습) 셀만 빼고 위에서부터 실행 → `results_kci/runs/*/results.json`, `summary.csv` | 약 30분 |
| 2 | `추가실험_KCI.ipynb` 1~5절 | A단계: 로짓 크기 분석 (학습 없음) | 약 10분 |
| 3 | 같은 노트북 6~7절 | `GPU`를 비어 있는 번호로 바꾸고 `start_stage("B")` → `stage_status()`로 진행 확인 | 학습 6회, 약 3시간 |
| 4 | 같은 노트북 8, 9, 11절 | B 평가와 요약표 재생성 | 약 15분 |

6절의 학습은 별도 프로세스로 돌아가므로 노트북이나 브라우저를 닫아도 계속됩니다. 진행 로그는 `results_kci/add_logs/`에 남습니다.

### 4.5 논문 숫자·그림·초안 다시 만들기

```bash
# 결과 그림 (실측값)
PAPER_VALUES=measured_values python3 figures/src/fig_results.py      # → figures/clean/fig_*.png
# v4 초안 (v3 초안을 실측값으로 고침, 표지 없음)
python3 paper/build/v4/patch_v4.py                                   # → paper/build/draft_ikeee_v4.hwpx
```

`measured_values.py`의 값은 `experiments/results_kci/runs/`의 결과에서 옮긴 것입니다. 결과는 HWPX이므로 한글에서 열어 .hwp로 저장해 제출합니다.

### 4.6 (참고) 전체 계획판 `kci.py`

`specs/EXPERIMENT_GUIDE.md`의 전체 계획(약 40시간: QAT, 온도 τ 변화, Scratch 학생 등)을 실행하는 CLI와 노트북입니다. 마감 때문에 단계 A의 일부만 돌렸고, 그 결과(`experiments/kci_exp/`)는 **논문에 쓰지 않았습니다.**

```bash
python kci.py check                     # 환경·체크포인트 점검
python kci.py queue --stage A --gpu auto --gpus 0,1,2   # 다른 사용자가 없는 GPU를 골라 단계 A 실행
python kci.py summarize && python kci.py report
```

## 5. 저장소 구조

```
.
├── paper/
│   ├── refs_kci.md                 참고문헌 조사 목록
│   └── build/
│       ├── draft_ikeee_v4.hwpx     ★ 최종 논문 (표지 제외, 실측값)
│       ├── draft_ikeee_v1~v3.hwpx  이전 초안 (v1~v3 수치는 예상값)
│       ├── measured_values.py      ★ 논문 수치(실측)
│       ├── expected_values.py      실험 전 예상값 (v1~v3용)
│       ├── v4/                     v4 생성 스크립트 (patch_v4.py, texts_v4.py)
│       └── build_ikeee_hwpx.py, content_*.py   v1~v3 조립 스크립트
├── figures/
│   ├── clean/                      논문 그림 (결과 그림 4개는 실측값)
│   └── src/                        그림 생성 코드
├── experiments/
│   ├── notebooks/
│   │   ├── 확장실험_KCI_결과.ipynb   ★ 최소판 평가 (출력 포함)
│   │   ├── 추가실험_KCI.ipynb        ★ 추가 실험 A·B
│   │   └── KCI_experiment.ipynb     전체 계획판 실행 노트북
│   ├── kci.py                      전체 계획판 CLI
│   ├── results_kci/                ★ 논문에 쓴 결과
│   │   ├── runs/<run_id>/results.json   실행별 지표 (81개)
│   │   ├── runs/summary.csv, runs.csv   seed 평균 / 실행별 표
│   │   ├── *.csv, *.png                 최소판 요약표와 그래프
│   │   ├── add_logs/                    B 학습·평가 로그와 스크립트
│   │   └── train/cifar100_add/          B 학습 로그 (체크포인트 제외)
│   ├── kci_exp/                    전체 계획판 부분 실행 결과 (논문 미사용)
│   └── ENV_NOTES.md
└── specs/                          연구 설계, 실험 지침(GUIDE, LITE, ADD), 진행 현황
```

`run_id`는 `<방법>_t<온도>_ce<α>_<양자화>_<비트>_s<seed>`입니다. 방법 `M1p`는 표준화 없는 대조 KD(T=2, CE 0.1, KD 9), `M2`는 Z-score KD(τ=2, CE α, KD 9)입니다.

## 6. 저장소에 넣지 않은 것

- **베이스라인 코드**(`logit-standardization-KD/`): 다른 저자의 코드입니다. 위 4.3대로 받으세요.
- **데이터셋, 모델 체크포인트, 로짓 파일**(`logits_test.npz`, 실행마다 약 4 MB): 용량 때문에 뺐습니다. 노트북을 실행하면 다시 생깁니다.
- **참고 논문 PDF, 논문지 템플릿 샘플**: 다른 저자의 저작물입니다. `build_ikeee_hwpx.py`(v1~v3)는 템플릿 샘플이 저장소 최상위에 있어야 실행됩니다.
- **표지가 붙은 제출본**: 표지에 팀원 학번이 있어 올리지 않았습니다. 표지까지 만들려면 `COVER_HWPX=<표지가 있는 보고서>.hwpx python3 paper/build/v4/patch_v4.py`.
