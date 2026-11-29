# 명세서 002 — 논문 작성 에이전트 — 한국통신학회 양식 초안

- 사용자 의도: 실험이 끝나면 바로 제출본이 되도록 글, 수식, docx를 준비한다.
- 입력: `paper/TEMPLATE_NOTES.md`, `specs/000-HANDOFF.md`, `specs/PRIOR_WORK_CHECK.md`, `specs/001-experiment-runner.md`(실험 설정), `paper/refs_kci.md`, 수행계획서 PDF, 참고 논문 PDF(구성·문체만)

## 1차 작업 (실험과 동시에)
1. docx 조립 스크립트를 `paper/build/`에 만든다. 템플릿 복사본에 `paper/draft.md`의 내용을 넣고, 수식을 넣고, PDF로 렌더해 눈으로 확인한다. 가짜 문장으로 2단, 수식, 표, 그림 자리가 깨지지 않는지 먼저 시험한다.
2. 결과 없이 쓸 수 있는 부분을 `paper/draft.md`에 쓴다.

| 절 | 담을 내용 |
|---|---|
| 요약 / ABSTRACT | 문제, 방법, 측정 항목까지. 결과 문장은 `[실험 결과 대기]` |
| Ⅰ. 서론 | IoT·엣지의 모델 경량화 → 확신도를 판단에 쓰는 상황 → Z-score 증류는 로짓 크기를 제약하지 않음 → 양자화와 보정은 알려졌으나 이 조합은 조사 범위에서 확인 못 함 → 본 논문의 질문 3개 |
| Ⅱ. 본론 | 2.1 지식 증류 2.2 Z-score 표준화와 크기 불변성 2.3 양자화(PTQ, QAT) 2.4 보정 지표와 온도 보정 |
| Ⅲ. 실험 | 설정(001의 표를 영문 표로), 결과 표·그림 자리 |
| Ⅳ. 결론 | 틀만. 한계: CIFAR-100 한 데이터셋, 교사-학생 한 쌍, fake quantization(속도 미측정) |

### 반드시 넣을 수식
1. softmax와 온도, 증류 손실 `L = α·CE(y, σ(z_s)) + β·τ²·KL(σ(z_t/τ) ‖ σ(z_s/τ))`
2. Z-score: `Z(z) = (z − mean(z)) / std(z)`, 증류에 넣은 형태
3. 크기 불변성: `Z(a·z + b) = Z(z), a>0` → 증류 손실은 `a`에 대해 기울기가 0. 짧은 유도를 본문에 쓴다. **여기까지는 수식으로 증명되는 사실이고, "그래서 ECE가 나빠진다"는 가설이다. 두 문장을 섞지 않는다.**
4. 양자화와 역양자화 식(가중치 대칭, 활성값 비대칭)
5. ECE, 온도 보정

코드(`experiments/work/`)가 있으면 수식과 구현이 같은지 대조한다. 다르면 보고한다.

## 2차 작업 (001 완료 후)
- `experiments/runs/summary.csv`와 `results.json`의 숫자만으로 Ⅲ, 요약, 결론을 채운다.
- 표 1: 방법×양자화별 정확도, ECE (평균±표준편차, seed 수 표기). 표 2: 온도 보정 전후 ECE. 표 3(지면이 되면): 온도 변화.
- 3개 seed로는 "통계적으로 유의하다"고 쓰지 않는다. 표준편차 안의 차이는 "차이가 뚜렷하지 않다"고 쓴다.
- 가설과 반대 결과가 나오면 그대로 쓰고 서론의 서술을 결과에 맞게 고친다. 결과를 좋게 보이게 하는 선택적 보고를 하지 않는다.

## 참고문헌 (약 8~12편, 쓰기 전에 서지를 직접 확인)
- Sun 외, Logit standardization in knowledge distillation, CVPR 2024, doi 10.1109/CVPR52733.2024.01489
- Hinton 외, Distilling the knowledge in a neural network, arXiv:1503.02531
- Guo 외, On calibration of modern neural networks, ICML 2017
- Kuang & Wong, arXiv:2309.13866 / Xia 외, arXiv:2111.08163
- Kim 외, QKD, arXiv:1911.12491 / Kim 외, teacher calibration, IEEE Access 2025, arXiv:2508.20224
- 서베이(수행계획서): doi 10.1109/COMST.2026.3682638
- 국내(1편 이상 필수): KCI ART003389196(전기전자학회논문지), ART002695341(**한국통신학회논문지**), ART002626438(전자공학회논문지). 영문 서지로 적는다.

## 문체
- "~한다" 체. 한 문장에 한 가지 내용. 용어는 첫 등장 때 한국어 설명을 붙인다.
- "최초", "획기적", "크게 향상" 같은 말은 근거 수치 없이 쓰지 않는다.
- 참고 논문의 문장을 옮기지 않는다.

## 산출물
`paper/draft.md`, `paper/build/`의 조립 스크립트, `paper/build/draft.docx`, `paper/build/draft.pdf`

## 완료 기준
- 1차: 렌더한 PDF에서 2단, 수식 번호, 캡션 두 줄이 정상이다. 남은 자리표시 목록을 보고한다.
- 2차: 자리표시 0개, 본문의 모든 숫자가 `results.json`/`summary.csv`와 일치(대조 결과 보고), 본문에 인용한 문헌과 목록이 일치, 쪽수 보고.

## 사용자에게 확인할 것
쪽수 제한, 저자·소속·이메일, 지도교수, 감사의 글
