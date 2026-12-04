# Paper content for the 한국전기전자학회 (KIEEE) journal template, restructured from draft v2.
# Result numbers are the same as draft v2 (expected_values.py via content_v2.json).
import os

# Markup: {key} = citation, {eq:x} / {tab:x} / {fig:x} = cross-reference numbers.

TITLE_KO = [
    "Z-score 로짓 표준화 증류 모델의 양자화 후",
    "신뢰도 보정과 협력 추론 전송 판단 분석",
]
TITLE_EN = (
    "Calibration and Offloading Decisions of Quantized Students "
    "Distilled with Z-score Logit Standardization"
)

ABS_EN = (
    "On Internet of Things (IoT) devices, a model compressed by knowledge distillation and quantization runs "
    "inference, and collaborative inference sends only low-confidence inputs to a server. Z-score logit "
    "standardization improves the accuracy of distilled students, but the distillation stage leaves the scale "
    "of the student logits undetermined, so the confidence of the student can deviate from its accuracy. This "
    "paper analyzes this property mathematically, evaluates calibration and offloading decisions of the student "
    "quantized to 8 and 4 bits, and compares a readout that standardizes the logits before computing "
    "confidence. On CIFAR-100, the student reaches 76.6% accuracy, 3.3%p above standard distillation, but its "
    "mean confidence is only 4.8%. Reusing the full-precision offloading threshold with 4-bit weights shifts "
    "the offloading ratio by 9.6%p with temperature scaling and by 2.1%p with the standardized readout. The "
    "results show that a compressed student distilled with Z-score standardization should read its confidence "
    "from standardized logits, as in training, when it is used for collaborative inference."
)
ABS_KO = (
    "사물인터넷 말단 기기에서는 지식 증류와 양자화로 압축한 모델이 추론을 맡고, 협력 추론 구조에서는 확신도가 낮은 "
    "입력만 서버로 보낸다. Z-score 로짓 표준화 지식 증류는 학생 모델의 정확도를 높이지만, 증류 단계에서 학생 로짓의 "
    "크기가 정해지지 않으므로 학생이 출력하는 확신도가 정확도와 어긋날 수 있다. 본 논문은 이 성질을 수식으로 "
    "분석하고, 학생 모델을 8비트와 4비트로 양자화했을 때의 보정과 협력 추론의 전송 판단을 평가하며, 로짓을 표준화한 "
    "뒤 확신도를 읽는 판독 방식을 비교한다. CIFAR-100 실험에서 Z-score 증류 학생은 정확도가 76.6%로 표준 증류보다 "
    "3.3%p 높았으나 평균 확신도는 4.8%에 그쳤다. 32비트에서 정한 전송 임계값을 4비트 가중치 모델에 재사용하면 전송 "
    "비율이 온도 보정 판독에서 9.6%p, 표준화 판독에서 2.1%p 벗어났다. 이 결과는 Z-score 증류 모델을 압축하여 협력 "
    "추론에 사용할 때 학습 때와 같이 로짓을 표준화하여 확신도를 읽어야 함을 보여준다."
)
KEY_EN = (
    "Knowledge Distillation, Logit Standardization, Quantization, Confidence Calibration, "
    "Collaborative Inference"
)

# label -> (LaTeX for size estimation, Hancom equation script)
EQ = {
    "softmax": (
        r"p_{k}(\mathbf{z},T)=\frac{\exp(z_{k}/T)}{\sum_{j=1}^{C}\exp(z_{j}/T)}",
        "p_{k} ( {bold z} ,T) = {exp (z_{k} /T)} over {sum _{j=1} ^{C} exp (z_{j} /T)}",
    ),
    "ce": (
        r"L_{\mathrm{CE}}=-\log p_{y}(\mathbf{z}^{s},1)",
        "L_{rm CE} = - log ~p_{y} ( {bold z} ^{s} ,1)",
    ),
    "kd": (
        r"L_{\mathrm{KD}}=T^{2}\,\mathrm{KL}\left(\mathbf{p}(\mathbf{z}^{t},T)\,\Vert\,\mathbf{p}(\mathbf{z}^{s},T)\right)",
        "L_{rm KD} = T^{2} ` rm KL LEFT ( {bold p} ( {bold z} ^{t} ,T) ` ‖ ` {bold p} ( {bold z} ^{s} ,T) RIGHT )",
    ),
    "kl": (
        r"\mathrm{KL}(\mathbf{P}\Vert\mathbf{Q})=\sum_{k=1}^{C}P_{k}\log\frac{P_{k}}{Q_{k}}",
        "rm KL ( {bold P} ‖ {bold Q} ) = sum _{k=1} ^{C} P_{k} log {P_{k}} over {Q_{k}}",
    ),
    "musigma": (
        r"\mu=\frac{1}{C}\sum_{k}z_{k},\;\;\sigma^{2}=\frac{1}{C-1}\sum_{k}(z_{k}-\mu)^{2}",
        "mu = {1} over {C} sum _{k} z_{k} ,~~ sigma ^{2} = {1} over {C-1} sum _{k} (z_{k} - mu ) ^{2}",
    ),
    "zop": (
        r"Z(\mathbf{z})=(\mathbf{z}-\mu\mathbf{1})/\sigma",
        "Z( {bold z} ) = ( {bold z} - mu {bold 1} ) / sigma",
    ),
    "zloss": (
        r"L=\alpha L_{\mathrm{CE}}+\beta\,\tau^{2}\,\mathrm{KL}(\mathbf{P}\Vert\mathbf{Q})",
        "L = alpha L_{rm CE} + beta ` tau ^{2} ` rm KL ( {bold P} ‖ {bold Q} )",
    ),
    "inv": (
        r"Z(a\mathbf{z}+b\mathbf{1})=Z(\mathbf{z}),\quad a>0",
        "Z(a {bold z} +b {bold 1} ) = Z( {bold z} ),~~~ a>0",
    ),
    "orth": (
        r"\nabla_{\mathbf{z}}g^{\top}\mathbf{z}=0,\quad\nabla_{\mathbf{z}}g^{\top}\mathbf{1}=0",
        "∇ _{bold z} g ^{rm T} {bold z} =0,~~~ ∇ _{bold z} g ^{rm T} {bold 1} =0",
    ),
    "grad": (
        r"\nabla_{\mathbf{z}}L^{\top}\mathbf{z}=\alpha\left(\sum_{k}p_{k}(\mathbf{z},1)\,z_{k}-z_{y}\right)",
        "∇ _{bold z} L ^{rm T} {bold z} = alpha LEFT ( sum _{k} p_{k} ( {bold z} ,1) z_{k} - z_{y} RIGHT )",
    ),
    "actscale": (
        r"s=\frac{x_{\max}-x_{\min}}{2^{b}-1},\quad p=\lfloor -x_{\min}/s\rceil",
        "s = {x_{rm max} - x_{rm min}} over {2^{b} -1} ,~~~ p = ⌊ -x_{rm min} /s ⌉",
    ),
    "actq": (
        r"\hat{x}=s\left(\mathrm{clip}(\lfloor x/s\rceil+p,\,0,\,2^{b}-1)-p\right)",
        "hat x = s LEFT ( rm clip ( ⌊ x/s ⌉ +p,~0,~2^{b} -1) -p RIGHT )",
    ),
    "wscale": (
        r"s_{c}=\max\,|\mathbf{w}_{c}|/q,\quad q=2^{b-1}-1",
        "s_{c} = rm max ` | {bold w} _{c} | /q,~~~ q=2^{b-1} -1",
    ),
    "wq": (
        r"\hat{\mathbf{w}}_{c}=s_{c}\,\mathrm{clip}\left(\lfloor\mathbf{w}_{c}/s_{c}\rceil,-q,q\right)",
        "hat {bold w} _{c} = s_{c} ` rm clip ( ⌊ {bold w} _{c} /s_{c} ⌉ ,~-q,~q)",
    ),
    "ste": (
        r"\frac{\partial\hat{x}}{\partial x}\approx\mathbf{1}\left[x_{\min}\leq x\leq x_{\max}\right]",
        "{∂ hat x} over {∂ x} ≈ {bold 1} [x_{rm min} <= x <= x_{rm max} ]",
    ),
    "msp": (
        r"c_{\mathrm{MSP}}=\max_{k}p_{k}(\mathbf{z},1)",
        "c_{rm MSP} = max _{k} ` p_{k} ( {bold z} ,1)",
    ),
    "ts": (
        r"T^{*}=\arg\min_{T}\sum_{i}-\log p_{y_{i}}(\mathbf{z}_{i},T)",
        "T^{*} = rm argmin _{T} sum _{i} - log ~p_{y_{i}} ( {bold z} _{i} ,T)",
    ),
    "std": (
        r"c_{\mathrm{Std}}=\max_{k}p_{k}(Z(\mathbf{z}),\tau)",
        "c_{rm Std} = max _{k} ` p_{k} (Z( {bold z} ), tau )",
    ),
    "norm2": (
        r"\frac{Z(\mathbf{z})}{\tau}=\frac{\mathbf{z}-\mu\mathbf{1}}{\tau'\,\Vert\mathbf{z}-\mu\mathbf{1}\Vert_{2}}",
        "{Z( {bold z} )} over {tau} = { {bold z} - mu {bold 1} } over { tau ' ` ‖ {bold z} - mu {bold 1} ‖ _{2} }",
    ),
    "pnorm": (
        r"c_{\mathrm{pN}}=\max_{k}\frac{z_{k}-\mu}{\Vert\mathbf{z}-\mu\mathbf{1}\Vert_{p}}",
        "c_{rm pN} = max _{k} ` {z_{k} - mu} over {‖ {bold z} - mu {bold 1} ‖ _{p}}",
    ),
    "affine": (
        r"\mathbf{z}^{q}=a\mathbf{z}+b\mathbf{1}+\mathbf{e}\;\Rightarrow\;Z(\mathbf{z}^{q})=Z(\mathbf{z}+\mathbf{e}/a)",
        "{bold z} ^{q} = a {bold z} +b {bold 1} + {bold e} ~ ⇒ ~ Z( {bold z} ^{q} ) = Z( {bold z} + {bold e} /a)",
    ),
    "ratio": (
        r"r_{m}(t)=\frac{1}{N}\sum_{i}\mathbf{1}[c_{i}^{m}<t]",
        "r_{m} (t) = {1} over {N} sum _{i} {bold 1} [c_{i} ^{m} <t]",
    ),
    "sysacc": (
        r"A_{m}(t)=\frac{1}{N}\sum_{i}\left(h_{i}^{m}\mathbf{1}[c_{i}^{m}\geq t]+h_{i}^{T}\mathbf{1}[c_{i}^{m}<t]\right)",
        "A_{m} (t) = {1} over {N} sum _{i} LEFT ( h_{i} ^{m} {bold 1} [c_{i} ^{m} >= t] + h_{i} ^{T} {bold 1} [c_{i} ^{m} <t] RIGHT )",
    ),
    "quantile": (
        r"t_{m}^{*}=\mathrm{Quantile}_{r^{*}}\left(\{c_{i}^{m}\}\right)",
        "t_{m} ^{*} = rm Quantile _{r^{*}} ( lbrace c_{i} ^{m} rbrace )",
    ),
    "dev": (
        r"\Delta r=r_{q}\left(t_{\mathrm{FP}}^{*}\right)-r^{*}",
        "Δ r = r_{q} (t_{rm FP} ^{*} ) - r^{*}",
    ),
    "ece": (
        r"\mathrm{ECE}=\sum_{m=1}^{15}\frac{|B_{m}|}{N}\left|a_{m}-c_{m}\right|",
        "rm ECE = sum _{m=1} ^{15} {|B_{m} |} over {N} | a_{m} - c_{m} |",
    ),
    "auroc": (
        r"\mathrm{AUROC}=\Pr\left(c_{i}>c_{j}\,|\,h_{i}=1,\,h_{j}=0\right)",
        "rm AUROC = rm Pr (c_{i} > c_{j} ~|~ h_{i} =1,~h_{j} =0)",
    ),
    "fit": (
        r"(a_{i},b_{i})=\arg\min_{a,b}\left\Vert\mathbf{z}_{i}^{q}-a\mathbf{z}_{i}-b\mathbf{1}\right\Vert^{2}",
        "(a_{i} ,b_{i} ) = rm argmin _{a,b} ‖ {bold z} _{i} ^{q} - a {bold z} _{i} -b {bold 1} ‖ ^{2}",
    ),
    "eta": (
        r"\eta=1-\frac{\sum_{i}\Vert\mathbf{z}_{i}^{q}-a_{i}\mathbf{z}_{i}-b_{i}\mathbf{1}\Vert^{2}}{\sum_{i}\Vert\mathbf{z}_{i}^{q}-\mathbf{z}_{i}\Vert^{2}}",
        "eta = 1 - {sum _{i} ‖ {bold z} _{i} ^{q} - a_{i} {bold z} _{i} -b_{i} {bold 1} ‖ ^{2}} over {sum _{i} ‖ {bold z} _{i} ^{q} - {bold z} _{i} ‖ ^{2}}",
    ),
}

# Tables from draft v2 are referenced by their Korean caption (content_v2.json); Table 1 is rebuilt here
# because its cells carry citations.
TAB_RELATED_ROWS = [
    ["Study", "KD", "Quant.", "Conf.", "Offload"],
    ["Sun et al.{sun}", "O", "-", "-", "-"],
    ["Kim et al.{qkd}", "O", "O", "-", "-"],
    ["Kuang and Wong{kuang}", "-", "O", "O", "-"],
    ["Cattelan and Silva{cattelan}", "-", "-", "O", "-"],
    ["Pacheco et al.{pacheco}", "-", "-", "O", "O"],
    ["Choi{choi}", "-", "-", "O", "O"],
    ["This paper", "O", "O", "O", "O"],
]

TAB_COMPARE_ROWS = [
    ["Readout", "ECE, FP32", "Δr, w4a8", "Δr, w4a4"],
    ["MSP", "71.8", "+14.8", "+27.6"],
    ["Temp. scaling{guo}", "3.6", "+9.6", "+19.3"],
    ["pNorm{cattelan}", "-", "+2.0", "+5.0"],
    ["Std. (this paper)", "1.4", "+2.1", "+5.2"],
]

H, S, P = "head", "sub", "p"


def E(label):
    return ("eq", label)


def T(label, v2_ko, en, ko=None):
    return ("table", label, v2_ko, en, ko or v2_ko)


def F(label, file, en, ko):
    return ("fig", label, file, en, ko)


BODY = [
    (H, "Ⅰ. 서론"),
    (
        P,
        "사물인터넷(IoT) 말단 기기가 신경망 추론을 직접 수행하면 응답 지연과 데이터 전송량을 줄일 수 있다. 그러나 "
        "마이크로컨트롤러와 같은 말단 기기는 메모리와 연산 자원이 휴대 기기보다 훨씬 작다{mcunet}. 그래서 무선 통신 "
        "분야에서도 심층 신경망을 자원이 제한된 장치에 배치하기 위한 모델 압축이 중요한 과제로 다루어지고 있다{survey}. "
        "대표적인 압축 방법은 지식 증류와 양자화이다. 지식 증류는 큰 교사 모델의 출력으로 작은 학생 모델을 학습시키는 "
        "방법이고{hinton}, 양자화는 가중치와 활성값을 적은 비트의 정수로 표현하는 방법이다{jacob}. 두 방법은 서로 "
        "보완적이어서 함께 적용하면 압축 효과가 커지므로{survey}, 증류로 만든 학생 모델을 다시 양자화하여 기기에 "
        "배포하는 구성이 자연스럽다.",
    ),
    (
        P,
        "기기가 작을수록 학생 모델도 작아져야 하므로 교사와 학생의 크기 차이가 커진다. 표준 지식 증류는 교사와 학생에 "
        "같은 온도를 적용하므로 학생 로짓의 크기까지 교사와 같아지도록 학습시키는데, 크기가 작은 학생은 교사만큼 넓은 "
        "범위의 로짓을 만들기 어렵다{sun}. Z-score 로짓 표준화 지식 증류(Z-score KD)는 교사와 학생의 로짓을 샘플마다 "
        "표준화한 뒤 비교하므로, 학생은 로짓의 크기가 아니라 클래스 사이의 상대적인 관계를 따라 배운다. 이 방법은 "
        "여러 증류 기법의 성능을 높였다{sun}.",
    ),
    (
        P,
        "압축한 모델의 정확도 한계는 협력 추론으로 보완할 수 있다. 조기 종료 신경망과 기기-엣지-클라우드 분산 "
        "신경망에서는 앞단 모델이 확신하는 입력만 직접 처리하고 나머지 입력은 더 큰 모델로 넘긴다{branchy,ddnn}. "
        "국내에서도 신뢰도 임계값을 이용한 협력 추론과 자원 최적화 연구가 발표되었다{choi,choimec}. 이러한 구조에서 "
        "확신도는 분류 결과에 붙는 부가 정보가 아니라, 기기가 입력을 서버로 보낼지 정하는 기준값이다.",
    ),
    (
        P,
        "그러나 압축한 Z-score 증류 모델의 확신도를 전송 기준으로 쓰는 데에는 두 가지 문제가 있다. 첫째, 현대 "
        "신경망이 출력하는 확신도는 실제 정확도와 어긋나기 쉽고{guo}, 이 어긋남은 전송 판단의 품질을 떨어뜨린다"
        "{pacheco}. 양자화 비트를 낮추면 보정 오차가 커지고{kuang}, 확신도가 낮은 예측일수록 양자화 후 결과가 바뀌기 "
        "쉽다는 보고도 있다{xiaq}. 둘째, Z-score 증류에서 표준화한 로짓은 원래 로짓에 양수를 곱하거나 상수를 더해도 "
        "변하지 않는다. 그래서 증류 단계에서는 확신도를 좌우하는 학생 로짓의 크기가 정해지지 않으며, 원 논문도 "
        "표준화로 학습한 학생 로짓이 임의의 크기를 가진다고 설명한다{sun}. 크기가 정해지지 않은 로짓 위에서 값의 "
        "범위에 의존하는 양자화가 동작하면, 압축 전후에 학생의 확신도가 어떻게 달라질지 예측하기 어렵다.",
    ),
    (
        P,
        "기존 연구는 증류와 확신도{tcal,luminet}, 양자화와 확신도{kuang,xiaq}, 확신도와 전송 판단{pacheco,choi}을 "
        "각각 다루었다. 그러나 저자들이 조사한 범위에서는 Z-score 증류 학생의 확신도를 양자화 전후로 분석하고 협력 "
        "추론의 전송 판단과 연결한 연구를 확인하지 못하였다. 특히 운영자가 32비트 모델에서 정한 전송 임계값을 양자화 "
        "모델에 그대로 써도 되는지는 실제 배포에서 중요한 문제이지만 충분히 다루어지지 않았다.",
    ),
    (
        P,
        "본 논문은 이 문제를 다루기 위해 Z-score 증류 학생의 확신도를 수식과 실험으로 분석한다. 먼저 증류 손실의 크기 "
        "불변성으로부터, 학생 로짓의 크기를 키우는 기울기가 정답 손실에서만 나온다는 것을 보인다. 이어서 학생을 학습 후 "
        "양자화(PTQ)와 양자화 인식 학습(QAT)으로 8비트와 4비트까지 압축하면서 보정 오차, 정답 구분력, 전송 비율의 "
        "변화를 측정한다. 마지막으로 학습 때와 같이 로짓을 표준화한 뒤 확신도를 읽는 표준화 판독이 32비트 임계값의 "
        "재사용 오차를 줄이는지 비교한다.",
    ),
    (
        P,
        "본 논문의 주요 기여는 다음과 같다. 첫째, 증류 손실의 크기 불변성 때문에 로짓 크기 방향의 기울기가 정답 "
        "손실에서만 나온다는 것을 보이고, 정답 손실 가중치를 조절하는 실험으로 확인한다. 둘째, Z-score 증류 학생의 "
        "보정과 정답 구분력을 PTQ와 QAT의 세 가지 비트 구성에서 측정하고, 양자화가 만든 로짓 변화를 크기, 이동, 나머지 "
        "성분으로 분해한다. 셋째, 판독 방식에 따라 32비트 임계값의 재사용 오차가 어떻게 달라지는지 비교하고, 이 효과가 "
        "Z-score 증류 학생에서 특히 큰지를 표준화만 제거한 대조 모델과 함께 확인한다. 표준화 판독 자체는 기존의 로짓 "
        "정규화 확신도{cattelan}와 같은 계산이며, 본 논문은 새로운 추정기가 아니라 이 판독이 압축된 Z-score 증류 "
        "학생에서 갖는 효과를 분석한다.",
    ),
    (
        P,
        "본 논문의 구성은 다음과 같다. Ⅱ장에서는 지식 증류, 양자화, 확신도 보정과 협력 추론에 관한 연구를 정리한다. "
        "Ⅲ장에서는 분석 구성, 크기 불변성 분석, 양자화 방식, 확신도 판독 방식, 전송 규칙을 설명한다. Ⅳ장에서는 "
        "CIFAR-100 실험 환경과 결과를 제시하고 고찰한다. 마지막으로 Ⅴ장에서 결론과 향후 연구 방향을 제시한다.",
    ),
    (H, "Ⅱ. 관련 연구"),
    (S, "1. 지식 증류와 로짓 표준화"),
    (
        P,
        "지식 증류는 교사의 확률 분포를 학생의 학습 목표로 사용하는 방법이다{hinton}. 이후 로짓 기반 방법은 정답 "
        "클래스와 나머지 클래스의 손실을 분리하거나{dkd} 로짓을 표준화하여{sun} 증류 성능을 높여 왔다. 한편 학생이 "
        "교사의 분포를 충실히 따르지 않는 경우가 많다는 분석도 있다{stanton}. 확신도 측면에서는 교사의 보정 상태가 "
        "증류 성능에 영향을 주고{tcal}, 로짓을 보정하여 증류하면 보정 오차가 줄었다는 보고가 있다{luminet}. 대규모 "
        "비교에서는 증류 계열로 학습한 모델이 불확실성 추정에 유리하다고 보고되었다{galil}. 그러나 이 연구들은 32비트 "
        "모델을 대상으로 하였고, 표준화 증류처럼 학생 로짓의 크기를 정하지 않는 손실이 확신도에 주는 영향은 다루지 "
        "않았다.",
    ),
    (S, "2. 신경망 양자화"),
    (
        P,
        "양자화 연구는 정수 연산 추론{jacob}을 바탕으로 학습 후 양자화와 양자화 인식 학습으로 정리되어 있다{nagel}. "
        "8비트 양자화는 학습 후 적용하는 것만으로도 32비트에 가까운 정확도를 얻는 경우가 많고, 더 낮은 비트에서는 "
        "양자화 오차를 반영한 미세 학습이 도움이 된다{nagel}. 증류와 양자화 인식 학습을 결합한 방법도 제안되었다{qkd}. "
        "국내에서는 가중치 정규화 기반의 학습 후 양자화{swnq}와 혼합 정밀도 양자화{mpq} 연구가 발표되었다. 서베이 "
        "연구는 양자화의 효과가 가중치와 활성값의 분포에 따라 달라진다고 정리하였다{survey}. 그러나 이 연구들은 주로 "
        "정확도를 평가하였고, 증류 방식에 따라 다르게 형성된 로짓의 크기와 확신도를 양자화가 어떻게 바꾸는지는 다루지 "
        "않았다.",
    ),
    (S, "3. 확신도 보정과 협력 추론"),
    (
        P,
        "확신도 보정에는 검증 데이터로 온도 하나를 맞추는 온도 보정이 널리 쓰인다{guo}. 학습 중 로짓의 크기를 고정하면 "
        "과신이 완화되고{logitnorm}, 추론 후 로짓을 p-노름으로 정규화하면 틀린 예측을 거르는 성능이 개선되는 경우가 "
        "있다{cattelan}. 레이블 평활화가 이 성능을 해치며 로짓 정규화로 회복된다는 분석도 있다{xials}. 또한 보정 오차가 "
        "작아져도 맞은 예측과 틀린 예측의 구분은 나아지지 않을 수 있으므로{zhu}, 연구자는 보정 오차와 구분력을 함께 "
        "평가해야 한다. 협력 추론에서는 보정을 반영해 모델 분할 위치를 정하는 방법{pacheco}과 최적 신뢰도 임계값을 정하는 "
        "방법{choi,choimec}이 제안되었다. 양자화 모델의 보정을 다룬 연구{kuang,xiaq}도 있으나, 양자화한 뒤 32비트 "
        "임계값을 재사용하는 문제는 다루지 않았다.",
    ),
    (
        P,
        "{tab:related}은 관련 연구의 주요 분석 대상을 정리한 것이다. 각 요소는 개별적으로 연구되었으나, Z-score 증류, "
        "양자화, 확신도, 전송 판단을 함께 다룬 연구는 저자들이 조사한 범위에서 확인하지 못하였다. 본 논문은 네 요소를 "
        "하나의 실험 구성에서 함께 분석한다는 점에서 기존 연구와 구별된다.",
    ),
    ("ctable", "related", "Main focus of related studies", "관련 연구의 주요 분석 대상", TAB_RELATED_ROWS, [1722, 600, 700, 800, 600]),
    (H, "Ⅲ. 분석 방법"),
    (S, "1. 전체 구성"),
    (
        P,
        "{fig:system}은 본 논문의 분석 구성을 나타낸다. 학습 단계인 {fig:system}(a)에서는 ResNet32x4 교사로 "
        "ResNet8x4 학생을 증류하고, 학습된 학생을 PTQ 또는 QAT로 양자화한다. 추론 단계인 {fig:system}(b)에서는 "
        "IoT 기기의 양자화 학생이 로짓을 출력하고, 판독 모듈이 이 로짓에서 확신도를 계산한다. 기기는 확신도가 임계값 "
        "t 이상이면 자신의 예측을 그대로 쓰고, t보다 낮으면 입력을 교사가 있는 엣지 서버로 보낸다.",
    ),
    F("system", "fig_system.png", "System overview", "시스템 구성"),
    (
        P,
        "이 구성에서 본 논문이 분석하는 대상은 세 가지이다. 첫째, 증류 방식에 따라 학생 로짓의 크기와 확신도가 어떻게 "
        "달라지는지 분석한다(2절, 3절). 둘째, 양자화 비트와 방식에 따라 정확도와 확신도가 어떻게 변하는지 분석한다"
        "(4절). 셋째, 판독 방식에 따라 32비트에서 정한 임계값을 양자화 모델에 재사용할 수 있는지 분석한다(5절, 6절).",
    ),
    (S, "2. 지식 증류와 Z-score 로짓 표준화"),
    (
        P,
        "클래스 수가 C이고 로짓이 z일 때, 온도 T의 softmax 확률은 식 {eq:softmax}과 같다.",
    ),
    E("softmax"),
    (
        P,
        "정답 클래스가 y일 때 교차 엔트로피 손실은 식 {eq:ce}이다. 위 첨자 s와 t는 각각 학생과 교사를 뜻한다.",
    ),
    E("ce"),
    (
        P,
        "표준 지식 증류는 같은 온도를 적용한 교사 분포와 학생 분포의 KL 발산을 식 {eq:kd}, {eq:kl}과 같이 "
        "최소화한다{hinton}. 이 손실은 두 분포가 같아질 때 최소가 되므로, 학생 로짓의 크기도 교사에 맞춰진다.",
    ),
    E("kd"),
    E("kl"),
    (
        P,
        "Z-score KD는 로짓의 평균과 표준편차를 식 {eq:musigma}와 같이 샘플마다 구한다{sun}.",
    ),
    E("musigma"),
    (
        P,
        "표준화 연산 Z는 식 {eq:zop}이고, 전체 손실은 식 {eq:zloss}와 같다. 여기서 α와 β는 가중치, τ는 base "
        "temperature이며, P와 Q는 각각 교사와 학생의 표준화 로짓에 온도 τ를 적용한 확률이다.",
    ),
    E("zop"),
    E("zloss"),
    (S, "3. 크기 불변성과 로짓 기울기"),
    (
        P,
        "임의의 양수 a와 실수 b에 대해 식 {eq:inv}가 성립한다. 1은 모든 원소가 1인 벡터이다.",
    ),
    E("inv"),
    (
        P,
        "식 {eq:zloss}의 증류 항을 g(z)라 하면 g(az+b1)=g(z)이다. 이 식의 양변을 a에 대해 a=1에서, b에 대해 b=0에서 "
        "미분하면 식 {eq:orth}를 얻는다. 즉 증류 항의 기울기는 로짓 벡터와 상수 벡터에 모두 직교한다.",
    ),
    E("orth"),
    (
        P,
        "정답 손실의 기울기는 p(z,1)에서 정답 원-핫 벡터를 뺀 것이므로, 전체 손실 기울기의 로짓 방향 성분은 식 "
        "{eq:grad}와 같이 정답 손실에서만 나온다.",
    ),
    E("grad"),
    (
        P,
        "정답 로짓이 확률 가중 평균보다 크면 식 {eq:grad}는 음수이므로 경사 하강은 로짓을 키우며, 그 세기는 α에 "
        "비례한다. 반대 방향으로는 가중치 감쇠가 로짓을 줄인다. 여기까지는 수식에서 바로 따라 나온다. 이로부터 본 "
        "논문은 다음 가설을 세운다. α가 작으면 학생 로짓이 작게 남아 확신도가 정확도와 크게 어긋나며, 로짓의 크기를 "
        "제거하고 읽은 확신도는 양자화에 따른 변화에 덜 민감하다. Ⅳ장에서 정답 손실 가중치를 바꾸는 실험으로 이 가설을 "
        "확인한다.",
    ),
    (S, "4. 양자화"),
    (
        P,
        "활성값은 텐서별 비대칭 양자화를 사용한다. 비트 수가 b일 때 간격 s와 영점 p는 식 {eq:actscale}, 양자화 후 "
        "복원한 값은 식 {eq:actq}이다{jacob}. ⌊·⌉는 반올림을 뜻한다.",
    ),
    E("actscale"),
    E("actq"),
    (P, "가중치는 출력 채널 c마다 식 {eq:wscale}, {eq:wq}와 같이 대칭 양자화한다."),
    E("wscale"),
    E("wq"),
    (
        P,
        "PTQ는 학습이 끝난 모델에 식 {eq:actscale}-{eq:wq}를 적용한다. QAT는 순전파에서 이 연산을 모의하고, "
        "역전파에서는 반올림을 건너뛰는 식 {eq:ste}의 근사를 사용한다. 1[·]은 지시 함수이다.",
    ),
    E("ste"),
    (
        P,
        "비트 구성은 가중치(w)와 활성값(a)의 비트 수에 따라 w8a8, w4a8, w4a4로 표기한다. 첫 층, 마지막 층, 출력 "
        "로짓은 8비트로 두고 배치 정규화 계수는 32비트로 둔다.",
    ),
    (S, "5. 확신도 판독 방식"),
    (
        P,
        "기본 판독(MSP)은 식 {eq:msp}와 같이 softmax 확률의 최댓값을 쓴다. 온도 보정(MSP+TS)은 식 {eq:ts}와 같이 "
        "보정용 데이터의 음의 로그 가능도가 최소가 되는 온도를 구하여 적용한다{guo}.",
    ),
    E("msp"),
    E("ts"),
    (
        P,
        "표준화 판독(Std.)은 학습 때와 같이 표준화한 로짓에서 식 {eq:std}로 확신도를 구한다. τ는 보정용 데이터에서 "
        "같은 기준으로 정한다.",
    ),
    E("std"),
    (
        P,
        "식 {eq:zop}의 σ를 노름으로 쓰면 식 {eq:norm2}가 성립하며, τ'은 τ를 (C−1)의 제곱근으로 나눈 값이다. 즉 "
        "표준화 판독은 중심화한 2-노름 정규화이며, p를 보정용 데이터에서 고르는 MaxLogit-pNorm(pNorm, 식 {eq:pnorm})과 "
        "가까운 형태이다{cattelan}.",
    ),
    E("norm2"),
    E("pnorm"),
    (
        P,
        "양자화 후의 로짓을 크기 a, 이동 b, 나머지 오차 e로 나누면 식 {eq:inv}로부터 식 {eq:affine}을 얻는다. 따라서 "
        "표준화 판독은 a와 b의 영향을 받지 않고, a만큼 줄어든 나머지 오차에만 영향을 받는다.",
    ),
    E("affine"),
    (S, "6. 협력 추론과 전송 규칙"),
    (
        P,
        "기기의 모델 m이 낸 확신도가 임계값 t보다 낮으면 기기는 입력을 서버로 보낸다. 입력이 N개일 때 전송 비율은 "
        "식 {eq:ratio}, 시스템 정확도는 식 {eq:sysacc}이다. h는 예측이 맞으면 1, 틀리면 0이고, 위 첨자 T는 서버의 "
        "교사를 뜻한다.",
    ),
    E("ratio"),
    E("sysacc"),
    (
        P,
        "목표 전송 비율 r*에 대한 임계값은 식 {eq:quantile}과 같이 보정용 데이터 확신도의 분위수로 정한다. 임계값 "
        "재설정은 평가 대상 모델에서 식 {eq:quantile}을 다시 계산하는 것이다. 임계값 재사용은 32비트 모델에서 구한 "
        "임계값과 판독 설정을 양자화 모델 q에 그대로 적용하는 것이며, 이때의 편차는 식 {eq:dev}이다. 이 편차는 선택적 "
        "분류에서 받아들이는 입력의 비율인 포함률(coverage){cattelan}이 목표에서 벗어난 정도와 크기가 같다.",
    ),
    E("quantile"),
    E("dev"),
    (S, "7. 분석 절차"),
    (
        P,
        "분석 절차는 다음과 같다. 먼저 네 가지 학생 모델을 32비트로 학습하고 정확도, 확신도, 로짓 크기를 측정한다. "
        "다음으로 각 모델을 w8a8, w4a8, w4a4로 양자화하고 같은 지표를 다시 측정하며, 양자화 전후의 로짓 변화를 크기, "
        "이동, 나머지 성분으로 분해한다. 마지막으로 보정용 데이터에서 32비트 모델로 임계값을 정한 뒤, 그 값을 양자화 "
        "모델에 그대로 적용하여 전송 비율의 편차와 시스템 정확도를 판독 방식별로 비교한다.",
    ),
    (H, "Ⅳ. 실험 결과 및 고찰"),
    (S, "1. 데이터셋 및 실험 환경"),
    (
        P,
        "본 논문은 CIFAR-100 데이터셋으로 분석을 수행하였다{kriz}. CIFAR-100은 100개 클래스의 32×32 컬러 영상으로 "
        "구성되며, 학습 영상 50,000장과 시험 영상 10,000장을 포함한다. 교사로는 ResNet 계열{he}의 ResNet32x4를, "
        "학생으로는 ResNet8x4를 사용하였다.",
    ),
    (
        P,
        "비교 모델은 증류 없이 학습한 모델(Scratch), 표준 증류 모델(KD), 표준화만 제거한 대조 모델(KD w/o std.), "
        "Z-score 증류 모델(Z-KD)이다. 대조 모델은 Z-KD와 손실 가중치와 온도가 같고 표준화만 하지 않으므로, 두 모델의 "
        "차이는 표준화의 효과로 해석할 수 있다. 학습 설정은 {tab:settings}와 같다.",
    ),
    T("settings", "실험 설정", "Experimental settings"),
    (
        P,
        "시험 영상 10,000장 중 5,000장은 온도, p, 임계값을 정하는 보정용 데이터로 쓰고, 나머지 5,000장에서 보정과 "
        "전송 지표를 평가하였다. 정확도는 10,000장 전체에서 측정하였다. 모든 모델은 3개의 난수 초기값(seed)으로 "
        "학습하였다. 또한 Z-KD의 정답 손실 가중치 α를 0.1, 0.5, 1.0으로, base temperature를 1, 2, 3, 4로 바꾸어 "
        "평가하였다. QAT 중 증류의 영향을 분리하기 위해, Z-KD 모델을 정답 손실만으로 미세 학습한 QAT도 추가하였다.",
    ),
    (
        P,
        "{tab:size}는 교사와 학생 모델의 크기와 연산량으로, 모델 정의에서 계산한 값이다. 학생은 교사보다 파라미터가 "
        "6.0배, 곱셈-덧셈 연산(MAC)이 6.1배 적다. 학생을 4비트 가중치로 표현하면 크기는 32비트의 13% 수준이 된다.",
    ),
    T(
        "size",
        "교사와 학생 모델의 크기와 연산량",
        "Size and computation of the teacher and student",
    ),
    (S, "2. 성능 평가 지표"),
    (
        P,
        "분류 성능은 Top-1 정확도로 평가하였다. 보정 정도는 식 {eq:ece}의 기대 보정 오차(ECE)로 측정하였다{guo}. "
        "확신도를 15개 구간으로 나누고, Bₘ은 구간 m의 표본 집합, aₘ과 cₘ은 그 구간의 정확도와 평균 확신도이다.",
    ),
    E("ece"),
    (
        P,
        "ECE만으로는 맞은 예측과 틀린 예측이 얼마나 잘 구분되는지 알 수 없으므로{zhu}, 식 {eq:auroc}의 AUROC를 함께 "
        "보고한다. 협력 추론의 성능은 식 {eq:dev}의 전송 비율 편차와 식 {eq:sysacc}의 시스템 정확도로 평가하였다.",
    ),
    E("auroc"),
    (
        P,
        "양자화가 로짓을 어떻게 바꾸는지는 샘플마다 식 {eq:fit}의 일차식을 맞추어 분석하였다. 식 {eq:eta}의 η는 "
        "양자화로 생긴 로짓 변화 중 크기와 이동으로 설명되는 비율이다.",
    ),
    E("fit"),
    E("eta"),
    (S, "3. 32비트 모델의 정확도와 확신도"),
    (
        P,
        "{tab:fp32}는 32비트 모델의 결과이다. Z-KD의 정확도는 76.6%로 Scratch, KD, 대조 모델보다 각각 4.1%p, "
        "3.3%p, 2.4%p 높았다. 그러나 평균 확신도는 4.8%에 불과하여 ECE가 71.8%에 이르렀다. Z-KD의 로짓 표준편차는 "
        "0.16으로 대조 모델(3.12)의 약 20분의 1이었다. 대조 모델은 평균 확신도가 80.6%, ECE가 6.4%이므로, 이 차이는 "
        "증류 가중치가 아니라 표준화에서 비롯한다. 반면 Z-KD의 AUROC는 86.4%로 네 모델 중 가장 높았다.",
    ),
    T(
        "fp32",
        "32비트 모델의 정확도(%), ECE(%), 평균 확신도(%), AUROC(%), 로짓 표준편차",
        "Accuracy, ECE, mean confidence, AUROC (%), and logit std. of FP32 models",
    ),
    (
        P,
        "이러한 결과는 Z-KD가 맞은 예측과 틀린 예측의 순서는 잘 가르지만, 확신도의 값 자체는 정확도와 맞지 않는다는 "
        "것을 보여준다. 즉 Z-KD의 문제는 순위 정보의 손실이 아니라 확신도의 크기에 있다.",
    ),
    (
        P,
        "{tab:readout}는 판독 방식별 결과이다. Z-KD의 ECE는 온도 보정으로 3.6%, 표준화 판독으로 1.4%까지 낮아졌다. "
        "따라서 Z-KD의 큰 ECE는 대부분 확신도의 크기 문제이며, 판독 단계에서 해결할 수 있다. 표준 KD는 표준화 판독의 "
        "ECE(4.1%)가 온도 보정(2.4%)보다 커서, 표준화 판독의 이점은 학습에 표준화를 쓴 모델에서 나타났다. AUROC는 "
        "판독 방식에 따른 차이가 0.3%p 이내였다.",
    ),
    T(
        "readout",
        "판독 방식별 ECE(%) / AUROC(%) (FP32)",
        "ECE / AUROC (%) by readout (FP32)",
    ),
    (S, "4. 정답 손실 가중치와 온도의 영향"),
    (
        P,
        "{fig:mechanism}는 Z-KD의 정답 손실 가중치 α에 따른 변화이다. α를 0.1에서 0.5, 1.0으로 올리면 로짓 "
        "표준편차는 0.16에서 0.55, 0.96으로, 평균 확신도는 4.8%에서 18.4%, 38.2%로 증가하였다. ECE는 71.8%에서 "
        "37.1%로 줄었으나, 정확도는 76.6%에서 75.3%로 낮아졌다. 이 결과는 로짓의 크기를 키우는 힘이 α에 비례한다는 "
        "식 {eq:grad}의 분석과 일치한다. 다만 α를 키워 보정을 개선하면 Z-score 증류의 정확도 이득이 일부 줄어든다.",
    ),
    F(
        "mechanism",
        "fig_mechanism.png",
        "Logit std., mean confidence, and accuracy by cross-entropy weight",
        "정답 손실 가중치에 따른 로짓 표준편차, 평균 확신도, 정확도",
    ),
    (
        P,
        "{tab:temp}는 base temperature τ에 따른 결과이다. 정확도는 τ=2에서 가장 높았고 τ에 따라 최대 0.8%p 차이가 "
        "났다. 반면 평균 확신도의 차이는 0.5%p에 그쳤다. 표준화한 로짓에 적용하는 온도는 학생 로짓의 크기를 정하지 "
        "않기 때문이다.",
    ),
    T(
        "temp",
        "Base temperature에 따른 Z-KD 결과 (FP32)",
        "Results of Z-KD by base temperature (FP32)",
    ),
    (S, "5. 양자화에 따른 정확도와 보정"),
    (
        P,
        "{tab:quant}와 {fig:bits}은 양자화 결과이다. w8a8에서는 모든 모델의 정확도 감소가 0.4%p 이내였다. w4a8의 "
        "PTQ는 Z-KD의 정확도를 6.5%p 낮추었으나, QAT는 감소를 1.1%p로 줄였다. w4a4에서는 PTQ의 감소가 18.0%p로 "
        "커서, 재학습 없이 활성값까지 4비트로 줄이기는 어렵다. Z-KD는 모든 구성에서 정확도가 가장 높게 유지되었다.",
    ),
    T(
        "quant",
        "양자화 모델의 정확도(%), ECE(%), AUROC(%) (3개 seed 평균)",
        "Accuracy, ECE, and AUROC (%) of quantized models (mean of three seeds)",
    ),
    F(
        "bits",
        "fig_bits.png",
        "Accuracy and AUROC by bit setting",
        "비트 구성에 따른 정확도와 AUROC",
    ),
    (
        P,
        "보정 측면에서 KD, 대조 모델, Scratch는 비트가 낮아질수록 대체로 ECE가 증가하였다. 반대로 Z-KD의 ECE는 "
        "71.8%(FP32)에서 53.2%(w4a4 PTQ)로 감소하였다. 이는 보정이 좋아진 것이 아니라, 확신도는 낮은 값에 머문 채 "
        "정확도가 떨어져 둘의 간격이 줄었기 때문이다. 따라서 ECE 하나만으로 양자화 전후의 신뢰도를 비교하면 잘못 "
        "판단할 수 있다. AUROC는 모든 모델에서 비트가 낮을수록 감소하였다.",
    ),
    (
        P,
        "QAT에서 증류 손실 없이 정답 손실만 사용하면 Z-KD의 정확도는 w4a8에서 74.4%, w4a4에서 71.1%로, 증류를 "
        "유지한 경우(75.5%, 73.0%)보다 낮았다. 즉 저비트 QAT에서도 교사의 증류 신호는 정확도 회복에 도움이 된다.",
    ),
    (S, "6. 양자화에 따른 로짓 변화의 분해"),
    (
        P,
        "{tab:affine}은 QAT 모델의 로짓 변화를 식 {eq:fit}, {eq:eta}로 분해한 결과이다. 비트가 낮아질수록 a의 평균이 "
        "1에서 멀어지고 샘플 간 편차가 커졌다. Z-KD는 w4a8에서 a의 평균이 1.18, 표준편차가 0.15였고, 로짓 변화의 57%가 "
        "크기와 이동으로 설명되었다. 이 비율은 표준 KD의 해당 값(31%)보다 크다. 식 {eq:affine}에 따라 이 성분은 표준화 "
        "판독에서 제거되므로, 표준화 판독의 효과는 Z-KD에서 더 클 것으로 예상할 수 있다.",
    ),
    T(
        "affine",
        "샘플별 일차식으로 분해한 로짓 변화 (QAT)",
        "Per-sample affine decomposition of logit change (QAT)",
    ),
    (S, "7. 전송 판단"),
    (
        P,
        "{tab:reuse}와 {fig:offload}는 32비트의 임계값을 재사용한 결과이며, 목표 전송 비율 r*는 20%이다. Z-KD를 "
        "w4a8로 양자화하면 MSP의 전송 비율은 14.8%p 늘어, 목표인 20%가 아니라 34.8%의 입력이 전송되었다. 온도 보정을 "
        "해도 편차는 9.6%p였다. 표준화 판독의 편차는 2.1%p로, pNorm과 함께 가장 작았다.",
    ),
    T(
        "reuse",
        "임계값 재사용 시 전송 비율 편차(%p) / 시스템 정확도(%) (QAT, r*=20%)",
        "Offloading ratio deviation (%p) / system accuracy (%) with the reused threshold (QAT, r*=20%)",
    ),
    F(
        "offload",
        "fig_offload.png",
        "Offloading ratio deviation by readout and bit setting",
        "판독 방식과 비트 구성에 따른 전송 비율 편차",
    ),
    (
        P,
        "표준화 판독이 온도 보정보다 줄인 편차는 w4a8에서 KD 0.4%p, 대조 모델 0.6%p, Z-KD 7.5%p였다. 효과가 "
        "Z-score 증류 학생에 집중되므로, 표준화 판독이 모든 모델에 똑같이 유리한 것은 아니다. 로짓이 매우 작은 "
        "Z-KD에서는 같은 크기의 양자화 오차도 원래 확신도의 값을 크게 흔드는 것으로 해석된다.",
    ),
    (
        P,
        "{tab:reuse}에서 편차가 큰 설정은 시스템 정확도가 높게 보일 수 있다. 이는 기기가 서버로 더 많은 입력을 보냈기 "
        "때문이며, 통신 예산을 넘긴 결과이다. 공정한 비교를 위해 {tab:refit}은 모델마다 임계값을 다시 정해 전송 "
        "비율을 20%로 맞춘 결과이다. Z-KD의 시스템 정확도는 FP32에서 80.2%, w4a8에서 79.2%, w4a4에서 77.4%로 모든 "
        "구성에서 가장 높았다. 즉 임계값을 다시 정할 수 있다면 Z-KD의 순위 정보는 압축 후에도 유용하다.",
    ),
    T(
        "refit",
        "임계값을 다시 정한 경우의 시스템 정확도(%) (Std., r*=20%)",
        "System accuracy (%) with re-fitted thresholds (Std., r*=20%)",
    ),
    (
        P,
        "목표 전송 비율을 10%, 20%, 30%로 바꾸어도 경향은 같았다. Z-KD w4a8에서 온도 보정의 편차는 각각 6.0, 9.6, "
        "11.8%p였고, 표준화 판독의 편차는 1.3, 2.1, 2.6%p였다.",
    ),
    (
        P,
        "{fig:reliability}는 Z-KD의 신뢰도 곡선이다. MSP에서는 표본의 95% 이상이 확신도 0.1 미만 구간에 몰리지만, 그 "
        "구간의 정확도는 약 75%이다. 확신도 값이 좁은 구간에 몰려 있으므로 임계값이 조금만 달라져도 전송 비율이 크게 "
        "변한다. 표준화 판독은 확신도를 전체 구간에 펼치고 대각선에 가깝게 만들며, w4a8에서도 이 모양이 유지된다.",
    ),
    F(
        "reliability",
        "fig_reliability.png",
        "Reliability diagrams of Z-KD by readout",
        "Z-KD의 판독 방식별 신뢰도 곡선",
    ),
    (S, "8. 기존 방법과의 비교"),
    (P, "{tab:compare}은 Z-score 증류 학생에 기존 판독 방식과 본 논문의 표준화 판독을 적용한 결과를 정리한 것이다. "
        "기존 연구와 비교하여 본 논문이 바꾼 점은 두 가지이다. 첫째, 확신도를 softmax 확률이나 온도 보정 확률로 읽는 "
        "대신, 학습에서 쓴 표준화를 추론에도 그대로 적용하여 읽는다. 둘째, 확신도의 품질을 32비트 모델에서만 평가하지 "
        "않고, 32비트에서 정한 임계값을 양자화 모델에 재사용하는 배포 조건에서 평가한다."),
    ("ctable", "compare", "Comparison of readouts for the Z-KD student (QAT, r*=20%)",
     "Z-KD 학생에 대한 판독 방식 비교 (QAT, r*=20%)", TAB_COMPARE_ROWS, [1500, 900, 1000, 1022]),
    (P, "그 결과 표준화 판독은 널리 쓰이는 온도 보정{guo}보다 32비트 ECE를 3.6%에서 1.4%로 낮추었고, 전송 비율 편차를 "
        "w4a8에서 9.6%p에서 2.1%p로, w4a4에서 19.3%p에서 5.2%p로 줄였다. 로짓 정규화의 p를 보정용 데이터에서 고르는 "
        "pNorm{cattelan}은 표준화 판독과 비슷한 편차(2.0%p, 5.0%p)를 보였다. 표준화 판독은 p를 고르는 단계 없이 학습 때 "
        "쓴 연산을 그대로 재사용하므로, 기기에 추가되는 계산이 학습 과정과 일치한다는 장점이 있다. 한편 Z-score 증류 "
        "학생은 표준 증류 학생보다 32비트 정확도가 3.3%p 높았고, 임계값을 다시 정한 경우의 시스템 정확도도 모든 비트 "
        "구성에서 가장 높았다({tab:refit}). 즉 본 논문의 판독 방식을 함께 쓰면 Z-score 증류의 정확도 이득을 유지하면서 "
        "압축 후 전송 비율도 목표 가까이 지킬 수 있다."),
    (S, "9. 종합 고찰"),
    (
        P,
        "실험 결과를 종합하면, Z-score 증류 학생은 32비트와 양자화 구성 모두에서 정확도와 정답 구분력이 가장 높았지만, "
        "softmax 확신도의 값은 정확도와 크게 어긋났다. 이 어긋남은 32비트 임계값을 양자화 모델에 재사용할 때 전송 "
        "비율의 큰 편차로 이어졌다. 반면 학습 때와 같이 로짓을 표준화하여 확신도를 읽으면 보정 오차와 전송 비율 "
        "편차가 모두 줄었다.",
    ),
    (
        P,
        "이 결과는 두 가지 측면에서 해석할 수 있다. 첫째, Z-score 증류의 증류 항은 로짓 크기 방향으로 기울기를 주지 "
        "않으므로, 학생 로짓의 크기는 가중치가 작은 정답 손실에 의해서만 정해진다. 정답 손실 가중치를 키우면 로짓 "
        "표준편차와 평균 확신도가 함께 증가한 {fig:mechanism}의 결과는 이 분석과 일치한다. 둘째, 양자화는 로짓에 크기와 "
        "이동의 변화를 더하는데, Z-score 증류 학생에서는 이 성분의 비중이 표준 증류 학생보다 컸다({tab:affine}). 표준화 "
        "판독은 식 {eq:affine}과 같이 크기와 이동을 제거하므로, 이 판독의 효과가 Z-score 증류 학생에서 크게 나타난 "
        "것으로 해석된다.",
    ),
    (
        P,
        "이로부터 다음과 같은 배포 지침을 얻을 수 있다. 첫째, Z-score 증류 모델의 softmax 값을 그대로 확신도로 쓰면 "
        "안 된다. 운영자가 절대 임계값(예: 확신도 0.8 미만이면 전송)을 사용하면 거의 모든 입력이 전송된다. 둘째, "
        "압축한 뒤 임계값을 다시 정할 수 없는 환경에서는 표준화 판독이 전송 비율을 지키는 데 유리하다. 셋째, 압축 후 "
        "보정을 점검할 때는 ECE와 함께 AUROC와 실제 전송 비율을 확인해야 한다. 반대로 운영자가 모델마다 임계값을 다시 "
        "정하고 전송 비율을 고정한다면, 전송 대상은 확신도의 순서로만 정해지므로 ECE가 커도 전송 결과는 달라지지 "
        "않는다. 따라서 본 논문의 지침은 32비트에서 정한 값을 그대로 배포하거나, 기기마다 보정 데이터를 확보하기 "
        "어려운 경우에 의미를 갖는다.",
    ),
    (
        P,
        "다만 본 논문은 교사-학생 한 쌍과 CIFAR-100 한 데이터셋으로 분석하였으므로, 다른 구조와 데이터셋에서 같은 "
        "크기의 효과가 나타나는지는 추가 검증이 필요하다. 또한 보정용 데이터는 시험 데이터에서 분리하였고, 양자화는 "
        "32비트 연산으로 모의하였으므로 정수 연산 장치의 반올림 방식과 다를 수 있다. 서버 모델은 항상 사용할 수 있다고 "
        "가정하였으며, 무선 채널의 손실과 지연은 고려하지 않았다. 그리고 실제 기기에서의 추론 지연, 에너지 소비, "
        "표준화 판독에 드는 추가 연산 비용은 본 연구에서 측정하지 않았다. 이러한 분석은 결과의 일반성과 실용성을 "
        "검증하기 위한 후속 과제로 남는다.",
    ),
    (H, "Ⅴ. 결   론"),
    (
        P,
        "본 논문은 Z-score 로짓 표준화 지식 증류의 손실이 학생 로짓의 크기와 이동을 제약하지 않는다는 성질에서 출발하여, "
        "로짓 크기 방향의 기울기가 정답 손실에서만 나온다는 것을 수식으로 보였다. 이어서 이 학생을 PTQ와 QAT로 8비트와 "
        "4비트까지 양자화했을 때의 정확도, 확신도, 협력 추론의 전송 판단을 분석하고, 확신도를 읽는 세 가지 판독 방식을 "
        "비교하였다.",
    ),
    (
        P,
        "CIFAR-100 실험에서 Z-score 증류 학생은 76.6%의 정확도와 86.4%의 AUROC로 비교 모델 중 가장 높은 성능을 "
        "보였지만, 평균 확신도가 4.8%인 심한 과소 확신을 보였다. 이 학생의 ECE는 온도 보정으로 3.6%, 표준화 판독으로 "
        "1.4%까지 낮아졌다. 또한 정답 손실 가중치를 0.1에서 1.0으로 키우면 평균 확신도가 38.2%까지 증가하여, 로짓 "
        "크기가 정답 손실에 의해 정해진다는 분석을 뒷받침하였다.",
    ),
    (
        P,
        "양자화 실험에서 w8a8의 정확도 감소는 모든 모델에서 0.4%p 이내였고, w4a8에서는 QAT가 Z-score 증류 학생의 "
        "정확도 감소를 1.1%p로 줄였다. 32비트에서 정한 임계값을 w4a8 모델에 재사용하면 전송 비율이 온도 보정 판독에서 "
        "9.6%p 벗어났으나, 표준화 판독에서는 2.1%p로 줄었다. 따라서 Z-score 증류 모델을 압축하여 협력 추론에 사용할 "
        "때는 학습 때와 같이 로짓을 표준화하여 확신도를 읽고, 압축 후 실제 전송 비율을 확인하는 것이 바람직하다.",
    ),
    (
        P,
        "향후 연구에서는 (1) 다른 데이터셋과 교사-학생 구조에서 같은 효과가 나타나는지 검증하고, (2) 실제 정수 연산 "
        "하드웨어에서 추론 지연, 에너지 소비, 표준화 판독의 연산 비용을 측정하며, (3) 무선 채널의 손실과 지연을 포함한 "
        "협력 추론 환경에서 전송 정책을 평가하고, (4) 학습 단계에서 로짓 크기를 함께 정하여 정확도와 보정을 동시에 "
        "확보하는 증류 방법으로 확장할 계획이다.",
    ),
]

AUTHORS = [  # Korean name, English name
    ("장 현 석", "Hyeonseok Jang"),
    ("이 서 영", "Seoyoung Lee"),
    ("강 지 수", "Jisu Kang"),
]
AFFIL = (
    "* Undergraduate Student, Dept. of Computer Engineering, Hanbat National University"
)
# The e-mail is kept out of the public repository: set IKEEE_CORRESP_EMAIL when building the submission copy.
_MAIL = os.environ.get("IKEEE_CORRESP_EMAIL", "")
CORRESP = "Hyeonseok Jang(E-mail：%s)" % _MAIL if _MAIL else "Hyeonseok Jang"
BIOS = [
    (
        "Hyeonseok Jang",
        "2022~Present：BS student, Dept. of Computer Engineering, Hanbat National University.",
    ),
    (
        "Seoyoung Lee",
        "2024~Present：BS student, Dept. of Computer Engineering, Hanbat National University.",
    ),
    (
        "Jisu Kang",
        "2024~Present：BS student, Dept. of Computer Engineering, Hanbat National University.",
    ),
]
