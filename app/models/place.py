# app/models/place.py

"""
장소 및 추천 데이터 모델
"""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field, validator

class Place(BaseModel):
    """장소 정보 모델"""
    
    name: str = Field(..., description="장소명")
    category: str = Field(default="", description="카테고리")
    address: str = Field(..., description="주소")
    coordinates: Dict[str, float] = Field(..., description="위치 좌표")
    phone: str = Field(default="", description="전화번호")
    rating: float = Field(default=0.0, ge=0.0, le=5.0, description="평점")
    review_count: int = Field(default=0, ge=0, description="리뷰 수")
    price_range: Optional[str] = Field(default=None, description="가격대")
    description: str = Field(default="", description="설명")
    link: str = Field(default="", description="상세 정보 링크")
    features: List[str] = Field(default=[], description="특징 목록")
    
    @validator('coordinates')
    def validate_coordinates(cls, v):
        """좌표 유효성 검증"""
        if not isinstance(v, dict) or 'lat' not in v or 'lng' not in v:
            raise ValueError('좌표는 lat, lng 키를 포함한 딕셔너리여야 합니다')
        
        try:
            lat = float(v['lat'])
            lng = float(v['lng'])
        except (ValueError, TypeError):
            raise ValueError('위도와 경도는 숫자여야 합니다')
            
        return {'lat': lat, 'lng': lng}
    
    @validator('name')
    def validate_name(cls, v):
        """장소명 유효성 검증"""
        if not v or not v.strip():
            raise ValueError('장소명은 필수입니다')
        return v.strip()
    
    @validator('address')
    def validate_address(cls, v):
        """주소 유효성 검증"""
        if not v or not v.strip():
            raise ValueError('주소는 필수입니다')
        return v.strip()
    
    class Config:
        use_enum_values = True
        
    def to_dict(self) -> Dict:
        """딕셔너리로 변환"""
        return {
            'name': self.name,
            'category': self.category,
            'address': self.address,
            'coordinates': self.coordinates,
            'phone': self.phone,
            'rating': self.rating,
            'review_count': self.review_count,
            'price_range': self.price_range,
            'description': self.description,
            'link': self.link,
            'features': self.features
        }

class PlaceRecommendation(BaseModel):
    """장소 추천 정보 모델"""
    
    place: Place = Field(..., description="장소 정보")
    recommendation_score: float = Field(..., ge=0.0, le=1.0, description="추천 점수")
    distance_score: float = Field(..., ge=0.0, le=1.0, description="거리 점수")
    rating_score: float = Field(..., ge=0.0, le=1.0, description="평점 점수")
    price_score: float = Field(..., ge=0.0, le=1.0, description="가격 점수")
    convenience_score: float = Field(..., ge=0.0, le=1.0, description="편의성 점수")
    reasons: List[str] = Field(default=[], description="추천 이유")
    
    class Config:
        use_enum_values = True
        
    def to_dict(self) -> Dict:
        """딕셔너리로 변환"""
        return {
            'place': self.place.to_dict(),
            'recommendation_score': self.recommendation_score,
            'distance_score': self.distance_score,
            'rating_score': self.rating_score,
            'price_score': self.price_score,
            'convenience_score': self.convenience_score,
            'reasons': self.reasons
        }
    
    @property
    def rank_display(self) -> str:
        """순위 표시용 문자열"""
        if self.recommendation_score >= 0.9:
            return "⭐⭐⭐"
        elif self.recommendation_score >= 0.7:
            return "⭐⭐"
        elif self.recommendation_score >= 0.5:
            return "⭐"
        else:
            return "📍"
    
    @property
    def score_display(self) -> str:
        """점수 표시용 문자열"""
        return f"{self.recommendation_score:.2f}"
    
    @property
    def summary(self) -> str:
        """요약 정보"""
        return f"{self.place.name} - {self.place.address} (점수: {self.score_display})"
