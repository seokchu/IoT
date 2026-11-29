# 실험 환경 메모 (2026-11-24 점검)

## 이 컴퓨터 (직접 확인한 값)
- Apple M1, 메모리 8 GB, 디스크 여유 약 190 GB
- Python 3.9.6, torch 2.8.0, torchvision 0.23.0, numpy 2.0.2, matplotlib 3.9.4, pandas 2.3.3
- GPU 가속: CUDA 없음, **MPS(Apple GPU) 사용 가능**
- 없는 패키지: `yacs`, `wandb` (베이스라인이 요구함, 설치는 승인 후)

## 베이스라인 코드 (`experiments/baseline_lskd/`, 원본 보존)
- 출처: `https://github.com/sunshangquan/logit-standardization-KD` (커밋 `eb569ac`, 2024-10-09). 논문: Logit Standardization in Knowledge Distillation, CVPR 2024.
- 코드 기반은 `mdistiller`. `requirements.txt`는 `torch==1.7.0, yacs, wandb`.
- Z-score 표준화는 `mdistiller/distillers/KD.py`의 `kd_loss(..., logit_stand)` 안에서 켜진다. 실행 옵션은 `--logit-stand --base-temp 2 --kd-weight 9`.
- 수행계획서 설정의 설정 파일: `configs/cifar100/kd/resnet32x4_resnet8x4.yaml` (배치 64, 240 epoch, SGD, 학습률 0.05, 감소 시점 150/180/210).

## 확인된 위험
1. **CUDA 고정 코드**: `.cuda`가 `mdistiller/distillers/{loss,MLKD,CRD}.py`, `mdistiller/engine/{utils,trainer}.py`, `tools/{train,eval}.py`에 들어 있다. M1에서 돌리려면 장치 선택(MPS/CPU)으로 고쳐야 한다. 복사본(`experiments/work/`)에서만 고친다.
2. **torch 버전 차이**: 코드는 torch 1.7.0 기준이고 설치된 것은 2.8.0이다. 호환 여부는 **아직 실행해 보지 않아 모른다**.
3. **교사 체크포인트 필요**: README는 `cifar_teachers.tar`를 `https://github.com/megvii-research/mdistiller/releases/tag/checkpoints`에서 받아 `./download_ckpts`에 풀라고 한다. 아직 받지 않았다 (외부 다운로드라 승인 필요). 교사(ResNet32x4)를 직접 학습하면 M1에서는 시간이 많이 든다.
4. **학습 시간 미측정**: ResNet8x4 학생, 배치 64, 240 epoch의 M1(MPS) 소요 시간은 측정 전이다. 1~2 epoch 시험 실행으로 먼저 잰다.
5. **CIFAR-100 데이터**: 아직 받지 않았다 (약 160 MB, 승인 후 다운로드).
6. 저장소에 학습 로그가 있다 (`logs/KD/kd,resnet32x4,resnet8x4,2,9.txt` 등). 재현 결과를 비교할 기준값 후보다. 로그의 수치를 읽어 쓸 때는 어느 epoch 값인지 확인한다.

## 주제 확정 전에 할 수 있는 준비 작업 (명세서로 제안, 승인 후 실행)
- 의존 패키지 설치와 CIFAR-100, 교사 체크포인트 다운로드
- 복사본에 장치 선택 패치 → 1~2 epoch 시험 실행 → epoch당 시간 측정
- 베이스라인(KD, KD+Z-score) 재현 실행과 저장소 로그와의 비교
