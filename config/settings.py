"""
애플리케이션 설정 (Pydantic v2 간소화 버전)
- 환경변수 기반 설정
- API 키 및 보안 설정
- 간소화된 설정 관리
"""

import os
import secrets
from typing import List, Optional
from pathlib import Path

# 명시적으로 .env 파일 로드
from dotenv import load_dotenv

# 프로젝트 루트에서 .env 파일 찾기
project_root = Path(__file__).parent.parent
env_path = project_root / '.env'

if env_path.exists():
    load_dotenv(env_path)
    # print(f"✅ .env 파일 로드 성공: {env_path}")  # 로그 제거
else:
    # print(f"⚠️ .env 파일을 찾을 수 없습니다: {env_path}")  # 로그 제거
    pass

class AppSettings:
    """메인 애플리케이션 설정 (단순화 버전)"""
    
    def __init__(self):
        # 기본 앱 정보
        self.app_name = os.getenv("APP_NAME", "모임 장소 추천기")
        self.app_version = os.getenv("APP_VERSION", "1.0.0")
        self.app_description = os.getenv(
            "APP_DESCRIPTION", 
            "참석자들의 위치를 기반으로 최적의 모임 장소를 추천하는 서비스"
        )
        
        # 환경 설정
        self.environment = os.getenv("ENVIRONMENT", "development").lower()
        self.debug = os.getenv("DEBUG", "True").lower() == "true"
        
        # 서버 설정
        self.host = os.getenv("HOST", "0.0.0.0")
        self.port = int(os.getenv("PORT", "8501"))
        self.base_url = os.getenv("BASE_URL", "http://localhost:8501")
        
        # API 설정
        self.naver_client_id = os.getenv("NAVER_CLIENT_ID", "")
        self.naver_client_secret = os.getenv("NAVER_CLIENT_SECRET", "")
        self.kakao_app_key = os.getenv("KAKAO_APP_KEY", "")
        
        # 보안 설정
        self.secret_key = os.getenv("SECRET_KEY", secrets.token_urlsafe(32))
        
        # 로깅 설정
        self.log_level = os.getenv("LOG_LEVEL", "INFO").upper()
        self.log_file = os.getenv("LOG_FILE", "app.log")
        self.log_dir = os.getenv("LOG_DIR", "logs")
        
        # 캐시 설정
        self.cache_type = os.getenv("CACHE_TYPE", "memory")
        self.redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
        
        # 세션 설정
        self.session_ttl = int(os.getenv("SESSION_TTL", "86400"))  # 24시간
        self.max_participants = int(os.getenv("MAX_PARTICIPANTS", "10"))
        
        # 성능 설정
        self.max_concurrent_users = int(os.getenv("MAX_CONCURRENT_USERS", "100"))
        self.request_timeout = int(os.getenv("REQUEST_TIMEOUT", "30"))
        
        # 비즈니스 설정
        self.min_participants = int(os.getenv("MIN_PARTICIPANTS", "2"))
        self.min_budget_per_person = int(os.getenv("MIN_BUDGET_PER_PERSON", "5000"))
        self.max_budget_per_person = int(os.getenv("MAX_BUDGET_PER_PERSON", "200000"))
        self.max_search_radius = int(os.getenv("MAX_SEARCH_RADIUS", "5000"))
        self.max_travel_time = int(os.getenv("MAX_TRAVEL_TIME", "60"))
        self.max_recommendations = int(os.getenv("MAX_RECOMMENDATIONS", "5"))
        self.min_rating = float(os.getenv("MIN_RATING", "3.5"))
        
        # 음식 카테고리
        self.food_categories = [
            "한식", "중식", "일식", "양식", "인도음식", "태국음식", "베트남음식",
            "치킨", "피자", "햄버거", "카페", "디저트", "술집", "맥주", "와인바",
            "바베큐", "구이", "찜", "전골", "냉면", "국수", "덮밥", "도시락"
        ]
    
    @property
    def naver_api_configured(self) -> bool:
        """네이버 API 설정 확인"""
        return bool(
            self.naver_client_id and 
            self.naver_client_secret and
            len(self.naver_client_id) > 10 and
            len(self.naver_client_secret) > 5 and
            self.naver_client_id not in ['your_naver_client_id', 'your_naver_client_id_here'] and
            self.naver_client_secret not in ['your_naver_client_secret', 'your_naver_client_secret_here']
        )
    
    @property
    def kakao_api_configured(self) -> bool:
        """카카오 API 설정 확인"""
        return bool(
            self.kakao_app_key and 
            len(self.kakao_app_key) > 10 and
            self.kakao_app_key not in ['your_kakao_app_key', 'your_kakao_app_key_here', 'your_kakao_app_key_here_from_developers_kakao_com']
        )

# 설정 인스턴스 생성
settings = AppSettings()

# 유틸리티 함수들
def get_settings():
    """설정 인스턴스 반환"""
    return settings

def is_development() -> bool:
    """개발 환경 확인"""
    return settings.environment == "development" or settings.debug

def is_production() -> bool:
    """운영 환경 확인"""
    return settings.environment == "production"

def get_log_file_path() -> Path:
    """로그 파일 전체 경로 반환"""
    log_dir = Path(settings.log_dir)
    log_dir.mkdir(exist_ok=True)
    return log_dir / settings.log_file

def validate_api_keys() -> dict:
    """API 키 설정 상태 확인"""
    return {
        "naver_configured": settings.naver_api_configured,
        "kakao_configured": settings.kakao_api_configured,
        "all_configured": settings.naver_api_configured and settings.kakao_api_configured
    }

def get_share_url(session_id: str) -> str:
    """세션 공유 URL 생성"""
    return f"{settings.base_url}/join/{session_id}"

def get_api_headers_naver() -> dict:
    """네이버 API 헤더 생성"""
    if not settings.naver_api_configured:
        raise ValueError("네이버 API 키가 설정되지 않았습니다")
    
    return {
        "X-NCP-APIGW-API-KEY-ID": settings.naver_client_id,
        "X-NCP-APIGW-API-KEY": settings.naver_client_secret,
        "Content-Type": "application/json"
    }

def get_api_headers_kakao() -> dict:
    """카카오 API 헤더 생성"""
    if not settings.kakao_api_configured:
        raise ValueError("카카오 API 키가 설정되지 않았습니다")
    
    return {
        "Authorization": f"KakaoAK {settings.kakao_app_key}",
        "Content-Type": "application/json"
    }

# 설정 검증 및 경고
def validate_settings() -> list:
    """설정 검증 및 경고 메시지 반환"""
    warnings = []
    
    # API 키 확인
    if not settings.naver_api_configured:
        warnings.append("⚠️ 네이버 API 키가 설정되지 않았습니다")
    if not settings.kakao_api_configured:
        warnings.append("⚠️ 카카오 API 키가 설정되지 않았습니다")
    
    # 운영 환경 보안 체크
    if is_production():
        if settings.debug:
            warnings.append("🚨 운영 환경에서 DEBUG 모드가 활성화되어 있습니다")
        
        if settings.secret_key == "dev-secret-key":
            warnings.append("🚨 운영 환경에서 기본 SECRET_KEY를 사용하고 있습니다")
    
    # 로그 디렉토리 확인
    try:
        get_log_file_path().parent.mkdir(exist_ok=True)
    except Exception as e:
        warnings.append(f"⚠️ 로그 디렉토리 생성 실패: {e}")
    
    return warnings

# 환경변수 직접 확인 (디버그용)
def check_env_api_keys():
    """환경변수에서 직접 API 키 확인 (조용한 버전)"""
    naver_client_id = os.getenv('NAVER_CLIENT_ID', '')
    naver_client_secret = os.getenv('NAVER_CLIENT_SECRET', '')
    kakao_app_key = os.getenv('KAKAO_APP_KEY', '')
    
    # 네이버 API 키 확인
    naver_configured = bool(
        naver_client_id and 
        naver_client_secret and 
        len(naver_client_id) > 10 and
        len(naver_client_secret) > 5 and
        naver_client_id not in ['your_naver_client_id', ''] and
        naver_client_secret not in ['your_naver_client_secret', '']
    )
        
    # 카카오 API 키 확인  
    kakao_configured = bool(
        kakao_app_key and 
        len(kakao_app_key) > 10 and
        kakao_app_key not in ['your_kakao_app_key', 'your_kakao_app_key_here_from_developers_kakao_com', '']
    )
        
    return {
        'naver': naver_configured,
        'kakao': kakao_configured
    }

# 환경변수 직접 확인 (조용히)
_env_api_status = check_env_api_keys()

# 개발 모드에서만 경고 표시
if settings.debug:
    _validation_warnings = validate_settings()
    # 경고가 있어도 조용히 처리 (Streamlit 로그에 스팸 방지)
    # for warning in _validation_warnings:
    #     print(warning)
