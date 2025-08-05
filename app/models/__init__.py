# app/models/__init__.py

"""
데이터 모델 모듈
- 세션, 참석자, 장소 등의 데이터 모델 정의
"""

from .session import MeetingSession, MeetingConditions
from .participant import Participant
from .place import Place, PlaceRecommendation

__all__ = [
    'MeetingSession',
    'MeetingConditions',
    'Participant',
    'Place',
    'PlaceRecommendation'
]

# 모델 버전 정보
__version__ = '1.0.0'

# 모델 설명
MODEL_INFO = {
    'MeetingSession': '모임 세션 정보 - 제목, 생성자, 참석자, 상태 등',
    'MeetingConditions': '모임 조건 - 예산, 음식 카테고리, 시간대 등',
    'Participant': '참석자 정보 - 이름, 위치, 주소, 참석 시간 등',
    'Place': '장소 정보 - 이름, 주소, 좌표, 평점, 가격 등',
    'PlaceRecommendation': '장소 추천 정보 - 장소 + 추천 점수 + 이유'
}
