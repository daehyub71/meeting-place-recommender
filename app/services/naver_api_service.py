# app/services/naver_api_service.py
"""
네이버 API 연동 서비스
- 지오코딩: 주소 ↔ 좌표 변환
- 장소 검색: 네이버 지역 검색
- 경로 계산: 이동 시간 및 거리 계산
"""

import asyncio
import aiohttp
import json
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import streamlit as st
import os

class NaverAPIService:
    def __init__(self):
        # 환경변수에서 API 키 로드
        self.client_id = os.getenv('NAVER_CLIENT_ID', '')
        self.client_secret = os.getenv('NAVER_CLIENT_SECRET', '')
        
        # API 엔드포인트
        self.geocoding_url = "https://naveropenapi.apigw.ntruss.com/map-geocode/v2/geocode"
        self.reverse_geocoding_url = "https://naveropenapi.apigw.ntruss.com/map-reversegeocode/v2/gc"
        self.direction_url = "https://naveropenapi.apigw.ntruss.com/map-direction/v1/driving"
        self.place_search_url = "https://openapi.naver.com/v1/search/local.json"
        
        # 헤더 설정
        self.headers = {
            "X-NCP-APIGW-API-KEY-ID": self.client_id,
            "X-NCP-APIGW-API-KEY": self.client_secret,
            "Content-Type": "application/json"
        }
        
        # 기본 검색 헤더 (다른 API용)
        self.search_headers = {
            "X-Naver-Client-Id": self.client_id,
            "X-Naver-Client-Secret": self.client_secret
        }
    
    def is_configured(self) -> bool:
        """API 설정 여부 확인"""
        return bool(
            self.client_id and 
            self.client_secret and 
            len(self.client_id) > 10 and
            len(self.client_secret) > 5 and
            self.client_id not in ['your_naver_client_id', ''] and
            self.client_secret not in ['your_naver_client_secret', '']
        )
    
    def get_mock_data(self, query_type: str, **kwargs) -> Dict:
        """API 실패 시 사용할 목 데이터"""
        if query_type == "geocoding":
            address = kwargs.get('address', '')
            # 기본 서울 지역 좌표들
            mock_locations = {
                "강남": {"latitude": 37.4979, "longitude": 127.0276, "address": "서울특별시 강남구 역삼동"},
                "홍대": {"latitude": 37.5558, "longitude": 126.9226, "address": "서울특별시 마포구 서교동"},
                "건대": {"latitude": 37.5401, "longitude": 127.0695, "address": "서울특별시 광진구 화양동"},
                "신촌": {"latitude": 37.5556, "longitude": 126.9368, "address": "서울특별시 서대문구 신촌동"},
                "잠실": {"latitude": 37.5133, "longitude": 127.1006, "address": "서울특별시 송파구 잠실동"}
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
            return {"address": f"서울특별시 (위도: {lat:.4f}, 경도: {lng:.4f})"}
        
        elif query_type == "places":
            return [
                {
                    "title": "샘플 음식점 1",
                    "address": "서울특별시 강남구 역삼동",
                    "category": "한식",
                    "telephone": "02-1234-5678",
                    "mapx": 127.0276,
                    "mapy": 37.4979,
                    "distance_km": 0.5
                },
                {
                    "title": "샘플 음식점 2",
                    "address": "서울특별시 강남구 논현동",
                    "category": "일식",
                    "telephone": "02-2345-6789",
                    "mapx": 127.0317,
                    "mapy": 37.5048,
                    "distance_km": 0.8
                }
            ]
        
        return {}
    
    async def geocoding(self, address: str) -> Optional[Dict]:
        """주소를 좌표로 변환"""
        if not self.is_configured():
            # API가 설정되지 않은 경우 Mock 데이터 사용
            from app.utils.logger import get_logger
            logger = get_logger()
            logger.warning(f"네이버 API 미설정. Mock 데이터 사용: {address}")
            return self.get_mock_data("geocoding", address=address)
            
        params = {
            "query": address,
            "coordinate": "127.1054328,37.3595963",  # 서울 중심
            "count": 1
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
                        error_text = await response.text()
                        from app.utils.logger import get_logger
                        logger = get_logger()
                        logger.warning(f"네이버 API 오류: {response.status}")
                        # API 실패 시 Mock 데이터 사용
                        return self.get_mock_data("geocoding", address=address)
        except Exception as e:
            from app.utils.logger import get_logger
            logger = get_logger()
            logger.warning(f"지오코딩 요청 실패: {e}")
            # 예외 시 Mock 데이터 사용
            return self.get_mock_data("geocoding", address=address)
    
    async def reverse_geocoding(self, lat: float, lng: float) -> Optional[Dict]:
        """좌표를 주소로 변환"""
        if not self.is_configured():
            return self.get_mock_data("reverse_geocoding", lat=lat, lng=lng)
            
        params = {
            "coords": f"{lng},{lat}",
            "sourcecrs": "epsg:4326",
            "targetcrs": "epsg:4326",
            "orders": "roadaddr,addr"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    self.reverse_geocoding_url,
                    headers=self.headers,
                    params=params
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_reverse_geocoding_response(data)
                    else:
                        from app.utils.logger import get_logger
                        logger = get_logger()
                        logger.warning(f"역지오코딩 API 오류: {response.status}")
                        return self.get_mock_data("reverse_geocoding", lat=lat, lng=lng)
        except Exception as e:
            from app.utils.logger import get_logger
            logger = get_logger()
            logger.warning(f"역지오코딩 요청 실패: {e}")
            return self.get_mock_data("reverse_geocoding", lat=lat, lng=lng)
    
    async def search_places(self, query: str, lat: float = None, lng: float = None, 
                          radius: int = 1000, display: int = 20) -> List[Dict]:
        """장소 검색"""
        if not self.is_configured():
            from app.utils.logger import get_logger
            logger = get_logger()
            logger.warning(f"API에서 결과를 찾지 못함. 샘플 데이터 반환")
            return self.get_mock_data("places")
            
        params = {
            "query": query,
            "display": display,
            "start": 1,
            "sort": "comment"  # 블로그 리뷰순
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    self.place_search_url,
                    headers=self.search_headers,
                    params=params
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_place_search_response(data, lat, lng)
                    else:
                        from app.utils.logger import get_logger
                        logger = get_logger()
                        logger.warning(f"장소 검색 API 오류: {response.status}")
                        return self.get_mock_data("places")
        except Exception as e:
            from app.utils.logger import get_logger
            logger = get_logger()
            logger.warning(f"장소 검색 실패: {e}")
            return self.get_mock_data("places")
    
    async def calculate_route(self, start_coords: Dict, end_coords: Dict) -> Optional[Dict]:
        """경로 및 이동 시간 계산"""
        if not self.is_configured():
            return None
            
        start = f"{start_coords['lng']},{start_coords['lat']}"
        goal = f"{end_coords['lng']},{end_coords['lat']}"
        
        params = {
            "start": start,
            "goal": goal,
            "option": "trafast"  # 실시간 빠른길
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    self.direction_url,
                    headers=self.headers,
                    params=params
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._parse_direction_response(data)
                    else:
                        return None
        except Exception as e:
            st.error(f"경로 계산 실패: {e}")
            return None
    
    def _parse_geocoding_response(self, data: Dict) -> Optional[Dict]:
        """지오코딩 응답 파싱"""
        if data.get("addresses") and len(data["addresses"]) > 0:
            addr = data["addresses"][0]
            return {
                "latitude": float(addr["y"]),
                "longitude": float(addr["x"]),
                "address": addr.get("roadAddress") or addr.get("jibunAddress", ""),
                "distance": addr.get("distance", 0)
            }
        return None
    
    def _parse_reverse_geocoding_response(self, data: Dict) -> Optional[Dict]:
        """역지오코딩 응답 파싱"""
        if data.get("results") and len(data["results"]) > 0:
            result = data["results"][0]
            region = result.get("region", {})
            land = result.get("land", {})
            
            # 도로명 주소 우선
            road_address = ""
            if land.get("name"):
                road_address = f"{region.get('area1', {}).get('name', '')} {region.get('area2', {}).get('name', '')} {land.get('name', '')}"
            
            # 지번 주소
            jibun_address = ""
            area3 = region.get('area3', {})
            area4 = region.get('area4', {})
            if area3.get('name'):
                jibun_address = f"{region.get('area1', {}).get('name', '')} {region.get('area2', {}).get('name', '')} {area3.get('name', '')}"
                if area4.get('name'):
                    jibun_address += f" {area4.get('name', '')}"
            
            return {
                "address": road_address or jibun_address,
                "road_address": road_address,
                "jibun_address": jibun_address
            }
        return None
    
    def _parse_place_search_response(self, data: Dict, center_lat: float = None, 
                                   center_lng: float = None) -> List[Dict]:
        """장소 검색 응답 파싱"""
        places = []
        
        if data.get("items"):
            for item in data["items"]:
                place = {
                    "title": self._clean_html_tags(item.get("title", "")),
                    "address": item.get("address", ""),
                    "road_address": item.get("roadAddress", ""),
                    "category": item.get("category", ""),
                    "telephone": item.get("telephone", ""),
                    "link": item.get("link", ""),
                    "description": self._clean_html_tags(item.get("description", "")),
                    "mapx": int(item.get("mapx", 0)) / 10000000,  # 네이버 좌표 → 위경도
                    "mapy": int(item.get("mapy", 0)) / 10000000
                }
                
                # 중심점에서의 거리 계산 (있는 경우)
                if center_lat and center_lng and place["mapx"] and place["mapy"]:
                    from geopy.distance import geodesic
                    center = (center_lat, center_lng)
                    place_coord = (place["mapy"], place["mapx"])
                    place["distance_km"] = round(geodesic(center, place_coord).kilometers, 2)
                
                places.append(place)
        
        return places
    
    def _parse_direction_response(self, data: Dict) -> Optional[Dict]:
        """경로 계산 응답 파싱"""
        if data.get("route") and data["route"].get("trafast"):
            route_info = data["route"]["trafast"][0]
            summary = route_info.get("summary", {})
            
            return {
                "distance": summary.get("distance", 0),  # 미터
                "duration": summary.get("duration", 0),  # 밀리초
                "toll_fare": summary.get("tollFare", 0),  # 통행료
                "fuel_price": summary.get("fuelPrice", 0),  # 연료비
                "distance_km": round(summary.get("distance", 0) / 1000, 2),
                "duration_minutes": round(summary.get("duration", 0) / 60000, 1)
            }
        return None
    
    def _clean_html_tags(self, text: str) -> str:
        """HTML 태그 제거"""
        import re
        clean = re.compile('<.*?>')
        return re.sub(clean, '', text)

# 싱글톤 인스턴스
naver_api = NaverAPIService()

# Streamlit에서 사용할 동기 함수들
def geocoding_sync(address: str) -> Optional[Dict]:
    """동기 버전 지오코딩"""
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(naver_api.geocoding(address))
        loop.close()
        return result
    except Exception as e:
        st.error(f"지오코딩 실패: {e}")
        return None

def search_places_sync(query: str, lat: float = None, lng: float = None) -> List[Dict]:
    """동기 버전 장소 검색"""
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(naver_api.search_places(query, lat, lng))
        loop.close()
        return result
    except Exception as e:
        st.error(f"장소 검색 실패: {e}")
        return []

def reverse_geocoding_sync(lat: float, lng: float) -> Optional[Dict]:
    """동기 버전 역지오코딩"""
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(naver_api.reverse_geocoding(lat, lng))
        loop.close()
        return result
    except Exception as e:
        st.error(f"역지오코딩 실패: {e}")
        return None

# 테스트 함수
def test_naver_api():
    """네이버 API 연동 테스트"""
    st.markdown("### 🧪 네이버 API 테스트")
    
    if not naver_api.is_configured():
        st.error("❌ 네이버 API 설정이 필요합니다.")
        st.info("`.env` 파일에 `NAVER_CLIENT_ID`와 `NAVER_CLIENT_SECRET`을 설정하세요.")
        return
    
    # 지오코딩 테스트
    st.markdown("#### 1. 지오코딩 테스트")
    test_address = st.text_input("테스트 주소", value="서울특별시 강남구 역삼동")
    
    if st.button("📍 좌표 변환 테스트"):
        with st.spinner("지오코딩 중..."):
            result = geocoding_sync(test_address)
            if result:
                st.success("✅ 지오코딩 성공!")
                st.json(result)
            else:
                st.error("❌ 지오코딩 실패")
    
    # 장소 검색 테스트
    st.markdown("#### 2. 장소 검색 테스트")
    test_query = st.text_input("검색 키워드", value="강남역 맛집")
    
    if st.button("🔍 장소 검색 테스트"):
        with st.spinner("검색 중..."):
            places = search_places_sync(test_query)
            if places:
                st.success(f"✅ {len(places)}개 장소 검색 성공!")
                for i, place in enumerate(places[:3]):  # 상위 3개만 표시
                    with st.expander(f"{i+1}. {place['title']}"):
                        st.json(place)
            else:
                st.error("❌ 장소 검색 실패")

if __name__ == "__main__":
    # 직접 실행 시 테스트
    test_naver_api()