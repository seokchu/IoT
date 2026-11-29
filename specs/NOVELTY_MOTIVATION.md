# 새로움(Novelty)과 연구 동기 조사 (2026-11-26)

> 2026-11-27: 새로움 판단과 서론 방향의 최신판은 `RESEARCH_DESIGN.md`다. "평가 지표의 새로움"은 철회했다.

## 조사 방법과 한계
- 대상: 한국통신학회논문지(학술지, ISSN 1226-4717)의 2018~2026년 서지. OpenAlex에서 2,257건을 받았고 2,164건에 초록이 있다.
- 방법: 2,257건 전체를 제목·초록 키워드로 검색한 뒤, 관련도가 높은 100편을 골라 초록 발췌(앞·뒤 부분)를 읽었다. 핵심 논문 약 10편은 초록 전체를 읽었다.
- 한계: **본문은 읽지 않았다.** 초록에 없고 본문에만 있는 내용은 놓칠 수 있다. OpenAlex 목록이 학회 목록과 완전히 같은지는 확인하지 않았다.
- 국외: arXiv 검색 6건, 웹 검색 3건. IEEE Xplore 직접 검색은 하지 않았다.

## 한국통신학회논문지에서 확인한 것
| 항목 | 결과 |
|---|---|
| 신경망 양자화가 주제 | 3편: SWNQ(2021), 혼합 정밀도 양자화(2026), 양자화 소형 언어 모델 분석(2025) |
| 지식 증류 | 3편: MG-AD(2026), DeiT 변조 인식(2025), Text-to-SQL(2025). 모두 성능을 올리는 도구로 사용 |
| 지식 증류와 양자화를 함께 분석 | 키워드 검색에서 0편 |
| 신뢰도 보정(ECE, 과신, 온도 보정) | 키워드 검색에서 0편 |
| 신뢰도 임계값으로 엣지 서버에 넘기기 | 2편: Choi(2025), Choi(2026) |

## 새로움 판단
- 새로움의 대상은 **아직 정하지 않았다**. 후보는 방법론, 평가 지표, 관점, 구조, 관계다.
  - 관계: Z-score 표준화의 크기 불변성 → 신뢰도 보정 → 양자화 → 협력 추론의 전송 판단. 이 관계를 분석한 연구를 조사 범위에서 찾지 못했다.
  - 평가 지표: 한 모델에서 정한 전송 기준을 압축 모델에 적용할 때의 전송 비율·정확도 편차. 비슷한 기존 지표는 아직 조사하지 않았다.
  - 방법론: 학생 로짓 크기를 제약하는 항 추가. 비슷한 기존 방법은 아직 조사하지 않았다.
- 주의: 전송 비율을 고정하고 모델마다 기준을 다시 잡으면 확신도의 순서만 영향을 준다. 따라서 ECE 차이만으로 전송 판단이 나빠진다고 말할 수 없다.
- 실질적 기여의 크기는 분석 결과가 설계자의 판단(경량 모델 선택, 임계값 설정, 보정 절차)을 바꾸는지에 달려 있다. 결과는 아직 없다.
- 이미 알려진 것: 양자화(특히 4비트)에서 보정 악화(Kuang & Wong, arXiv:2309.13866). 교사 보정과 증류의 관계(arXiv:2508.20224). Z-score 원 논문(arXiv:2403.01427) 본문에는 ECE·quantization 단어가 없다.
- 주의할 선행연구: arXiv:2604.26857(2026, 프리프린트)은 객체 검출에서 증류의 "calibration"이 INT8 후에도 유지된다고 보고한다. 이 논문의 calibration은 정밀도(precision) 중심 의미여서 ECE 연구와 다르다.
- 게재 가능성은 판단하지 않는다. "최초"라고 쓰지 않는다.

## 새로움 보강안 (추천 순)
1. **오프로딩 모의실험**: 기기(학생)의 확신도가 임계값보다 낮으면 서버(교사)에 넘긴다. 32비트에서 정한 임계값을 양자화 모델에 그대로 쓸 때 서버 전송 비율과 전체 정확도가 얼마나 변하는지 잰다. 저장한 로짓만 있으면 되어 추가 학습이 없다. 전송 지연은 모델링하지 않으면 주장하지 않는다.
2. **하드웨어에 맞춘 4비트**: 가중치 4비트 + 활성값 8비트(W4A8)를 주 설정으로 추가하고, 둘 다 4비트(W4A4)는 한계 시험으로 둔다.
3. **온도 보정 재사용**: 32비트에서 구한 온도를 양자화 모델에 그대로 쓸 때와 다시 구할 때를 비교한다.
4. (비용 큼) 두 번째 데이터셋 또는 교사-학생 쌍 추가.

## 왜 이 연구를 하는가 (논리 사슬과 근거)
| 단계 | 주장 | 근거 |
|---|---|---|
| 1 | IoT 말단 기기에서 직접 추론하면 지연과 통신 에너지를 줄일 수 있다 | CMSIS-NN, arXiv:1801.06601 |
| 2 | 마이크로컨트롤러의 메모리는 휴대전화보다 2~3자릿수 작다 | MCUNet, arXiv:2007.10319 |
| 3 | 작은 모델 구조(증류)와 적은 비트(양자화)로 줄인다 | Hinton, arXiv:1503.02531 / Jacob, arXiv:1712.05877 |
| 4 | 32→8비트는 텐서 저장량 1/4, 행렬곱 연산 비용 이론상 1/16 | Nagel 백서, arXiv:2106.08295 서론 |
| 5 | 기기는 답뿐 아니라 확신도도 쓴다(조기 종료, 서버로 넘기기) | BranchyNet 1709.01686, DDNN 1709.01921, Choi 10.7840/kics.2025.50.2.253, 10.7840/kics.2026.51.2.312 |
| 6 | 현대 신경망의 확신도는 잘 맞지 않고, 이는 오프로딩 판단을 해친다 | Guo, arXiv:1706.04599 / Pacheco, arXiv:2010.16335 |
| 7 | 양자화 비트가 낮을수록 보정이 나빠진다 | Kuang & Wong, arXiv:2309.13866 (초록) |
| 8 | Z-score 증류는 로짓 크기를 제약하지 않는다. 보정에 미치는 영향은 **가설**이다 | Sun, arXiv:2403.01427 + 수식 |

## 왜 8비트와 4비트인가
- 8비트: TensorFlow Lite for Microcontrollers의 정수 규격을 CMSIS-NN이 따른다. 학습 후 양자화만으로 대부분 32비트에 가까운 정확도가 나온다고 보고된다(Nagel 백서).
- 4비트: CMSIS-NN은 **가중치 int4 + 활성값 int8**을 지원한다. ST Neural-ART NPU도 w4a8을 지원한다(합성곱·완전연결 층). 낮은 비트에서는 양자화 인식 학습이 도움이 된다(Nagel 백서).
- 따라서 명세서 001의 "4비트 = 가중치와 활성값 모두 4비트"는 위 하드웨어 지원 형태와 다르다.
- 8과 4가 유일한 선택은 아니다. 16비트와 2비트 이하는 이번 범위에서 제외한다.
- 출처: https://github.com/ARM-software/CMSIS-NN , https://stedgeai-dc.st.com/assets/embedded-docs/stneuralart_operator_support.html (2026-11-26 조회)

## 서론 초안 (인용 전 서지 재확인 필요)
사물인터넷 말단 기기에서 신경망 추론을 직접 수행하면 응답 지연과 데이터 전송 에너지를 줄일 수 있다. 그러나 말단 기기는 메모리와 연산 자원이 제한되므로 모델 경량화가 필요하다. 지식 증류는 큰 교사 모델의 출력을 이용해 작은 학생 모델을 학습하는 방법이고, 양자화는 가중치와 활성값을 적은 비트로 표현하는 방법이다. 한편 경량 모델은 분류 결과뿐 아니라 확신도로도 판단에 쓰인다. 예를 들어 협력 추론에서는 확신도가 낮은 입력만 엣지 서버로 보낸다. 이때 확신도가 실제 정확도와 어긋나면 전송 판단이 틀어질 수 있다. Z-score 로짓 표준화 증류는 학생의 정확도 향상을 위해 제안되었으나, 증류 손실이 학생 로짓의 크기를 제약하지 않는다. 저자들이 조사한 범위에서는 이렇게 학습한 학생을 양자화했을 때의 신뢰도 보정을 분석한 연구를 확인하지 못하였다. 본 논문은 이 학생의 정확도와 보정 오차를 양자화 비트와 방법에 따라 측정한다.

## 조사한 논문 목록 (100편 + 직접 관련 1편)
분류는 제목·초록 기준의 자동 분류에 핵심 논문만 손으로 지정한 것이라 개별 항목은 틀릴 수 있다.

| 번호 | 연도 | 제목 | 분류 | DOI |
|---|---|---|---|---|
| 1 | 2025 | Analyzing Quantized Small Language Models for Efficient Edge Deployment | 신경망 양자화가 주제 | 10.7840/kics.2025.50.9.1364 |
| 2 | 2023 | Design and Implementation of Vehicle Operating Status Recognition On-Device AI for Driver Behavior Analysis | 경량 모델·압축 | 10.7840/kics.2023.48.7.842 |
| 3 | 2022 | Light-CAM: A Lightweight Model for Weakly Supervised Object Localization of Embedded Devices | 경량 모델·압축 | 10.7840/kics.2022.47.8.1144 |
| 4 | 2026 | Sparsification and Sparsity-Preserving PSD Correction for Cross-Layer Aware Mixed-Precision Quantization | 신경망 양자화가 주제 | 10.7840/kics.2026.51.4.884 |
| 5 | 2026 | Implementation and Performance Analysis of a Lightweight StegaStamp-Based Model for Real-Time Display-to-Camera | 경량 모델·압축 | 10.7840/kics.2026.51.7.1459 |
| 6 | 2021 | SWNQ: Scaled Weight Normalization Based Post-Training Quantization Method | 신경망 양자화가 주제 | 10.7840/kics.2021.46.3.583 |
| 7 | 2021 | Scene Classification Based on Light Weight Scene Change Detection for Resource-Constrained Mobile Robots | 경량 모델·압축 | 10.7840/kics.2021.46.12.2450 |
| 8 | 2024 | Lightweighted Real-Time Object Detection on a Custom Edge Device | 경량 모델·압축 | 10.7840/kics.2024.49.10.1447 |
| 9 | 2025 | Collaborative Inference Method Using Optimal Confidence Thresholds in Intelligent Surveillance Systems | 신뢰도 임계값으로 서버에 넘김 | 10.7840/kics.2025.50.2.253 |
| 10 | 2024 | Research on BEV Segmentation for Autonomous Driving | 경량 모델·압축 | 10.7840/kics.2024.49.10.1345 |
| 11 | 2026 | MobileDMD-Net : Deformable MobileNet Backbone for Efficient Motion Deblurring | 경량 모델·압축 | 10.7840/kics.2026.51.6.1251 |
| 12 | 2024 | Lightweight Adversarial Domain Adaptive Model for License Plate Detection | 경량 모델·압축 | 10.7840/kics.2024.49.1.41 |
| 13 | 2023 | Autoencoder-Based Model Compression Schemes for Federated Learning | 경량 모델·압축 | 10.7840/kics.2023.48.3.295 |
| 14 | 2021 | Lightweighting of Super-Resolution Model Using Depth-Wise Separable Convolution | 경량 모델·압축 | 10.7840/kics.2021.46.4.591 |
| 15 | 2025 | Performance Analysis of Deep Learning Models for On-Device AI | 엣지·임베디드 구현 | 10.7840/kics.2025.50.12.1974 |
| 16 | 2022 | Implementation of 3D Location Detection Embedded System for Tomato Harvesting Robots | 엣지·임베디드 구현 | 10.7840/kics.2022.47.11.2007 |
| 17 | 2021 | Implementation of Jetson Nano Based Face Recognition System | 엣지·임베디드 구현 | 10.7840/kics.2021.46.12.2340 |
| 18 | 2021 | Design and Implementation of an EMG-Based Wrist Band Device with Imperfect Hand Gesture Recognition for Patients | 경량 모델·압축 | 10.7840/kics.2021.46.12.2280 |
| 19 | 2025 | Farmland Segmentation for Autonomous Agricultural Machinery | 경량 모델·압축 | 10.7840/kics.2025.50.4.587 |
| 20 | 2026 | MG-AD: Mask-Guided Student-Teacher Training for Real-Time Anomaly Detection | 지식 증류를 도구로 사용 | 10.7840/kics.2026.51.5.997 |
| 21 | 2026 | Privacy-Preserving Speaker Verification via Content Separation Using Residual Vector Quantization | 경량 모델·압축 | 10.7840/kics.2026.51.10.1920 |
| 22 | 2026 | Recent Trends and Challenges in Deep Learning-Based CSI Feedback in Massive MIMO Systems | 경량 모델·압축 | 10.7840/kics.2026.51.11.2112 |
| 23 | 2025 | Automatic Modulation Recognition Using Data-Efficient image Transformers(DeiT) | 지식 증류를 도구로 사용 | 10.7840/kics.2025.50.2.245 |
| 24 | 2025 | Driver Behavior Anomaly Detection Based on Federated Learning Considering Data Distribution Imbalance | 경량 모델·압축 | 10.7840/kics.2025.50.3.395 |
| 25 | 2025 | Approaches to Lightweight Text-to-SQL Implementation Based on sLLM | 지식 증류를 도구로 사용 | 10.7840/kics.2025.50.8.1183 |
| 26 | 2020 | Design of Deep Learning Model for Automatic Modulation Classification in Cognitive Radio Network | 경량 모델·압축 | 10.7840/kics.2020.45.8.1364 |
| 27 | 2026 | Comparative Analysis of Transformer Inference Performance on Heterogeneous Edge AI Accelerators | 엣지·임베디드 구현 | 10.7840/kics.2026.51.6.1299 |
| 28 | 2026 | DA-TOPSIS Based Multi-Criteria Scheduling for Real-Time DNN Inference on Edge Devices | 엣지·임베디드 구현 | 10.7840/kics.2026.51.10.1989 |
| 29 | 2025 | Comparative Performance Study of Intelligent Edge Devices | 엣지·임베디드 구현 | 10.7840/kics.2025.50.3.460 |
| 30 | 2025 | Research on Lightweighting Docker Images for Resource-Constrained Devices | 경량 모델·압축 | 10.7840/kics.2025.50.4.683 |
| 31 | 2024 | Implementation of a Deep Learning Image Analysis-Based Disabled Parking Space Management System in an Embedded System | 엣지·임베디드 구현 | 10.7840/kics.2024.49.7.1012 |
| 32 | 2021 | Smart Door Implementation Using Jetson Nano-Based OpenCV and Deep Learning | 엣지·임베디드 구현 | 10.7840/kics.2021.46.2.380 |
| 33 | 2019 | Low-Power Communication Method using On-Device Deep Neural Network for Low-Power Image Recognition System | 엣지·임베디드 구현 | 10.7840/kics.2019.44.8.1588 |
| 34 | 2025 | Implementation of an Edge Computing-Based Industrial Site Monitoring System Using Deep Learning for Object Detection and Tracking | 경량 모델·압축 | 10.7840/kics.2025.50.11.1771 |
| 35 | 2025 | VONV: NR-VMAF Based Optimization for VSR Quality Assurance and Thermal Throttling Mitigation | 엣지·임베디드 구현 | 10.7840/kics.2025.50.9.1457 |
| 36 | 2025 | Optimizing OFDM Modulation in OCC Systems: A Comparative Analysis of AI-Based Optical Channel Equalization Models | 엣지·임베디드 구현 | 10.7840/kics.2025.50.7.1153 |
| 37 | 2025 | Accelerating ResNet Inference on RNS-CKKS with Merged Bootstrapping | 딥러닝 응용 | 10.7840/kics.2025.50.11.1669 |
| 38 | 2024 | An Analysis on Inference Time, Accuracy, Communication, and GPU Memory Usage for Inference Batch of Large Language Models | 딥러닝 응용 | 10.7840/kics.2024.49.10.1377 |
| 39 | 2020 | Optimization of Object Detection and Inference Time for Autonomous Driving | 딥러닝 응용 | 10.7840/kics.2020.45.4.722 |
| 40 | 2025 | A Survey on Deep Learning-Based Image Approaches for Malicious Network Traffic Detection | 경량 모델·압축 | 10.7840/kics.2025.50.11.1739 |
| 41 | 2026 | Real-Time Deceleration Prediction Navigation Based on Driving Road and Weather for Autonomous Vehicles | 경량 모델·압축 | 10.7840/kics.2026.51.8.1524 |
| 42 | 2025 | Enhanced Automatic Modulation Recognition Performance Using ResNet and GAF | 딥러닝 응용 | 10.7840/kics.2025.50.4.595 |
| 43 | 2025 | Lightweight LiDAR—Camera Online Extrinsic Calibration with Multi-Dilation Encoder Blocks | 경량 모델·압축 | 10.7840/kics.2025.50.5.693 |
| 44 | 2025 | Deep Learning-Based Lightweight LiDAR and Fisheye Camera Online Extrinsic Calibration | 경량 모델·압축 | 10.7840/kics.2025.50.5.703 |
| 45 | 2025 | A Study on Meta-Learning Based Neural Architecture Search for Crop Disease Diagnosis in IoT Environments | 경량 모델·압축 | 10.7840/kics.2025.50.9.1353 |
| 46 | 2023 | ResNet/SVM-Based GNSS Jamming Classification Scheme | 딥러닝 응용 | 10.7840/kics.2023.48.12.1589 |
| 47 | 2026 | A Safety-Preserving Inference Scheduling Framework for Physical AI under Non-stationary Energy Harvesting | 경량 모델·압축 | 10.7840/kics.2026.51.8.1645 |
| 48 | 2025 | HyBaTwin: Web-Based Hybrid Digital Twin Platform for Electric Vehicle Battery Capacity Estimation | 딥러닝 응용 | 10.7840/kics.2025.50.4.549 |
| 49 | 2024 | Analysis on Performance and Energy Consumption in Image Classification with SNN-Based Federated Learning | 엣지·임베디드 구현 | 10.7840/kics.2024.49.7.935 |
| 50 | 2023 | Noninvasive In-Vivo Estimation of Blood-Glucose Concentration Using Beer-Lambert-Based Model | 딥러닝 응용 | 10.7840/kics.2023.48.7.852 |
| 51 | 2021 | Respiration Classification Based on Logistic Regression Algorithm | 딥러닝 응용 | 10.7840/kics.2021.46.1.162 |
| 52 | 2025 | One-Shot Deep Learning-Based Camera–LiDAR Extrinsic Calibration with Pyramid Dilation-Based Encoder | 딥러닝 응용 | 10.7840/kics.2025.50.8.1163 |
| 53 | 2021 | Design and Performance Comparison of Docker Container Based Deep Learning Model Management System for Real-Time Analysis | 엣지·임베디드 구현 | 10.7840/kics.2021.46.2.390 |
| 54 | 2021 | Implementation of Character Recognizer for Heterogeneous Character Set | 엣지·임베디드 구현 | 10.7840/kics.2021.46.8.1284 |
| 55 | 2026 | Design and Real-Time Implementation of an Intelligent Wireless Receiver System | 엣지·임베디드 구현 | 10.7840/kics.2026.51.2.374 |
| 56 | 2025 | Suppressing the Acoustic Effects of UAV Propellers through Deep Learning-Based Active Noise Cancellation | 엣지·임베디드 구현 | 10.7840/kics.2025.50.4.535 |
| 57 | 2025 | Autonomous Precision Landing for UAVs Using Sequential Object Detection | 딥러닝 응용 | 10.7840/kics.2025.50.5.818 |
| 58 | 2025 | Research and Implementation of a Hearing Aid Based on a Mel-Phase-Spectrum-Preprocessed GAN Model | 엣지·임베디드 구현 | 10.7840/kics.2025.50.6.875 |
| 59 | 2025 | A MobileViT-Based Detection System for Motorcycle Traffic Violations | 엣지·임베디드 구현 | 10.7840/kics.2025.50.12.1822 |
| 60 | 2024 | A Design and Implementation of Energy-Aware Resilience Architecture for Mobile Edge Cloud | 엣지·임베디드 구현 | 10.7840/kics.2024.49.8.1170 |
| 61 | 2023 | Implementation of Detection and Classification System for Sudden Pest Using Object Detection Algorithm | 엣지·임베디드 구현 | 10.7840/kics.2023.48.6.704 |
| 62 | 2023 | A Study on Rotated Animal Detection Neural Network for Image-Based Livestock Management | 엣지·임베디드 구현 | 10.7840/kics.2023.48.10.1330 |
| 63 | 2022 | Smart Irrigation System Based on Feedback for Digital Agriculture | 엣지·임베디드 구현 | 10.7840/kics.2022.47.10.1735 |
| 64 | 2022 | Network Anomaly Detection System Using Hidden Layer Information of Autoencoder | 엣지·임베디드 구현 | 10.7840/kics.2022.47.9.1310 |
| 65 | 2021 | A Study on Trade-off Evaluation by Simplifying Propagation Process of Vehicle Trajectory Prediction Model Based on Deep Learning | 엣지·임베디드 구현 | 10.7840/kics.2021.46.5.914 |
| 66 | 2018 | Gait Type Classification Based on Deep Learning Using Smart Insole | 엣지·임베디드 구현 | 10.7840/kics.2018.43.8.1378 |
| 67 | 2026 | Development of an Integrated System for Real-Time EO/IR Image Restoration and Object Recognition in Battlefield Environments | 딥러닝 응용 | 10.7840/kics.2026.51.1.184 |
| 68 | 2026 | Real-Time Classification of Low Probability of Intercept Signals Using an End-to-End Neural Network (EELPINet) | 경량 모델·압축 | 10.7840/kics.2026.51.10.1911 |
| 69 | 2025 | Multi-Exit Faster R-CNN(MEF): An Adaptive Multi-Exit Neural Network for Time-Varying Computing Resources | 딥러닝 응용 | 10.7840/kics.2025.50.2.234 |
| 70 | 2025 | Real-time Nonlinear Jamming Signal Interference Cancellation in Full-Duplex Systems through Outlier and Feature Extraction | 딥러닝 응용 | 10.7840/kics.2025.50.3.456 |
| 71 | 2025 | Optimizing UAV Network Routing with GNNs and Transfer Learning for Low Latency and High Throughput | 딥러닝 응용 | 10.7840/kics.2025.50.9.1417 |
| 72 | 2023 | Real-Time Deep Model for Intraoral Scanner Image Segmentation | 딥러닝 응용 | 10.7840/kics.2023.48.10.1261 |
| 73 | 2022 | Efficient 3D Printer Fault Classification Using a Multi-Block 2D-Convolutional Neural Network | 경량 모델·압축 | 10.7840/kics.2022.47.2.236 |
| 74 | 2022 | DNN Model Partitioning in AI-Based Mobile Services | 엣지·임베디드 구현 | 10.7840/kics.2022.47.6.818 |
| 75 | 2026 | Deep Learning-Based Modulation Classification of LPI Radar Signals Using Multi-Antenna Diversity Integration | 딥러닝 응용 | 10.7840/kics.2026.51.1.15 |
| 76 | 2026 | Development of a Framework for Analyzing Lesion Classification Models Using Real and Generated Fundus Images | 경량 모델·압축 | 10.7840/kics.2026.51.4.814 |
| 77 | 2026 | An Improved Systolic Array for Efficient Depthwise Separable Convolution | 경량 모델·압축 | 10.7840/kics.2026.51.11.2015 |
| 78 | 2026 | Resource Efficiency Analysis of TensorFlow-based Distributed AI Training in Constrained Environments | 경량 모델·압축 | 10.7840/kics.2026.51.11.2189 |
| 79 | 2024 | AED-Net: Attention-Based Detection Model for Disabled Signage Detection | 딥러닝 응용 | 10.7840/kics.2024.49.7.976 |
| 80 | 2023 | A New Energy-Based Latent-Variable Model for Unsupervised Feature Learning | 딥러닝 응용 | 10.7840/kics.2023.48.5.509 |
| 81 | 2023 | Real-Time Tunnel Abnormal Sound Detection Algorithm Using Convolutional Neural Networks | 경량 모델·압축 | 10.7840/kics.2023.48.2.150 |
| 82 | 2023 | Score Matching Training for Deep Energy-Based Latent Variable Model | 딥러닝 응용 | 10.7840/kics.2023.48.12.1549 |
| 83 | 2022 | Implementation of Fall Detection Based on CNN-LSTM | 딥러닝 응용 | 10.7840/kics.2022.47.2.340 |
| 84 | 2022 | Transformer-Based Detection and Facial Expression Recognition of a Pansori Singer | 딥러닝 응용 | 10.7840/kics.2022.47.12.2156 |
| 85 | 2021 | Performance Analysis of Deep-Learning Target Classification Algorithms Using Micro-Doppler Images | 딥러닝 응용 | 10.7840/kics.2021.46.3.430 |
| 86 | 2021 | Design and Implementation of Real-Time Monitoring Platform for Preventing Wild Animals | 경량 모델·압축 | 10.7840/kics.2021.46.8.1294 |
| 87 | 2021 | Design of Automatic Modulation Classification Based on Deep Learning Technique Applying Extended Frame | 딥러닝 응용 | 10.7840/kics.2021.46.8.1227 |
| 88 | 2020 | Searching Damaged Pine Trees by Wilt Disease Based on Deep Learning Using Multispectral Image | 엣지·임베디드 구현 | 10.7840/kics.2020.45.11.1823 |
| 89 | 2020 | A Deep-Learning-Based Method for Recognizing Existence of Power-Lines in Infrared Images | 딥러닝 응용 | 10.7840/kics.2020.45.1.159 |
| 90 | 2020 | Efficient Classification of Strawberry Diseases Using Fusion of Foreground and Background Information | 딥러닝 응용 | 10.7840/kics.2020.45.5.775 |
| 91 | 2019 | Impacts of Image Resizing on the Performance of Deep Neural Network-Based Image Classifiers | 딥러닝 응용 | 10.7840/kics.2019.44.7.1299 |
| 92 | 2019 | Dataset Construction and Deep Learning Models for Cross-Modal Retrieval for Text-Color Image in SNS | 딥러닝 응용 | 10.7840/kics.2019.44.9.1742 |
| 93 | 2023 | Energy-Efficient Artificial Neural Network Inference Based on Neural Network Partitioning | 엣지·임베디드 구현 | 10.7840/kics.2023.48.4.405 |
| 94 | 2023 | Image Classification Algorithm Combining Principal Component Analysis and Complex Valued Neural Network | 딥러닝 응용 | 10.7840/kics.2023.48.8.1012 |
| 95 | 2023 | Design and Implementation of Crop Disease Image Classification System Using Complex Environmental Information and Data Augmentation | 딥러닝 응용 | 10.7840/kics.2023.48.12.1696 |
| 96 | 2021 | Efficient Training Methodology in an Image Classification Network | 딥러닝 응용 | 10.7840/kics.2021.46.6.1087 |
| 97 | 2020 | ECG-Based Arrhythmia Detection SNN Algorithm Using STDP and Spike Inference for Smart Health City | 딥러닝 응용 | 10.7840/kics.2020.45.12.2193 |
| 98 | 2026 | Learning Linear Filters for Underwater OFDM Channel Estimation with Attention-Aided MMSE | 딥러닝 응용 | 10.7840/kics.2026.51.1.121 |
| 99 | 2026 | Bridging Nuclear Cybersecurity and AI : LLM-Based CDA Type Identification form Technical Documents | 딥러닝 응용 | 10.7840/kics.2026.51.6.1291 |
| 100 | 2026 | GNSS Jamming Detection and Classification Using Attention-Enhanced Neural Network (AENN) | 딥러닝 응용 | 10.7840/kics.2026.51.10.1887 |
| 101 | 2026 | Cooperative Inference and Resource Optimization Based on Confidence in Multi-Device Mobile Edge Computing Systems | 신뢰도 임계값으로 서버에 넘김 | 10.7840/kics.2026.51.2.312 |
