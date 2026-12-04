# KCI Paper: 한국전기전자학회 논문지 양식 논문 작성 (8조)

> **주의: 이 브랜치의 초안에 있는 결과 수치, 표, 결과 그래프는 실험 측정값이 아닙니다.**
> 초안(`draft_ikeee.hwpx`)의 수치는 `paper/build/expected_values.py`에 적은 예상값입니다.
> 인용하거나 결과로 사용하지 마세요.

주제: Z-score 로짓 표준화 지식 증류 학생의 양자화 후 정확도·신뢰도 보정 분석 (바뀔 수 있음)

Paper Review의 재현과 확장 실험은 `main` 브랜치에 있습니다. 그 측정값은 아직 이 초안에 반영하지 않았습니다.

## 구조

```
.
├── specs/                   연구 설계, 작업 명세서, 진행 현황
├── paper/
│   ├── refs_kci.md          참고문헌 사전 조사 목록
│   └── build/               초안(hwpx)과 조립 스크립트
│       ├── build_ikeee_hwpx.py  HWPX 초안 조립 (본문: content_ikeee.py, 표·참고문헌: content_v2.json)
│       └── expected_values.py   결과 수치(예상값)
├── figures/
│   ├── clean/               그림 파일 (결과 그래프의 수치는 예상값)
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
- **논문지 템플릿 샘플** (`전기전자공학회_최종투고(샘플).hwpx`): 다른 저자의 논문입니다. `build_ikeee_hwpx.py`는 이 파일이 저장소 최상위에 있어야 실행됩니다.
- **표지가 붙은 제출본**: 표지에 팀원 학번이 있어 올리지 않았습니다. 저장소의 `draft_ikeee.hwpx`는 표지와 교신저자 이메일이 없는 논문 부분입니다.

## 초안 만들기

```
python3 paper/build/build_ikeee_hwpx.py --no-cover      # 논문 부분만: paper/build/draft_ikeee.hwpx
IKEEE_CORRESP_EMAIL=<주소> python3 paper/build/build_ikeee_hwpx.py
# 표지 + 논문: [사물인터넷]_Project2_보고서_초안_오전반_8팀(밭밭특공대).hwpx
# 표지는 ../Paper Review/[사물인터넷]_Project2_최종보고서_표지_8팀.docx 에서 읽습니다.
```

결과는 HWPX입니다. 제출 전에 한글에서 열어 .hwp로 저장합니다.
