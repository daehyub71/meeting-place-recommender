# app/services/__init__.py

"""
비즈니스 로직 서비스 모듈
- 세션 관리, API 연동, 계산 엔진, 추천 엔진, 공유 기능 등을 제공
"""

from .session_manager import SimpleSessionManager, session_manager, get_session_manager
from .api_manager import APIManager, NaverAPIManager
from .calculation_engine import CalculationEngine
from .recommendation_engine import RecommendationEngine
from .share_service import ShareService

__all__ = [
    'SimpleSessionManager',
    'session_manager',
    'get_session_manager',
    'APIManager',
    'NaverAPIManager',
    'CalculationEngine', 
    'RecommendationEngine',
    'ShareService'
]

# 서비스 버전 정보
__version__ = '1.0.0'

# 서비스 설명
SERVICE_INFO = {
    'SimpleSessionManager': '모임 세션 생성, 관리, 참석자 추가 등의 세션 관련 기능',
    'APIManager': '네이버 지도/검색 API, 카카오 공유 API 등 외부 API 통합 관리',
    'CalculationEngine': '참석자 위치 기반 최적 중간점 계산 및 이동시간 분석',
    'RecommendationEngine': '중간점 주변 장소 검색 및 추천 점수 계산',
    'ShareService': '카카오톡, URL 등을 통한 모임 정보 공유 기능'
}
