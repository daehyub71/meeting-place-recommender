# config/api_config.py

"""
API 설정 관리 (Pydantic 없는 버전)
- 네이버 API 설정
- 카카오 API 설정
- API 호출 제한 관리
"""

import os
import time
from typing import Optional, List
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv()

class NaverAPIConfig:
    """네이버 API 설정"""
    
    def __init__(self):
        self.client_id = os.getenv("NAVER_CLIENT_ID", "")
        self.client_secret = os.getenv("NAVER_CLIENT_SECRET", "")
        
        # API 엔드포인트
        self.base_url = "https://naveropenapi.apigw.ntruss.com"
        self.search_url = "https://openapi.naver.com/v1/search/local.json"
        self.geocode_url = f"{self.base_url}/map-geocode/v2/geocode"
        self.reverse_geocode_url = f"{self.base_url}/map-reversegeocode/v2/gc"
        self.direction_url = f"{self.base_url}/map-direction/v1/driving"
        
        # API 제한
        self.daily_limit = 100000
        self.rate_limit = 1000  # per hour
        
        # 요청 설정
        self.timeout = 30
        self.max_retries = 3
        
        # 설정 검증
        if not self.client_id or not self.client_secret:
            # print("⚠️ 네이버 API 키가 설정되지 않았습니다. 일부 기능이 제한됩니다.")
            pass
    
    @property
    def is_configured(self) -> bool:
        """API 키 설정 확인"""
        return bool(
            self.client_id and 
            self.client_secret and
            len(self.client_id) > 10 and
            len(self.client_secret) > 5 and
            self.client_id not in ['your_naver_client_id', ''] and
            self.client_secret not in ['your_naver_client_secret', '']
        )
    
    def get_headers(self) -> dict:
        """API 호출용 헤더 생성"""
        if not self.is_configured:
            raise ValueError("네이버 API 키가 설정되지 않았습니다. .env 파일을 확인하세요.")
        
        return {
            "X-NCP-APIGW-API-KEY-ID": self.client_id,
            "X-NCP-APIGW-API-KEY": self.client_secret,
            "Content-Type": "application/json"
        }

class KakaoAPIConfig:
    """카카오 API 설정"""
    
    def __init__(self):
        self.app_key = os.getenv("KAKAO_APP_KEY", "")
        self.rest_api_key = os.getenv("KAKAO_REST_API_KEY", "")
        
        # API 엔드포인트
        self.base_url = "https://dapi.kakao.com"
        self.local_search_url = f"{self.base_url}/v2/local/search/keyword.json"
        self.coord_to_address_url = f"{self.base_url}/v2/local/geo/coord2address.json"
        self.address_to_coord_url = f"{self.base_url}/v2/local/search/address.json"
        
        # 공유 설정
        self.share_template_id = os.getenv("KAKAO_SHARE_TEMPLATE_ID")
        
        # 요청 설정
        self.timeout = 30
        self.max_retries = 3
        
        # 설정 검증
        if not self.app_key:
            # print("⚠️ 카카오 API 키가 설정되지 않았습니다. 일부 기능이 제한됩니다.")
            pass
    
    @property
    def is_configured(self) -> bool:
        """API 키 설정 확인"""
        return bool(
            self.app_key and 
            len(self.app_key) > 10 and
            self.app_key not in ['your_kakao_app_key', 'your_kakao_app_key_here_from_developers_kakao_com', '']
        )
    
    def get_headers(self) -> dict:
        """API 호출용 헤더 생성"""
        if not self.is_configured:
            raise ValueError("카카오 API 키가 설정되지 않았습니다. .env 파일을 확인하세요.")
        
        return {
            "Authorization": f"KakaoAK {self.app_key}",
            "Content-Type": "application/json"
        }

class APIRateLimiter:
    """API 호출 제한 관리"""
    
    def __init__(self, calls_per_hour: int = 1000):
        self.calls_per_hour = calls_per_hour
        self.call_times: List[float] = []
    
    def can_make_call(self) -> bool:
        """API 호출 가능 여부 확인"""
        current_time = time.time()
        
        # 1시간 이내 호출 기록만 유지
        self.call_times = [t for t in self.call_times if current_time - t < 3600]
        
        return len(self.call_times) < self.calls_per_hour
    
    def record_call(self):
        """API 호출 기록"""
        self.call_times.append(time.time())
    
    def get_remaining_calls(self) -> int:
        """남은 호출 가능 횟수"""
        current_time = time.time()
        self.call_times = [t for t in self.call_times if current_time - t < 3600]
        return max(0, self.calls_per_hour - len(self.call_times))
    
    def get_reset_time(self) -> Optional[float]:
        """제한 해제 시간 (가장 오래된 호출 + 1시간)"""
        if not self.call_times:
            return None
        return min(self.call_times) + 3600

# 전역 설정 인스턴스
naver_config = NaverAPIConfig()
kakao_config = KakaoAPIConfig()

# 전역 rate limiter
naver_rate_limiter = APIRateLimiter(calls_per_hour=1000)
kakao_rate_limiter = APIRateLimiter(calls_per_hour=10000)

def get_naver_config() -> NaverAPIConfig:
    """네이버 API 설정 반환"""
    return naver_config

def get_kakao_config() -> KakaoAPIConfig:
    """카카오 API 설정 반환"""
    return kakao_config

def get_naver_rate_limiter() -> APIRateLimiter:
    """네이버 API Rate Limiter 반환"""
    return naver_rate_limiter

def get_kakao_rate_limiter() -> APIRateLimiter:
    """카카오 API Rate Limiter 반환"""
    return kakao_rate_limiter

def validate_api_configs() -> dict:
    """모든 API 설정 검증"""
    return {
        "naver": {
            "configured": naver_config.is_configured,
            "client_id_set": bool(naver_config.client_id),
            "client_secret_set": bool(naver_config.client_secret)
        },
        "kakao": {
            "configured": kakao_config.is_configured,
            "app_key_set": bool(kakao_config.app_key),
            "rest_api_key_set": bool(kakao_config.rest_api_key)
        }
    }

def check_api_limits() -> dict:
    """API 호출 제한 상태 확인"""
    return {
        "naver": {
            "can_call": naver_rate_limiter.can_make_call(),
            "remaining": naver_rate_limiter.get_remaining_calls(),
            "reset_time": naver_rate_limiter.get_reset_time()
        },
        "kakao": {
            "can_call": kakao_rate_limiter.can_make_call(),
            "remaining": kakao_rate_limiter.get_remaining_calls(),
            "reset_time": kakao_rate_limiter.get_reset_time()
        }
    }
