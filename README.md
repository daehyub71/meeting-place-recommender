# 모임 장소 추천기 🍽️

카카오 로컬 API를 활용한 스마트 모임 장소 추천 시스템

## ✨ 주요 기능

- 🎯 **스마트 중간점 계산**: 참석자들의 위치를 기반으로 최적의 만남 장소 계산
- 🗺️ **인터랙티브 지도**: Folium 기반의 직관적인 지도 인터페이스
- 🍽️ **실제 맛집 추천**: 카카오 로컬 API로 실제 음식점 데이터 제공
- 📱 **모바일 친화적**: 반응형 웹 디자인으로 모든 기기에서 사용 가능
- 💰 **조건별 필터링**: 예산, 음식 종류, 시간대별 맞춤 추천

## 📋 사용 방법

1. **참석자 추가**: 이름과 출발 위치 입력 (최소 2명)
2. **조건 설정**: 예산, 음식 종류, 시간대 선택
3. **장소 찾기**: "최적 장소 찾기" 버튼 클릭
4. **결과 확인**: 지도와 추천 장소 리스트 확인

## 🛠 기술 스택

- **Frontend**: Streamlit
- **지도**: Folium + OpenStreetMap
- **API**: 카카오 로컬 검색 API
- **언어**: Python 3.11+

## 🚀 실행 방법

### 로컬 실행

```bash
# 저장소 클론
git clone https://github.com/daehyub71/meeting-place-recommender.git
cd meeting-place-recommender

# 패키지 설치
pip install -r requirements.txt

# 환경변수 설정
cp .env.example .env
# .env 파일에 카카오 API 키 입력

# 앱 실행
streamlit run app.py
```

### 온라인 데모

🌐 **[Live Demo](https://meeting-place-recommender.streamlit.app)**

## 🔧 환경 설정

### 카카오 API 키 발급

1. [카카오 개발자센터](https://developers.kakao.com) 방문
2. 애플리케이션 생성
3. REST API 키 복사
4. `.env` 파일에 추가:
   ```
   KAKAO_REST_API_KEY=your_api_key_here
   ```

## 📱 모바일 지원

- iOS Safari, Android Chrome 완벽 지원
- 터치 인터페이스 최적화
- GPS 위치 자동 감지 (권한 허용 시)

## 🎯 주요 특징

### 스마트 추천 알고리즘
- **거리 점수** (30%): 중간점으로부터의 거리
- **평점 점수** (30%): 카카오 평점 및 리뷰 수
- **가격 점수** (20%): 예산 조건 부합도
- **카테고리 점수** (20%): 선호 음식 종류 일치도

### 지도 기능
- 🔵 **파란색 마커**: 참석자 위치
- 🔴 **빨간색 마커**: 계산된 중간지점
- 🟢 **초록색 마커**: 추천 장소

## 📊 프로젝트 구조

```
meeting-place-recommender/
├── app.py                 # 메인 애플리케이션
├── kakao_api_app.py      # 카카오 API 연동 버전
├── working_app.py        # 기본 작동 버전
├── requirements.txt      # 의존성 패키지
├── .env.example         # 환경변수 예시
├── .streamlit/
│   └── config.toml      # Streamlit 설정
└── README.md

```

## 🚧 향후 개발 계획

- [ ] 실시간 교통 정보 연동
- [ ] 카카오톡 공유 기능
- [ ] 예약 시스템 연동
- [ ] 사용자 선호도 학습
- [ ] PWA 지원

## 🤝 기여하기

1. Fork the Project
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
3. Commit your Changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the Branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📝 라이센스

MIT License - 자세한 내용은 `LICENSE` 파일을 참고하세요.

## 📞 문의

프로젝트 관련 문의사항이나 버그 리포트는 [Issues](https://github.com/daehyub71/meeting-place-recommender/issues)에 등록해주세요.

---

⭐ 이 프로젝트가 도움이 되셨다면 Star를 눌러주세요!
