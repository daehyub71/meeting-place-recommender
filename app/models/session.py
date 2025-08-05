"""
세션 및 참석자 데이터 모델 (Pydantic v2 호환)
- Pydantic 기반 타입 안전 모델
- 데이터 검증 및 직렬화
- 비즈니스 로직 포함
"""

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Union, Any
from enum import Enum
import uuid

try:
    from pydantic import BaseModel, Field, field_validator, model_validator
    PYDANTIC_V2 = True
except ImportError:
    # Pydantic v1 호환성
    from pydantic import BaseModel, Field, validator as field_validator, root_validator
    PYDANTIC_V2 = False

class SessionStatus(str, Enum):
    """세션 상태 열거형"""
    COLLECTING = "collecting"  # 참석자 위치 수집 중
    CALCULATING = "calculating"  # 중간점 계산 중
    READY = "ready"  # 추천 준비 완료
    COMPLETED = "completed"  # 추천 완료
    EXPIRED = "expired"  # 만료됨
    ERROR = "error"  # 오류 발생

class TransportMode(str, Enum):
    """교통 수단 열거형"""
    PUBLIC = "대중교통"
    CAR = "자가용"
    WALK = "도보"
    MIXED = "혼합"

class MeetingTime(str, Enum):
    """모임 시간대 열거형"""
    LUNCH = "점심 (11:00-15:00)"
    DINNER = "저녁 (17:00-21:00)"
    LATE = "늦은시간 (21:00-24:00)"
    FLEXIBLE = "시간 미정"

class Coordinates(BaseModel):
    """좌표 모델"""
    lat: float = Field(..., description="위도")
    lng: float = Field(..., description="경도")
    
    if PYDANTIC_V2:
        @field_validator('lat')
        @classmethod
        def validate_latitude(cls, v):
            if not -90 <= v <= 90:
                raise ValueError('위도는 -90과 90 사이여야 합니다')
            return v
        
        @field_validator('lng')
        @classmethod
        def validate_longitude(cls, v):
            if not -180 <= v <= 180:
                raise ValueError('경도는 -180과 180 사이여야 합니다')
            return v
        
        @model_validator(mode='after')
        def validate_korea_bounds(self):
            """대한민국 영역 내 좌표 검증"""
            lat, lng = self.lat, self.lng
            if lat and lng:
                # 대한민국 대략적 경계 (경고만 하고 통과)
                if not (33.0 <= lat <= 43.0 and 124.0 <= lng <= 132.0):
                    pass  # 해외 모임도 가능하므로 경고만
            return self
    else:
        # Pydantic v1 호환
        @field_validator('lat')
        def validate_latitude(cls, v):
            if not -90 <= v <= 90:
                raise ValueError('위도는 -90과 90 사이여야 합니다')
            return v
        
        @field_validator('lng')
        def validate_longitude(cls, v):
            if not -180 <= v <= 180:
                raise ValueError('경도는 -180과 180 사이여야 합니다')
            return v
    
    def distance_to(self, other: 'Coordinates') -> float:
        """다른 좌표까지의 거리 계산 (km)"""
        from math import radians, cos, sin, asin, sqrt
        
        lat1, lng1 = radians(self.lat), radians(self.lng)
        lat2, lng2 = radians(other.lat), radians(other.lng)
        
        dlat = lat2 - lat1
        dlng = lng2 - lng1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlng/2)**2
        return 2 * 6371 * asin(sqrt(a))  # 지구 반지름 6371km

class Participant(BaseModel):
    """참석자 모델"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8], description="참석자 고유 ID")
    name: str = Field(..., min_length=1, max_length=20, description="참석자 이름")
    coordinates: Coordinates = Field(..., description="참석자 위치 좌표")
    address: str = Field(..., min_length=1, description="주소")
    joined_at: datetime = Field(default_factory=datetime.now, description="참석 시간")
    device_info: Optional[str] = Field(default=None, description="기기 정보")
    user_agent: Optional[str] = Field(default=None, description="사용자 에이전트")
    ip_address: Optional[str] = Field(default=None, description="IP 주소")
    
    if PYDANTIC_V2:
        @field_validator('name')
        @classmethod
        def validate_name(cls, v):
            if not v or not v.strip():
                raise ValueError('이름을 입력해주세요')
            
            # 특수문자 제한
            import re
            if not re.match(r'^[가-힣a-zA-Z0-9\s\-_]+$', v.strip()):
                raise ValueError('이름에는 한글, 영문, 숫자, 공백, 하이픈(-), 언더스코어(_)만 사용할 수 있습니다')
            
            return v.strip()
        
        @field_validator('address')
        @classmethod
        def validate_address(cls, v):
            if not v or len(v.strip()) < 3:
                raise ValueError('주소를 3글자 이상 입력해주세요')
            return v.strip()
    else:
        # Pydantic v1 호환
        @field_validator('name')
        def validate_name(cls, v):
            if not v or not v.strip():
                raise ValueError('이름을 입력해주세요')
            
            import re
            if not re.match(r'^[가-힣a-zA-Z0-9\s\-_]+$', v.strip()):
                raise ValueError('이름에는 한글, 영문, 숫자, 공백, 하이픈(-), 언더스코어(_)만 사용할 수 있습니다')
            
            return v.strip()
        
        @field_validator('address')
        def validate_address(cls, v):
            if not v or len(v.strip()) < 3:
                raise ValueError('주소를 3글자 이상 입력해주세요')
            return v.strip()
    
    def get_travel_time_to(self, destination: Coordinates, mode: TransportMode = TransportMode.PUBLIC) -> int:
        """목적지까지의 예상 이동 시간 계산 (분)"""
        distance_km = self.coordinates.distance_to(destination)
        
        # 교통 수단별 평균 속도 (km/h)
        speed_map = {
            TransportMode.WALK: 5,
            TransportMode.PUBLIC: 25,
            TransportMode.CAR: 30,
            TransportMode.MIXED: 25
        }
        
        speed = speed_map.get(mode, 25)
        return max(int(distance_km / speed * 60), 5)  # 최소 5분
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

class MeetingConditions(BaseModel):
    """모임 조건 모델"""
    budget_min: int = Field(default=10000, ge=0, description="최소 예산")
    budget_max: int = Field(default=50000, ge=0, description="최대 예산")
    food_categories: List[str] = Field(default=[], description="선호 음식 카테고리")
    meeting_time: MeetingTime = Field(default=MeetingTime.DINNER, description="모임 시간대")
    transport_mode: TransportMode = Field(default=TransportMode.PUBLIC, description="주요 교통수단")
    special_requirements: List[str] = Field(default=[], description="특별 요구사항")
    memo: Optional[str] = Field(default=None, max_length=500, description="추가 메모")
    meeting_date: Optional[datetime] = Field(default=None, description="모임 예정일")
    
    if PYDANTIC_V2:
        @field_validator('budget_max')
        @classmethod
        def validate_budget_range(cls, v, info):
            if info.data and 'budget_min' in info.data and v < info.data['budget_min']:
                raise ValueError('최대 예산은 최소 예산보다 커야 합니다')
            return v
        
        @field_validator('food_categories')
        @classmethod
        def validate_food_categories(cls, v):
            return list(set(v)) if v else []
        
        @field_validator('special_requirements')
        @classmethod
        def validate_special_requirements(cls, v):
            return list(set(v)) if v else []
    else:
        # Pydantic v1 호환
        @field_validator('budget_max')
        def validate_budget_range(cls, v, values):
            if 'budget_min' in values and v < values['budget_min']:
                raise ValueError('최대 예산은 최소 예산보다 커야 합니다')
            return v
        
        @field_validator('food_categories')
        def validate_food_categories(cls, v):
            return list(set(v)) if v else []
        
        @field_validator('special_requirements')
        def validate_special_requirements(cls, v):
            return list(set(v)) if v else []
    
    def get_budget_range_text(self) -> str:
        """예산 범위 텍스트 반환"""
        return f"{self.budget_min:,}원 ~ {self.budget_max:,}원"
    
    def matches_budget(self, price: int) -> bool:
        """가격이 예산 범위에 맞는지 확인"""
        return self.budget_min <= price <= self.budget_max

class Place(BaseModel):
    """장소 모델"""
    id: str = Field(..., description="장소 고유 ID")
    name: str = Field(..., description="장소 이름")
    category: str = Field(..., description="음식 카테고리")
    address: str = Field(..., description="주소")
    coordinates: Coordinates = Field(..., description="장소 좌표")
    rating: float = Field(default=0.0, ge=0.0, le=5.0, description="평점")
    review_count: int = Field(default=0, ge=0, description="리뷰 수")
    price_range: Optional[str] = Field(default=None, description="가격대")
    price_min: Optional[int] = Field(default=None, description="최소 가격")
    price_max: Optional[int] = Field(default=None, description="최대 가격")
    phone: Optional[str] = Field(default=None, description="전화번호")
    operating_hours: Optional[str] = Field(default=None, description="영업시간")
    website: Optional[str] = Field(default=None, description="웹사이트")
    special_features: List[str] = Field(default=[], description="특별 기능")
    
    # 추천 관련 필드
    distance_from_center: Optional[float] = Field(default=None, description="중심점으로부터 거리(m)")
    recommendation_score: Optional[float] = Field(default=None, ge=0.0, le=100.0, description="추천 점수")
    score_breakdown: Optional[Dict[str, float]] = Field(default=None, description="점수 세부내역")

class MeetingSession(BaseModel):
    """모임 세션 메인 모델"""
    session_id: str = Field(..., min_length=6, max_length=12, description="세션 고유 ID")
    title: str = Field(..., min_length=1, max_length=100, description="모임 제목")
    creator: str = Field(..., min_length=1, max_length=20, description="생성자 이름")
    expected_count: int = Field(..., ge=2, le=50, description="예상 참석자 수")
    
    # 시간 정보
    created_at: datetime = Field(default_factory=datetime.now, description="생성 시간")
    expires_at: datetime = Field(
        default_factory=lambda: datetime.now() + timedelta(hours=24),
        description="만료 시간"
    )
    last_updated: datetime = Field(default_factory=datetime.now, description="마지막 업데이트 시간")
    
    # 상태 및 데이터
    status: SessionStatus = Field(default=SessionStatus.COLLECTING, description="세션 상태")
    participants: List[Participant] = Field(default=[], description="참석자 목록")
    conditions: Optional[MeetingConditions] = Field(default=None, description="모임 조건")
    
    # 메타데이터
    metadata: Dict[str, Any] = Field(default={}, description="추가 메타데이터")
    
    if PYDANTIC_V2:
        @field_validator('session_id')
        @classmethod
        def validate_session_id(cls, v):
            import re
            if not re.match(r'^[A-Z0-9]{6,12}$', v):
                raise ValueError('세션 ID는 6-12자의 영문 대문자와 숫자로만 구성되어야 합니다')
            return v
        
        @field_validator('title')
        @classmethod
        def validate_title(cls, v):
            if not v or not v.strip():
                raise ValueError('모임 제목을 입력해주세요')
            return v.strip()
        
        @field_validator('creator')
        @classmethod
        def validate_creator(cls, v):
            if not v or not v.strip():
                raise ValueError('생성자 이름을 입력해주세요')
            return v.strip()
        
        @model_validator(mode='after')
        def validate_expires_at(self):
            """만료 시간이 생성 시간보다 늦은지 확인"""
            if self.expires_at <= self.created_at:
                self.expires_at = self.created_at + timedelta(hours=24)
            return self
    else:
        # Pydantic v1 호환
        @field_validator('session_id')
        def validate_session_id(cls, v):
            import re
            if not re.match(r'^[A-Z0-9]{6,12}$', v):
                raise ValueError('세션 ID는 6-12자의 영문 대문자와 숫자로만 구성되어야 합니다')
            return v
        
        @field_validator('title')
        def validate_title(cls, v):
            if not v or not v.strip():
                raise ValueError('모임 제목을 입력해주세요')
            return v.strip()
        
        @field_validator('creator')
        def validate_creator(cls, v):
            if not v or not v.strip():
                raise ValueError('생성자 이름을 입력해주세요')
            return v.strip()
    
    def update_last_updated(self):
        """마지막 업데이트 시간 갱신"""
        self.last_updated = datetime.now()
    
    def is_expired(self) -> bool:
        """세션 만료 여부 확인"""
        return datetime.now() > self.expires_at
    
    def get_participation_rate(self) -> float:
        """참석률 계산"""
        return len(self.participants) / self.expected_count if self.expected_count > 0 else 0.0
    
    def is_ready_for_calculation(self) -> bool:
        """중간점 계산 준비 완료 여부"""
        return len(self.participants) >= 2  # 최소 2명
    
    def is_complete(self) -> bool:
        """모든 참석자 위치 선택 완료 여부"""
        return len(self.participants) >= self.expected_count
    
    def add_participant(self, participant: Participant) -> bool:
        """참석자 추가"""
        # 중복 이름 체크
        existing_names = [p.name for p in self.participants]
        if participant.name in existing_names:
            raise ValueError(f'이미 {participant.name}님이 참석하셨습니다')
        
        # 정원 초과 체크
        if len(self.participants) >= self.expected_count:
            raise ValueError('정원이 초과되었습니다')
        
        self.participants.append(participant)
        self.update_last_updated()
        
        # 상태 업데이트
        if self.is_complete():
            self.status = SessionStatus.READY
        
        return True
    
    def get_summary(self) -> Dict[str, Any]:
        """세션 요약 정보"""
        return {
            "session_id": self.session_id,
            "title": self.title,
            "creator": self.creator,
            "status": self.status.value,
            "participants": f"{len(self.participants)}/{self.expected_count}",
            "participation_rate": f"{self.get_participation_rate():.1%}",
            "is_ready": self.is_ready_for_calculation(),
            "is_complete": self.is_complete(),
            "is_expired": self.is_expired(),
            "last_updated": self.last_updated.strftime("%Y-%m-%d %H:%M:%S")
        }
    
    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

# 편의 함수들
def create_session_id() -> str:
    """새로운 세션 ID 생성"""
    import secrets
    import string
    return ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))

def create_default_conditions() -> MeetingConditions:
    """기본 모임 조건 생성"""
    return MeetingConditions(
        budget_min=20000,
        budget_max=50000,
        food_categories=["한식"],
        meeting_time=MeetingTime.DINNER,
        transport_mode=TransportMode.PUBLIC
    )

def create_participant_from_form(name: str, lat: float, lng: float, address: str) -> Participant:
    """폼 데이터로부터 참석자 객체 생성"""
    return Participant(
        name=name,
        coordinates=Coordinates(lat=lat, lng=lng),
        address=address,
        joined_at=datetime.now()
    )