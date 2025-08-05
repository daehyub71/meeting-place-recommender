# app/utils/geo_utils.py

"""
지리 계산 유틸리티
- 좌표계 변환
- 거리 계산
- 지리 관련 헬퍼 함수들
"""

import math
from typing import Tuple, Dict, List
from geopy.distance import geodesic

class GeoUtils:
    """지리 계산 유틸리티 클래스"""
    
    @staticmethod
    def calculate_distance(point1: Dict[str, float], point2: Dict[str, float]) -> float:
        """
        두 지점 간 거리 계산 (km)
        
        Args:
            point1: {"lat": float, "lng": float}
            point2: {"lat": float, "lng": float}
            
        Returns:
            거리 (km)
        """
        coords1 = (point1["lat"], point1["lng"])
        coords2 = (point2["lat"], point2["lng"])
        return geodesic(coords1, coords2).kilometers
    
    @staticmethod
    def is_valid_korean_coordinates(lat: float, lng: float) -> bool:
        """
        한국 내 유효한 좌표인지 확인
        
        Args:
            lat: 위도
            lng: 경도
            
        Returns:
            유효성 여부
        """
        return 33.0 <= lat <= 38.5 and 124.0 <= lng <= 132.0
    
    @staticmethod
    def calculate_center_point(points: List[Dict[str, float]]) -> Dict[str, float]:
        """
        여러 지점의 중심점 계산
        
        Args:
            points: [{"lat": float, "lng": float}, ...]
            
        Returns:
            중심점 {"lat": float, "lng": float}
        """
        if not points:
            return {"lat": 0.0, "lng": 0.0}
        
        total_lat = sum(point["lat"] for point in points)
        total_lng = sum(point["lng"] for point in points)
        
        return {
            "lat": total_lat / len(points),
            "lng": total_lng / len(points)
        }
    
    @staticmethod
    def calculate_bounding_box(points: List[Dict[str, float]], margin_km: float = 1.0) -> Dict:
        """
        지점들을 포함하는 경계 박스 계산
        
        Args:
            points: 지점 리스트
            margin_km: 여백 (km)
            
        Returns:
            경계 박스 정보
        """
        if not points:
            return {
                "min_lat": 0.0, "max_lat": 0.0,
                "min_lng": 0.0, "max_lng": 0.0
            }
        
        lats = [point["lat"] for point in points]
        lngs = [point["lng"] for point in points]
        
        min_lat, max_lat = min(lats), max(lats)
        min_lng, max_lng = min(lngs), max(lngs)
        
        # 여백 추가 (대략적인 계산)
        lat_margin = margin_km / 111.0  # 1도 ≈ 111km
        lng_margin = margin_km / (111.0 * math.cos(math.radians((min_lat + max_lat) / 2)))
        
        return {
            "min_lat": min_lat - lat_margin,
            "max_lat": max_lat + lat_margin,
            "min_lng": min_lng - lng_margin,
            "max_lng": max_lng + lng_margin
        }
    
    @staticmethod
    def point_in_circle(center: Dict[str, float], point: Dict[str, float], radius_km: float) -> bool:
        """
        점이 원 안에 있는지 확인
        
        Args:
            center: 중심점
            point: 확인할 점
            radius_km: 반지름 (km)
            
        Returns:
            원 안에 있는지 여부
        """
        distance = GeoUtils.calculate_distance(center, point)
        return distance <= radius_km
    
    @staticmethod
    def meters_to_degrees(meters: float, lat: float) -> Tuple[float, float]:
        """
        미터를 위도/경도 차이로 변환
        
        Args:
            meters: 미터 단위 거리
            lat: 기준 위도
            
        Returns:
            (위도 차이, 경도 차이)
        """
        lat_diff = meters / 111320.0  # 1도 위도 ≈ 111.32km
        lng_diff = meters / (111320.0 * math.cos(math.radians(lat)))
        
        return lat_diff, lng_diff
    
    @staticmethod
    def format_coordinates(lat: float, lng: float, precision: int = 6) -> str:
        """
        좌표를 문자열로 포맷팅
        
        Args:
            lat: 위도
            lng: 경도
            precision: 소수점 자릿수
            
        Returns:
            포맷된 좌표 문자열
        """
        return f"{lat:.{precision}f}, {lng:.{precision}f}"
