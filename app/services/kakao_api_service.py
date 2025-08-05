# app/services/kakao_api_service.py
"""
Kakao Map API 연동 서비스
- 주소 검색 및 좌표 변환
- 키워드로 장소 검색
- 좌표를 주소로 변환
"""

import asyncio
import aiohttp
import json
import os
from typing import Dict, List, Optional
import streamlit as st

class KakaoMapAPIService:
    def __init__(self):
        # Kakao REST API 키 (JavaScript 키가 아님!)
        self.rest_api_key = os.getenv('KAKAO_REST_API_KEY', '')
        
        # API 엔드포인트
        self.geocoding_url = "https://dapi.kakao.com/v2/local/search/address.json"
        self.keyword_search_url = "https://dapi.kakao.com/v2/local/search/keyword.json"
        self.coord_to_address_url = "https://dapi.kakao.com/v2/local/geo/coord2address.json"
        self.category_search_url = "https://dapi.kakao.com/v2/local/search/category.json"
        
        # 헤더 설정
        self.headers = {
            "Authorization": f"KakaoAK {self.rest_api_key}",
            "Content-Type": "application/json"
        }
    
    def is_configured(self) -> bool:
        """API 설정 여부 확인"""
        return bool(
            self.rest_api_key and 
            len(self.rest_api_key) > 20 and
            self.rest_api_key not in ['your_kakao_rest_api_key', '']
        )
    
    def get_mock_data(self, query_type: str, **kwargs) -> Dict:
        """API 실패 시 사용할 목 데이터"""
        if query_type == "geocoding":
            address = kwargs.get('address', '')
            # 주요 지역별 샘플 좌표
            mock_locations = {
                "강남": {"latitude": 37.4979, "longitude": 127.0276, "address": "서울특별시 강남구 역삼동"},
                "홍대": {"latitude": 37.5558, "longitude": 126.9226, "address": "서울특별시 마포구 서교동"},
                "건대": {"latitude": 37.5401, "longitude": 127.0695, "address": "서울특별시 광진구 화양동"},
                "신촌": {"latitude": 37.5556, "longitude": 126.9368, "address": "서울특별시 서대문구 신촌동"},
                "잠실": {"latitude": 37.5133, "longitude": 127.1006, "address": "서울특별시 송파구 잠실동"},
                "이태원": {"latitude": 37.5345, "longitude": 126.9947, "address": "서울특별시 용산구 이태원동"},
                "명동": {"latitude": 37.5636, "longitude": 126.9866, "address": "서울특별시 중구 명동"},
                "부산": {"latitude": 35.1796, "longitude": 129.0756, "address": "부산광역시 중구"},
                "대구": {"latitude": 35.8714, "longitude": 128.6014, "address": "대구광역시 중구"},
                "인천": {"latitude": 37.4563, "longitude": 126.7052, "address": "인천광역시 중구"}
            }
            
            # 주소에서 키워드 찾기
            for keyword, location in mock_locations.items():
                if keyword in address:
                    return location
            
            # 기본값: 서울시청
            return {"latitude": 37.5665, "longitude": 126.9780, "address": "서울특별시 중구 태평로1가"}
        
        elif query_type == "reverse_geocoding":
            lat = kwargs.get('lat', 37.5665)
            lng = kwargs.get('lng', 126.9780)
            return {"address": f"서울특별시 중구 (위도: {lat:.4f}, 경도: {lng:.4f})"}
        
        elif query_type == "places":
            query = kwargs.get('query', '')
            return [
                {
                    "name": f"맛있는 {query} 1번점",
                    "category": "음식점 > 한식",
                    "address": "서울특별시 강남구 역삼동 123-45",
                    "road_address": "서울특별시 강남구 테헤란로 123",
                    "phone": "02-1234-5678",
                    "url": "http://place.map.kakao.com/12345",
                    "latitude": 37.4979,
                    "longitude": 127.0276,
                    "distance": 150
                },
                {
                    "name": f"유명한 {query} 2번점",
                    "category": "음식점 > 일식",
                    "address": "서울특별시 강남구 논현동 234-56", 
                    "road_address": "서울특별시 강남구 강남대로 234",
                    "phone": "02-2345-6789",
                    "url": "http://place.map.kakao.com/23456",
                    "latitude": 37.5048,
                    "longitude": 127.0317,
                    "distance": 280
                },
                {
                    "name": f"인기 {query} 3번점",
                    "category": "음식점 > 중식",
                    "address": "서울특별시 강남구 삼성동 345-67",
                    "road_address": "서울특별시 강남구 봉은사로 345", 
                    "phone": "02-3456-7890",
                    "url": "http://place.map.kakao.com/34567",
                    "latitude": 37.5147,
                    "longitude": 127.0522,
                    "distance": 520
                }
            ]
        
        return {}
    
    async def geocoding(self, address: str) -> Optional[Dict]:
        """주소를 좌표로 변환"""
        if not self.is_configured():
            from app.utils.logger import get_logger
            logger = get_logger()
            logger.warning(f"Kakao API 미설정. Mock 데이터 사용: {address}")
            return self.get_mock_data("geocoding", address=address)
        
        params = {
            "query": address,
            "analyze_type": "similar"  # 유사한 주소 포함
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    self.geocoding_url,
                    headers=self.headers,
                    params=params
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_geocoding_response(data)
                    else:
                        from app.utils.logger import get_logger
                        logger = get_logger()
                        logger.warning(f"Kakao 지오코딩 API 오류: {response.status}")
                        return self.get_mock_data("geocoding", address=address)
        except Exception as e:
            from app.utils.logger import get_logger
            logger = get_logger()
            logger.warning(f"지오코딩 요청 실패: {e}")
            return self.get_mock_data("geocoding", address=address)
    
    async def reverse_geocoding(self, lat: float, lng: float) -> Optional[Dict]:
        """좌표를 주소로 변환"""
        if not self.is_configured():
            return self.get_mock_data("reverse_geocoding", lat=lat, lng=lng)
        
        params = {
            "x": lng,  # 경도
            "y": lat   # 위도
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    self.coord_to_address_url,
                    headers=self.headers,
                    params=params
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_reverse_geocoding_response(data)
                    else:
                        from app.utils.logger import get_logger
                        logger = get_logger()
                        logger.warning(f"Kakao 역지오코딩 API 오류: {response.status}")
                        return self.get_mock_data("reverse_geocoding", lat=lat, lng=lng)
        except Exception as e:
            from app.utils.logger import get_logger
            logger = get_logger()
            logger.warning(f"역지오코딩 요청 실패: {e}")
            return self.get_mock_data("reverse_geocoding", lat=lat, lng=lng)
    
    async def search_places(self, query: str, lat: float = None, lng: float = None, 
                          radius: int = 1000, size: int = 15) -> List[Dict]:
        """키워드로 장소 검색"""
        if not self.is_configured():
            from app.utils.logger import get_logger
            logger = get_logger()
            logger.warning(f"Kakao API 미설정. Mock 데이터 반환: {query}")
            return self.get_mock_data("places", query=query)
        
        params = {
            "query": query,
            "size": min(size, 15),  # 최대 15개
            "sort": "accuracy"      # 정확도순 정렬
        }
        
        # 중심 좌표가 있으면 반경 검색
        if lat and lng:
            params.update({
                "x": lng,
                "y": lat,
                "radius": radius
            })
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    self.keyword_search_url,
                    headers=self.headers,
                    params=params
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_place_search_response(data, lat, lng)
                    else:
                        from app.utils.logger import get_logger
                        logger = get_logger()
                        logger.warning(f"Kakao 장소검색 API 오류: {response.status}")
                        return self.get_mock_data("places", query=query)
        except Exception as e:
            from app.utils.logger import get_logger
            logger = get_logger()
            logger.warning(f"장소 검색 실패: {e}")
            return self.get_mock_data("places", query=query)
    
    def _parse_geocoding_response(self, data: Dict) -> Optional[Dict]:
        """지오코딩 응답 파싱"""
        if data.get("documents") and len(data["documents"]) > 0:
            doc = data["documents"][0]
            
            # 도로명 주소가 있으면 우선 사용
            if doc.get("road_address"):
                result = {
                    "latitude": float(doc["road_address"]["y"]),
                    "longitude": float(doc["road_address"]["x"]),
                    "address": doc["road_address"]["address_name"]
                }
            else:
                # 지번 주소 사용
                result = {
                    "latitude": float(doc["address"]["y"]),
                    "longitude": float(doc["address"]["x"]),
                    "address": doc["address"]["address_name"]
                }
            
            return result
        return None
    
    def _parse_reverse_geocoding_response(self, data: Dict) -> Optional[Dict]:
        """역지오코딩 응답 파싱"""
        if data.get("documents") and len(data["documents"]) > 0:
            doc = data["documents"][0]
            
            # 도로명 주소 우선
            if doc.get("road_address"):
                address = doc["road_address"]["address_name"]
            else:
                address = doc["address"]["address_name"]
            
            return {"address": address}
        return None
    
    def _parse_place_search_response(self, data: Dict, center_lat: float = None, 
                                   center_lng: float = None) -> List[Dict]:
        """장소 검색 응답 파싱"""
        places = []
        
        if data.get("documents"):
            for doc in data["documents"]:
                place = {
                    "name": doc.get("place_name", ""),
                    "category": doc.get("category_name", ""),
                    "address": doc.get("address_name", ""),
                    "road_address": doc.get("road_address_name", ""),
                    "phone": doc.get("phone", ""),
                    "url": doc.get("place_url", ""),
                    "latitude": float(doc.get("y", 0)),
                    "longitude": float(doc.get("x", 0)),
                    "distance": int(doc.get("distance", 0)) if doc.get("distance") else None
                }
                
                # 중심점에서의 거리 계산 (API에서 제공하지 않는 경우)
                if center_lat and center_lng and not place["distance"]:
                    from geopy.distance import geodesic
                    center = (center_lat, center_lng)
                    place_coord = (place["latitude"], place["longitude"])
                    place["distance_km"] = round(geodesic(center, place_coord).kilometers, 2)
                
                places.append(place)
        
        return places

# 싱글톤 인스턴스
kakao_api = KakaoMapAPIService()

# Streamlit에서 사용할 동기 함수들
def geocoding_sync(address: str) -> Optional[Dict]:
    """동기 버전 지오코딩"""
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(kakao_api.geocoding(address))
        loop.close()
        return result
    except Exception as e:
        print(f"지오코딩 실패: {e}")
        return None

def search_places_sync(query: str, lat: float = None, lng: float = None) -> List[Dict]:
    """동기 버전 장소 검색"""
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(kakao_api.search_places(query, lat, lng))
        loop.close()
        return result
    except Exception as e:
        print(f"장소 검색 실패: {e}")
        return []

def reverse_geocoding_sync(lat: float, lng: float) -> Optional[Dict]:
    """동기 버전 역지오코딩"""
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(kakao_api.reverse_geocoding(lat, lng))
        loop.close()
        return result
    except Exception as e:
        print(f"역지오코딩 실패: {e}")
        return None

# 카테고리 코드 상수
KAKAO_CATEGORIES = {
    "음식점": "FD6",      # 음식점
    "카페": "CE7",        # 카페
    "편의점": "CS2",      # 편의점
    "지하철역": "SW8",    # 지하철역
    "버스정류장": "BUS",  # 버스정류장
    "주차장": "PK6",      # 주차장
    "병원": "HP8",        # 병원
    "약국": "PM9",        # 약국
    "은행": "BK9",        # 은행
    "숙박": "AD5"         # 숙박
}
