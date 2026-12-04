# KCI Paper: 한국통신학회 양식 논문 작성 (8조)

> **주의: 이 브랜치의 초안에 있는 결과 수치, 표, 결과 그래프는 실험 측정값이 아닙니다.**
> 초안 v2와 대한전자공학회 양식 초안(`draft_ieie.hwpx`)의 수치는 `paper/build/expected_values.py`에 적은 예상값입니다. 초안 v1의 결과 문장은 가정입니다.
> 인용하거나 결과로 사용하지 마세요.

주제: Z-score 로짓 표준화 지식 증류 학생의 양자화 후 정확도·신뢰도 보정 분석 (바뀔 수 있음)

Paper Review의 재현과 확장 실험은 `main` 브랜치에 있습니다. 그 측정값은 아직 이 초안에 반영하지 않았습니다.

## 구조

```
.
├── 논문투고양식.docx        학회 투고 양식 (원본, 수정하지 않음)
├── specs/                   연구 설계, 작업 명세서, 진행 현황
│   └── _old_2026-11-26/     개정 전 명세서
├── paper/
│   ├── refs_kci.md          참고문헌 사전 조사 목록
│   ├── TEMPLATE_NOTES.md    양식 분석
│   └── build/               초안(docx, pdf, hwpx)과 조립 스크립트
│       ├── build_ieie_hwpx.py   대한전자공학회 양식 HWPX 초안 조립 (본문: content_ieie.py)
│       └── extract_v2_content.py 초안 v2의 본문·표·참고문헌을 content_v2.json으로 추출
├── figures/                 그림 파일 (결과 그래프는 예상값, 워터마크 표시)
│   ├── clean/               워터마크 없는 그림 (대한전자공학회 초안용, 수치는 예상값)
│   └── src/                 그림 생성 코드
└── experiments/
    └── ENV_NOTES.md         실험 환경 점검 메모
```

`specs/STATUS.md`가 진행 현황입니다.

## 저장소에 넣지 않은 것

- **베이스라인 코드** (`experiments/baseline_lskd/`): 다른 저자의 코드입니다. 필요하면 직접 받으세요.

  ```
  git clone https://github.com/sunshangquan/logit-standardization-KD experiments/baseline_lskd
  git -C experiments/baseline_lskd checkout eb569ac
  ```

- **참고 논문 PDF**: 다른 저자의 저작물입니다.
- **대한전자공학회 양식 샘플** (`전기전자공학회_최종투고(샘플).hwpx`): 다른 저자의 논문입니다. `build_ieie_hwpx.py`는 이 파일이 저장소 최상위에 있어야 실행됩니다.
- **교신저자 이메일**: 공개 저장소의 `draft_ieie.hwpx`에는 넣지 않았습니다. 제출본은 `IEIE_CORRESP_EMAIL=<주소> python3 paper/build/build_ieie_hwpx.py`로 만듭니다.
