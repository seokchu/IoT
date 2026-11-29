# IoT: 사물인터넷 Project 2 (8조)

Project 2는 두 개의 세부 프로젝트로 구성됩니다. 이 저장소는 브랜치를 나눠 관리합니다.

| 브랜치 | 내용 |
|---|---|
| `main` | **Paper Review**: 논문 구현체 재현과 확장 실험 |
| `kci-paper` | **KCI Paper**: 한국통신학회 양식의 논문 작성 |

## main 브랜치 구조

```
.
├── README.md
├── reproduction/          구현체 재현
│   └── KD_experiment.ipynb
└── extension/             확장 실험 (양자화)
    └── KD_extension_v3.ipynb
```

실행 결과는 각 노트북에 저장된 출력으로 확인할 수 있습니다. 학습 로그, CSV, 체크포인트, 데이터셋은 이 저장소에 없습니다.

## 대상 논문

Shangquan Sun, Wenqi Ren, Jingzhi Li, Rui Wang, Xiaochun Cao, "Logit Standardization in Knowledge Distillation," CVPR 2024. DOI: [10.1109/CVPR52733.2024.01489](https://doi.org/10.1109/CVPR52733.2024.01489)

- 공식 구현체: <https://github.com/sunshangquan/logit-standardization-KD> (재현에 사용한 커밋 `eb569ac`)
- 지식 증류(Knowledge Distillation, KD): 큰 교사 모델의 출력을 작은 학생 모델이 따라 배우는 방법
- Z-score 로짓 표준화: 교사와 학생의 출력 점수(logit)를 표준화한 뒤 비교하는, 논문의 제안 방법

## 1. 구현체 재현 (`reproduction/`)

조건: CIFAR-100, 교사 ResNet32×4, 학생 ResNet8×4, 240 epoch

| 방법 | 논문 (4회 평균) | 재현 1회 최고 (seed 42) | 재현 3회 평균 (seed 42, 43, 44) |
|---|---|---|---|
| 기본 KD | 73.33% | 73.89% | 73.98% |
| Z-score KD | 76.62% | 76.01% | 76.26% |

3회 평균은 확장 실험 노트북에서 시드를 추가해 얻은 값입니다. 정확도는 epoch 중 가장 높은 테스트 Top-1입니다.

## 2. 확장 실험 (`extension/`)

원 논문이 다루지 않은 **양자화**를 학습이 끝난 학생 모델에 적용했습니다. 양자화는 모델이 숫자를 저장하고 계산하는 비트 수를 줄이는 경량화 방법입니다. 재학습은 하지 않았습니다.

| 설정 (3회 평균 Top-1) | 기본 KD | Z-score KD |
|---|---|---|
| FP32 (원본) | 73.98% | 76.26% |
| INT8 (가중치와 활성화) | 73.25% | 75.00% |
| 가중치만 8비트 | 73.95% | 76.27% |
| 가중치만 6비트 | 73.32% | 76.02% |
| 가중치만 4비트 | 65.53% | 71.30% |
| 가중치만 3비트 | 21.76% | 44.20% |

- INT8 후에도 Z-score KD의 정확도가 더 높지만, 하락폭은 Z-score KD가 더 큽니다 (1.26%p 대 0.72%p).
- 가중치만 낮은 비트로 줄인 모의 실험에서는 Z-score KD의 하락폭이 더 작았습니다.
- INT8 적용 시 모델 크기는 약 4.97MB에서 1.28MB로 줄었습니다. CPU 추론 시간(스레드 1개)은 약 3.57ms에서 1.28ms로 줄었습니다. 서버 CPU에서 잰 값이며 IoT 기기 측정이 아닙니다.
- 신뢰도 보정 오차(ECE, 낮을수록 좋음)는 FP32에서 기본 KD 11.86%, Z-score KD 73.72%입니다. INT8에서는 각각 12.34%, 72.41%입니다. 이 차이는 양자화 전부터 있었습니다.
- 위 결과는 데이터셋 하나(CIFAR-100)와 교사-학생 조합 하나에서 얻은 것입니다.

## 실행 방법

1. NVIDIA GPU(CUDA) 환경이 필요합니다.
2. `reproduction/KD_experiment.ipynb`를 먼저 실행합니다. 공식 구현체와 교사 체크포인트를 내려받고, 작업 폴더에 `logit-standardization-KD/`와 `results/`를 만듭니다.
3. 확장 실험 노트북은 **재현 노트북과 같은 폴더**에 있다고 가정합니다. `extension/KD_extension_v3.ipynb`를 `reproduction/`에 복사한 뒤 실행하세요. 결과는 `results_ext/`에 저장됩니다.

참고 사항:

- 확장 노트북 설명에 나오는 `KD_experiment_v2.ipynb`는 `KD_experiment.ipynb`를 가리킵니다.
- 두 노트북은 GPU 1번을 사용하도록 설정돼 있습니다. 환경에 맞게 바꾸세요.
- 내려받은 데이터셋과 체크포인트는 커밋하지 마세요.
