# 🚀 설치 및 설정 가이드

이 문서는 **회식/모임 장소 추천기**를 로컬 환경에서 설치하고 실행하는 방법을 단계별로 안내합니다.

## 📋 시스템 요구사항

### 필수 요구사항
- **Python**: 3.11 이상
- **RAM**: 최소 4GB (권장 8GB)
- **저장공간**: 최소 1GB
- **인터넷 연결**: API 호출을 위해 필요

### 권장 환경
- **OS**: Windows 10/11, macOS 10.15+, Ubuntu 20.04+
- **브라우저**: Chrome, Firefox, Safari, Edge (최신 버전)

## 🔧 단계별 설치

### 1️⃣ Python 환경 준비

#### Windows
```powershell
# Python 설치 확인
python --version

# 버전이 3.11 미만이거나 설치되지 않은 경우
# https://www.python.org/downloads/ 에서 Python 3.11+ 다운로드
```

#### macOS
```bash
# Homebrew로 설치
brew install python@3.11

# 또는 공식 사이트에서 다운로드
# https://www.python.org/downloads/
```

#### Ubuntu/Debian
```bash
# 패키지 업데이트
sudo apt update

# Python 3.11 설치
sudo apt install python3.11 python3.11-venv python3.11-pip
```

### 2️⃣ 프로젝트 다운로드

#### Git으로 클론 (권장)
```bash
git clone https://github.com/yourusername/meeting-place-recommender.git
cd meeting-place-recommender
```

#### ZIP 파일 다운로드
1. GitHub 페이지에서 "Code" → "Download ZIP" 클릭
2. 압축 해제 후 폴더로 이동

### 3️⃣ 가상환경 생성

```bash
# 가상환경 생성
python -m venv venv

# 가상환경 활성화
# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# 활성화 확인 (프롬프트 앞에 (venv) 표시)
which python  # Unix
where python  # Windows
```

### 4️⃣ 의존성 패키지 설치

```bash
# pip 업그레이드
python -m pip install --upgrade pip

# 프로젝트 의존성 설치
pip install -r requirements.txt

# 설치 확인
pip list
```

#### 설치 중 문제 해결

**Windows에서 컴파일 에러 발생 시**
```powershell
# Microsoft C++ Build Tools 설치 필요
# https://visualstudio.microsoft.com/visual-cpp-build-tools/
```

**macOS에서 설치 실패 시**
```bash
# Xcode Command Line Tools 설치
xcode-select --install
```

**Ubuntu에서 설치 실패 시**
```bash
# 개발 패키지 설치
sudo apt install build-essential python3.11-dev
```

### 5️⃣ 환경변수 설정

```bash
# 환경변수 파일 생성
cp .env.example .env

# .env 파일 편집 (텍스트 에디터 사용)
# Windows: notepad .env
# macOS: open -e .env  
# Linux: nano .env
```

#### 필수 설정 항목
```bash
# .env 파일 내용
NAVER_CLIENT_ID=your_actual_naver_client_id
NAVER_CLIENT_SECRET=your_actual_naver_client_secret
KAKAO_APP_KEY=your_actual_kakao_app_key

# 기본 설정
DEBUG=True
LOG_LEVEL=INFO
```

## 🔑 API 키 발급

### 네이버 클라우드 플랫폼 (필수)

#### 1단계: 계정 생성
1. [네이버 클라우드 플랫폼](https://www.ncloud.com/) 접속
2. "회원가입" 클릭하여 계정 생성
3. 본인인증 및 이메일 인증 완료

#### 2단계: 결제수단 등록
1. 콘솔 로그인 후 "마이페이지" → "결제관리"
2. 신용카드 또는 계좌 등록 (무료 크레딧 제공)

#### 3단계: Maps API 신청
1. 콘솔에서 "AI·Application Service" → "Maps" 선택
2. "이용 신청" 버튼 클릭
3. 약관 동의 후 신청 완료

#### 4단계: 애플리케이션 등록
1. "Application" 탭에서 "Application 등록" 클릭
2. 애플리케이션 정보 입력:
   ```
   Application 이름: 모임장소추천기
   Service: Web Dynamic Map, Geocoding, Direction 5
   HTTP Referer: http://localhost:8501
   ```
3. 등록 완료 후 Client ID/Secret 확인

#### 5단계: API 키 복사
```bash
# .env 파일에 추가
NAVER_CLIENT_ID=your_24_character_client_id
NAVER_CLIENT_SECRET=your_32_character_client_secret
```

### 카카오 개발자 센터 (선택사항)

#### 1단계: 애플리케이션 생성
1. [카카오 개발자 센터](https://developers.kakao.com/) 접속
2. "내 애플리케이션" → "애플리케이션 추가하기"
3. 앱 정보 입력:
   ```
   앱 이름: 모임장소추천기
   사업자명: 개인/개인사업자
   ```

#### 2단계: 플랫폼 설정
1. "플랫폼" 탭에서 "Web 플랫폼 등록"
2. 사이트 도메인: `http://localhost:8501`

#### 3단계: JavaScript 키 복사
```bash
# .env 파일에 추가
KAKAO_APP_KEY=your_32_character_javascript_key
```

## ✅ 설치 확인

### 기본 테스트 실행
```bash
# 프로젝트 루트에서 실행
python quick_test.py
```

**성공 예시**
```
🚀 모임 장소 추천기 - 빠른 테스트 실행
==================================================

🧪 파일 구조 확인 실행 중...
  ✅ app/services/__init__.py
  ✅ app/services/session_manager.py
  ✅ app/models/participant.py
  ...

🧪 기본 임포트 테스트 실행 중...
  ✅ config.settings 성공
  ✅ app.utils 성공
  ✅ app.models 성공
  ✅ app.services 성공

📊 테스트 결과:
  ✅ 통과: 4/4
  ❌ 실패: 0/4

🎉 모든 기본 테스트 통과!
```

### 애플리케이션 실행
```bash
streamlit run app/main.py
```

**성공 시 출력**
```
You can now view your Streamlit app in your browser.

Local URL: http://localhost:8501
Network URL: http://192.168.1.100:8501
```

## 🐛 문제 해결

### 자주 발생하는 문제

#### 1. 모듈 임포트 오류
```bash
ModuleNotFoundError: No module named 'streamlit'
```
**해결방법:**
```bash
# 가상환경 활성화 확인
source venv/bin/activate  # 또는 venv\Scripts\activate

# 패키지 재설치
pip install -r requirements.txt
```

#### 2. API 키 설정 오류
```bash
ValueError: 네이버 API 키가 설정되지 않았습니다
```
**해결방법:**
```bash
# .env 파일 확인
cat .env  # Unix
type .env  # Windows

# API 키 형식 확인 (따옴표 없이 입력)
NAVER_CLIENT_ID=abcd1234efgh5678
```

#### 3. 포트 충돌 오류
```bash
OSError: [Errno 48] Address already in use
```
**해결방법:**
```bash
# 다른 포트로 실행
streamlit run app/main.py --server.port 8502

# 또는 기존 프로세스 종료 후 재실행
```

#### 4. 권한 오류 (Windows)
```powershell
execution of scripts is disabled on this system
```
**해결방법:**
```powershell
# PowerShell을 관리자 권한으로 실행
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### 로그 확인
```bash
# 로그 파일 위치
ls logs/app.log

# 실시간 로그 확인
tail -f logs/app.log  # Unix
Get-Content logs/app.log -Tail 10 -Wait  # Windows PowerShell
```

## 🔧 고급 설정

### Redis 캐시 설정 (선택사항)
```bash
# Redis 설치 (Ubuntu)
sudo apt install redis-server

# Redis 설치 (macOS)
brew install redis

# Redis 실행
redis-server

# .env 파일에 추가
CACHE_TYPE=redis
REDIS_URL=redis://localhost:6379/0
```

### 개발 모드 설정
```bash
# .env 파일 설정
DEBUG=True
LOG_LEVEL=DEBUG
DISABLE_CACHE=True  # 개발 시 캐시 비활성화
```

### 운영 환경 설정
```bash
# .env 파일 설정
ENVIRONMENT=production
DEBUG=False
LOG_LEVEL=INFO
SECRET_KEY=your-super-secure-secret-key-here
```

## 📱 모바일 테스트

### 로컬 네트워크에서 접근
```bash
# 네트워크 IP로 실행
streamlit run app/main.py --server.address 0.0.0.0

# 모바일에서 접속
# http://192.168.1.100:8501 (실제 IP 확인 후)
```

## 🎯 다음 단계

설치가 완료되었다면:

1. **기본 사용법 익히기**: [사용자 가이드](docs/USER_GUIDE.md)
2. **API 테스트**: 실제 장소 검색 및 추천 테스트
3. **커스터마이징**: 설정값 조정 및 기능 확장
4. **배포하기**: 실제 서비스 환경으로 배포

---

💡 **도움이 필요하시면:**
- [GitHub Issues](https://github.com/yourusername/meeting-place-recommender/issues)에서 문의
- [사용자 가이드](docs/USER_GUIDE.md)에서 상세 사용법 확인
- [개발 가이드](docs/DEVELOPMENT.md)에서 코드 이해 및 확장 방법 학습
