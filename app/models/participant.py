# app/models/participant.py

"""
참석자 데이터 모델
"""

from datetime import datetime
from typing import Dict, Optional
from pydantic import BaseModel, Field, validator

class Participant(BaseModel):
    """참석자 정보 모델"""
    
    id: str = Field(..., description="참석자 고유 ID")
    name: str = Field(..., min_length=1, max_length=20, description="참석자 이름")
    coordinates: Dict[str, float] = Field(..., description="위치 좌표")
    address: str = Field(..., description="주소")
    joined_at: datetime = Field(default_factory=datetime.now, description="참석 시간")
    device_info: str = Field(default="unknown", description="디바이스 정보")
    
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
        
        # 한국 영역 내 좌표 검증
        if not (33.0 <= lat <= 38.5 and 124.0 <= lng <= 132.0):
            raise ValueError('유효하지 않은 위치입니다 (한국 영역 외)')
            
        return {'lat': lat, 'lng': lng}
    
    @validator('name')
    def validate_name(cls, v):
        """이름 유효성 검증"""
        if not v or not v.strip():
            raise ValueError('이름은 필수입니다')
        return v.strip()
    
    @validator('address')
    def validate_address(cls, v):
        """주소 유효성 검증"""
        if not v or not v.strip():
            raise ValueError('주소는 필수입니다')
        return v.strip()
    
    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
        
    def to_dict(self) -> Dict:
        """딕셔너리로 변환"""
        return {
            'id': self.id,
            'name': self.name,
            'coordinates': self.coordinates,
            'address': self.address,
            'joined_at': self.joined_at.isoformat(),
            'device_info': self.device_info
        }
