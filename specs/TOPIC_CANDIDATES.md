# 주제 후보와 판단 근거 (2026-11-24 기록)

> 2026-11-26: 사용자가 추천안으로 확정했다. 최신 내용은 `000-HANDOFF.md`와 `PRIOR_WORK_CHECK.md`를 따른다. 아래는 선정 당시의 기록이다.

## 수행계획서 기준 (고정)
- 주제 "경량화". 서베이: Model Compression for Sustainable AI in xG Wireless Networks (IEEE COMST 2026). 구현체: Logit Standardization in Knowledge Distillation (CVPR 2024).
- 계획: CIFAR-100, ResNet32x4 → ResNet8x4에서 기존 KD와 Z-score logit standardization 비교, base temperature 변경 분석, 정확도-효율 trade-off 정리.
- 사용자 지침: 참고 논문의 "KD + PTQ" 골격을 유지할 필요 없다. 순서를 바꾸거나 다른 기법으로 대체해도 된다. 기존 방법이어도 되지만 (1) 왜 이 문제에 이 방법을 쓰는가 (2) 이 문제가 정말 풀어야 할 문제이며 이미 해결되지 않았는가, 두 질문에 논리적 근거가 있어야 한다.

## 사전 조사 결과
- KCI 논문 59편 조사 (`paper/refs_kci.md`). 초록까지 읽은 것은 약 40편이다.
- **이미 해결·포화**: QAT와 KD 결합 자체(arXiv QKD 2019, SQAKD 2024, DA-QAT-KD 2025), 교사·학생 공통 온도 문제(Z-score KD), 샘플별 KD 강도 적응(KCI), 혼합 정밀도 양자화·PTQ 저비트 개선.
- **KCI에서 비어 보이는 영역**: (a) Z-score KD와 양자화된 학생의 상호작용 (KCI 3389196은 KD, DKD, FitNet, ReviewKD만 INT8 QAT로 비교), (b) 압축 순서 비교, (c) 압축 모델의 신뢰도 보정(ECE). (c)에서 KD+양자화 결합 ECE 연구는 영어 검색 3건에서 못 찾았다. 검색이 제한적이라 "없다"고 단정하지 않는다.

## 후보 5개
1. **양자화 인지 Z-score KD**: 학생을 fake quantization으로 학습하며 logit을 Z-score 정규화해 증류. 양자화가 바꾸는 logit 범위·분산 불일치를 표준화가 흡수하는지 본다. 위험: INT8에서는 차이가 없을 수 있어 INT4 이하도 필요.
2. **압축 순서 비교**: KD→PTQ, KD→QAT, 양자화 먼저→KD로 복구를 비트폭별로 비교. 위험: 새 알고리즘 없는 실증 분석.
3. **압축 모델 신뢰도 보정 분석(KD × 양자화 × 온도)**: ECE(예측 확신도와 실제 정확도의 평균 차이)를 측정. IoT에서는 확신도로 판정하거나 서버로 넘기므로 중요하다. 위험: 신규성 주장이 검색 한계에 기댄다.
4. **교사 양자화**: 교사를 INT8/INT4로 압축해 증류. 위험: 교사 출력을 미리 저장하는 방식으로 우회 가능해 문제의 실재성이 약하다.
5. **양자화 대신 구조적 가지치기 + Z-score KD**: 위험: pruning+KD는 흔한 조합이라 신규성이 낮다.

## 현재 추천 (미확정)
**후보 1의 방법 + 후보 3의 지표**, 후보 2는 ablation. 논문 질문: "Z-score KD로 학습한 학생을 INT8/INT4로 양자화하면 정확도뿐 아니라 보정도 유지되는가?"
주제 확정 전에 ECE+KD+양자화 선행연구를 KCI 밖(arXiv, IEEE)까지 한 번 더 확인할 것.

## 외부 근거 (arXiv, 검색 결과 기준, 본문 미확인)
QKD 1911.12491 / SQAKD 2403.11106 / DA-QAT-KD 2509.03850 / Logit Standardization 2403.01427 / 압축의 숨은 비용 2308.14969 / KD와 보정 2111.01684, 2508.20224
