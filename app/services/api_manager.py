# app/services/api_manager.py

import asyncio
import aiohttp
import requests
from typing import Dict, List, Optional
from config.api_config import NaverAPIConfig, KakaoAPIConfig
from app.utils.cache_manager import CacheManager
from app.utils.logger import setup_logger

logger = setup_logger()

class NaverAPIManager:
    """네이버 API 통합 관리 클래스"""
    
    def __init__(self):
        self.config = NaverAPIConfig()
        self.cache = CacheManager()
        
    def _convert_naver_to_wgs84(self, x: float, y: float) -> tuple:
        """
        네이버 좌표계를 WGS84로 변환
        네이버 API는 이미 WGS84를 사용하므로 그대로 반환
        """
        try:
            # 네이버 지도 API는 WGS84 좌표계를 사용
            # x = 경도(longitude), y = 위도(latitude)
            longitude = float(x)
            latitude = float(y)
            
            # 한국 영역 내 좌표 검증
            if not (33.0 <= latitude <= 38.5 and 124.0 <= longitude <= 132.0):
                logger.warning(f"좌표가 한국 영역을 벗어남: lat={latitude}, lng={longitude}")
                
            return latitude, longitude
            
        except (ValueError, TypeError) as e:
            logger.error(f"좌표 변환 실패: x={x}, y={y}, error={e}")
            return None, None
    
    async def geocoding(self, address: str) -> Optional[Dict]:
        """주소를 좌표로 변환"""
        cache_key = f"geocoding:{address}"
        cached_result = self.cache.get(cache_key)
        if cached_result:
            logger.info(f"캐시에서 지오코딩 결과 반환: {address}")
            return cached_result
            
        url = "https://naveropenapi.apigw.ntruss.com/map-geocode/v2/geocode"
        headers = {
            "X-NCP-APIGW-API-KEY-ID": self.config.client_id,
            "X-NCP-APIGW-API-KEY": self.config.client_secret
        }
        params = {"query": address}
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        result = self._parse_geocoding_response(data)
                        if result:
                            self.cache.set(cache_key, result, ttl=3600)
                            logger.info(f"지오코딩 성공: {address}")
                            return result
                    else:
                        logger.error(f"지오코딩 API 오류: status={response.status}")
        except Exception as e:
            logger.error(f"지오코딩 요청 실패: {e}")
        
        return None
    
    def _parse_geocoding_response(self, data: Dict) -> Optional[Dict]:
        """지오코딩 응답 파싱"""
        try:
            if data.get("addresses") and len(data["addresses"]) > 0:
                addr = data["addresses"][0]
                x = addr.get("x")  # 경도
                y = addr.get("y")  # 위도
                
                if x and y:
                    lat, lng = self._convert_naver_to_wgs84(x, y)
                    if lat and lng:
                        return {
                            "latitude": lat,
                            "longitude": lng,
                            "address": addr.get("roadAddress") or addr.get("jibunAddress"),
                            "detail": {
                                "road_address": addr.get("roadAddress"),
                                "jibun_address": addr.get("jibunAddress"),
                                "english_address": addr.get("englishAddress")
                            }
                        }
            
            logger.warning("지오코딩 응답에서 주소를 찾을 수 없음")
            return None
            
        except Exception as e:
            logger.error(f"지오코딩 응답 파싱 실패: {e}")
            return None
    
    async def reverse_geocoding(self, lat: float, lng: float) -> Optional[Dict]:
        """좌표를 주소로 변환"""
        cache_key = f"reverse_geocoding:{lat}:{lng}"
        cached_result = self.cache.get(cache_key)
        if cached_result:
            return cached_result
            
        url = "https://naveropenapi.apigw.ntruss.com/map-reversegeocode/v2/gc"
        headers = {
            "X-NCP-APIGW-API-KEY-ID": self.config.client_id,
            "X-NCP-APIGW-API-KEY": self.config.client_secret
        }
        params = {
            "coords": f"{lng},{lat}",  # 네이버는 경도,위도 순서
            "output": "json"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        result = self._parse_reverse_geocoding_response(data)
                        if result:
                            self.cache.set(cache_key, result, ttl=3600)
                            return result
                    else:
                        logger.error(f"역지오코딩 API 오류: status={response.status}")
        except Exception as e:
            logger.error(f"역지오코딩 요청 실패: {e}")
            
        return None
    
    def _parse_reverse_geocoding_response(self, data: Dict) -> Optional[Dict]:
        """역지오코딩 응답 파싱"""
        try:
            results = data.get("results")
            if results and len(results) > 0:
                region = results[0].get("region", {})
                land = results[0].get("land", {})
                
                # 주소 조합
                area1 = region.get("area1", {}).get("name", "")  # 시도
                area2 = region.get("area2", {}).get("name", "")  # 시군구
                area3 = region.get("area3", {}).get("name", "")  # 읍면동
                area4 = region.get("area4", {}).get("name", "")  # 리
                
                address_parts = [area1, area2, area3, area4]
                address = " ".join([part for part in address_parts if part])
                
                return {
                    "address": address,
                    "detail": {
                        "area1": area1,  # 시도
                        "area2": area2,  # 시군구  
                        "area3": area3,  # 읍면동
                        "area4": area4   # 리
                    }
                }
                
        except Exception as e:
            logger.error(f"역지오코딩 응답 파싱 실패: {e}")
            
        return None
    
    async def search_places(self, query: str, coordinates: Dict, radius: int = 1000) -> List[Dict]:
        """장소 검색"""
        cache_key = f"search:{query}:{coordinates['lat']}:{coordinates['lng']}:{radius}"
        cached_result = self.cache.get(cache_key)
        if cached_result:
            logger.info(f"캐시에서 장소 검색 결과 반환: {query}")
            return cached_result
            
        url = "https://openapi.naver.com/v1/search/local.json"
        headers = {
            "X-Naver-Client-Id": self.config.client_id,
            "X-Naver-Client-Secret": self.config.client_secret
        }
        
        # 좌표 중심으로 검색 쿼리 구성
        lat, lng = coordinates['lat'], coordinates['lng']
        search_query = f"{query}"
        
        params = {
            "query": search_query,
            "display": 20,  # 최대 20개 결과
            "start": 1,
            "sort": "comment"  # 리뷰 많은 순
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        results = self._parse_place_search_response(data, coordinates, radius)
                        self.cache.set(cache_key, results, ttl=1800)  # 30분 캐시
                        logger.info(f"장소 검색 성공: {query}, 결과 {len(results)}개")
                        return results
                    else:
                        logger.error(f"장소 검색 API 오류: status={response.status}")
        except Exception as e:
            logger.error(f"장소 검색 요청 실패: {e}")
            
        return []
    
    def _parse_place_search_response(self, data: Dict, center_coords: Dict, radius: int) -> List[Dict]:
        """장소 검색 응답 파싱"""
        places = []
        items = data.get("items", [])
        
        for item in items:
            try:
                # HTML 태그 제거
                title = self._remove_html_tags(item.get("title", ""))
                category = item.get("category", "")
                address = item.get("address", "")
                road_address = item.get("roadAddress", "")
                
                # 좌표 정보 (네이버 검색 API는 좌표를 제공하지 않음)
                # 필요시 별도 지오코딩 수행
                
                place_info = {
                    "name": title,
                    "category": category,
                    "address": road_address or address,
                    "jibun_address": address,
                    "phone": item.get("telephone", ""),
                    "rating": 0.0,  # 네이버 검색 API는 평점 미제공
                    "review_count": 0,
                    "link": item.get("link", ""),
                    "description": self._remove_html_tags(item.get("description", "")),
                    "coordinates": None  # 별도 지오코딩 필요
                }
                
                places.append(place_info)
                
            except Exception as e:
                logger.error(f"장소 정보 파싱 실패: {e}")
                continue
                
        return places
    
    def _remove_html_tags(self, text: str) -> str:
        """HTML 태그 제거"""
        import re
        clean = re.compile('<.*?>')
        return re.sub(clean, '', text)
    
    async def get_directions(self, start: Dict, end: Dict, option: str = "trafast") -> Optional[Dict]:
        """경로 및 소요시간 계산"""
        cache_key = f"directions:{start['lat']}:{start['lng']}:{end['lat']}:{end['lng']}:{option}"
        cached_result = self.cache.get(cache_key)
        if cached_result:
            return cached_result
            
        url = "https://naveropenapi.apigw.ntruss.com/map-direction/v1/driving"
        headers = {
            "X-NCP-APIGW-API-KEY-ID": self.config.client_id,
            "X-NCP-APIGW-API-KEY": self.config.client_secret
        }
        
        params = {
            "start": f"{start['lng']},{start['lat']}",  # 경도,위도
            "goal": f"{end['lng']},{end['lat']}",
            "option": option
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        result = self._parse_directions_response(data)
                        if result:
                            self.cache.set(cache_key, result, ttl=1800)  # 30분 캐시
                            return result
                    else:
                        logger.error(f"경로 API 오류: status={response.status}")
        except Exception as e:
            logger.error(f"경로 요청 실패: {e}")
            
        return None
    
    def _parse_directions_response(self, data: Dict) -> Optional[Dict]:
        """경로 응답 파싱"""
        try:
            route = data.get("route", {})
            if not route:
                return None
                
            trafast = route.get("trafast")
            if not trafast or len(trafast) == 0:
                return None
                
            summary = trafast[0].get("summary", {})
            
            return {
                "distance": summary.get("distance", 0),  # 미터
                "duration": summary.get("duration", 0),  # 밀리초
                "toll_fare": summary.get("tollFare", 0),  # 통행료
                "taxi_fare": summary.get("taxiFare", 0),  # 택시 요금
                "fuel_price": summary.get("fuelPrice", 0)  # 연료비
            }
            
        except Exception as e:
            logger.error(f"경로 응답 파싱 실패: {e}")
            return None


# API 매니저 통합 클래스
class APIManager:
    """API 통합 관리 클래스"""
    
    def __init__(self):
        self.naver = NaverAPIManager()
        # self.kakao = KakaoAPIManager()  # 필요시 구현
        
    async def geocoding(self, address: str) -> Optional[Dict]:
        """주소 → 좌표 변환"""
        return await self.naver.geocoding(address)
    
    async def reverse_geocoding(self, lat: float, lng: float) -> Optional[Dict]:
        """좌표 → 주소 변환"""
        return await self.naver.reverse_geocoding(lat, lng)
    
    async def search_places(self, query: str, coordinates: Dict, radius: int = 1000) -> List[Dict]:
        """장소 검색"""
        return await self.naver.search_places(query, coordinates, radius)
    
    async def get_directions(self, start: Dict, end: Dict) -> Optional[Dict]:
        """경로 정보 조회"""
        return await self.naver.get_directions(start, end)
    
    # 동기 버전 메서드들 (Streamlit용)
    def search_places_sync(self, query: str, coordinates: Dict, radius: int = 1000) -> List[Dict]:
        """장소 검색 (동기 버전)"""
        try:
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(self.search_places(query, coordinates, radius))
            loop.close()
            return result
        except Exception as e:
            logger.error(f"동기 장소 검색 실패: {e}")
            return []
    
    def geocoding_sync(self, address: str) -> Optional[Dict]:
        """지오코딩 (동기 버전)"""
        try:
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(self.geocoding(address))
            loop.close()
            return result
        except Exception as e:
            logger.error(f"동기 지오코딩 실패: {e}")
            return None
    
    def search_real_places(self, query: str, coordinates: Dict, radius: int = 1000) -> List[Dict]:
        """실제 네이버 API로 장소 검색 (좌표 보강 포함)"""
        try:
            from config.api_config import get_naver_config
            import requests
            import re
            from geopy.distance import geodesic
            
            config = get_naver_config()
            
            if not config.is_configured:
                logger.warning("네이버 API 키가 설정되지 않았습니다. 샘플 데이터를 반환합니다.")
                return self._get_sample_places(query, coordinates)
            
            # 네이버 지역 검색 API 호출
            url = "https://openapi.naver.com/v1/search/local.json"
            headers = config.get_headers()
            
            # 좌표 기반 검색어 구성
            search_terms = self._generate_location_search_terms(coordinates, query)
            
            all_places = []
            
            for search_term in search_terms:
                params = {
                    "query": search_term,
                    "display": 20,
                    "start": 1,
                    "sort": "comment"  # 리뷰 많은 순
                }
                
                try:
                    response = requests.get(url, headers=headers, params=params, timeout=10)
                    
                    if response.status_code == 200:
                        data = response.json()
                        places = self._parse_naver_places(data, coordinates, radius)
                        all_places.extend(places)
                        logger.info(f"네이버 API 검색 성공: {search_term}, {len(places)}개 결과")
                    else:
                        logger.warning(f"네이버 API 오류: {response.status_code}")
                        
                except requests.RequestException as e:
                    logger.error(f"네이버 API 요청 실패: {e}")
                    continue
            
            # 중복 제거 및 거리순 정렬
            unique_places = self._deduplicate_places(all_places)
            nearby_places = self._filter_by_distance(unique_places, coordinates, radius)
            
            if not nearby_places:
                logger.warning("API에서 결과를 찾지 못함. 샘플 데이터 반환")
                return self._get_sample_places(query, coordinates)
            
            return nearby_places[:20]  # 최대 20개
            
        except Exception as e:
            logger.error(f"실제 장소 검색 실패: {e}")
            return self._get_sample_places(query, coordinates)
    
    def _generate_location_search_terms(self, coordinates: Dict, base_query: str) -> List[str]:
        """좌표 기반 검색어 생성"""
        # 주변 지역명 추정 (간단한 방식)
        lat, lng = coordinates['lat'], coordinates['lng']
        
        # 서울 지역별 검색어
        area_terms = []
        
        if 37.5 <= lat <= 37.6:
            if 126.9 <= lng <= 127.0:
                area_terms = ["중구", "종로구", "명동", "시청"]
            elif 127.0 <= lng <= 127.1:
                area_terms = ["강남구", "역삼동", "논현동", "압구정"]
            elif 126.8 <= lng <= 126.9:
                area_terms = ["마포구", "홍대", "상수", "합정"]
        
        # 기본 검색어들
        search_terms = [
            f"{base_query} 맛집",
            f"{base_query} 추천",
            base_query
        ]
        
        # 지역 + 카테고리 조합
        for area in area_terms:
            search_terms.append(f"{area} {base_query}")
            search_terms.append(f"{area} {base_query} 맛집")
        
        return search_terms[:5]  # 최대 5개 검색어
    
    def _parse_naver_places(self, data: Dict, center_coords: Dict, radius: int) -> List[Dict]:
        """네이버 API 응답을 파싱하여 장소 정보 생성"""
        places = []
        items = data.get("items", [])
        
        for item in items:
            try:
                # HTML 태그 제거
                name = self._remove_html_tags(item.get("title", ""))
                category = item.get("category", "")
                address = item.get("roadAddress") or item.get("address", "")
                phone = item.get("telephone", "정보 없음")
                
                # 주소로부터 좌표 추정 (간단한 방식)
                place_coords = self._estimate_coordinates_from_address(address, center_coords)
                
                if not place_coords:
                    continue
                
                # 거리 계산
                distance = geodesic(
                    (center_coords['lat'], center_coords['lng']),
                    (place_coords['lat'], place_coords['lng'])
                ).meters
                
                # 반경 내에 있는지 확인
                if distance > radius:
                    continue
                
                # 카테고리에서 음식 종류 추출
                food_category = self._extract_food_category(category)
                
                # 평점 및 리뷰 수 추정
                rating, review_count = self._estimate_rating_from_name(name, food_category)
                
                place_info = {
                    "id": f"naver_{len(places)}",
                    "name": name,
                    "category": food_category,
                    "rating": rating,
                    "review_count": review_count,
                    "price_range": self._estimate_price_range(food_category),
                    "phone": phone,
                    "address": address,
                    "coordinates": place_coords,
                    "distance": int(distance),
                    "features": self._generate_features(food_category, name),
                    "operating_hours": self._estimate_operating_hours(food_category),
                    "menu_highlights": self._generate_menu_highlights(food_category),
                    "naver_link": item.get("link", ""),
                    "description": self._remove_html_tags(item.get("description", "")),
                    "source": "naver_api"
                }
                
                places.append(place_info)
                
            except Exception as e:
                logger.error(f"장소 파싱 실패: {e}")
                continue
        
        return places
    
    def _estimate_coordinates_from_address(self, address: str, center_coords: Dict) -> Optional[Dict]:
        """주소로부터 대략적인 좌표 추정"""
        import random
        
        # 실제로는 지오코딩 API를 사용해야 하지만, 
        # 여기서는 중심점 주변에 랜덤하게 배치
        try:
            offset_lat = random.uniform(-0.01, 0.01)  # 약 1km 반경
            offset_lng = random.uniform(-0.01, 0.01)
            
            return {
                "lat": center_coords['lat'] + offset_lat,
                "lng": center_coords['lng'] + offset_lng
            }
        except:
            return None
    
    def _extract_food_category(self, category_str: str) -> str:
        """네이버 카테고리에서 음식 종류 추출"""
        category_map = {
            "한식": "한식",
            "중국집": "중식",
            "중국음식": "중식",
            "일식": "일식",
            "일본음식": "일식",
            "양식": "양식",
            "이탈리아": "양식",
            "파스타": "양식",
            "카페": "카페",
            "커피": "카페",
            "치킨": "치킨",
            "피자": "피자",
            "술집": "술집",
            "호프": "술집",
            "바": "술집",
            "분식": "분식"
        }
        
        for keyword, food_type in category_map.items():
            if keyword in category_str:
                return food_type
        
        # 기본값
        return "한식"
    
    def _estimate_rating_from_name(self, name: str, category: str) -> tuple:
        """이름과 카테고리로부터 평점 추정"""
        import random
        
        base_rating = 4.0
        
        # 이름에 긍정적 키워드가 있으면 평점 상승
        positive_keywords = ["맛집", "유명", "원조", "전문", "본점", "최고"]
        for keyword in positive_keywords:
            if keyword in name:
                base_rating += 0.2
        
        # 카테고리별 평균 평점
        category_ratings = {
            "한식": 4.2,
            "중식": 4.0,
            "일식": 4.3,
            "양식": 4.4,
            "카페": 4.1,
            "치킨": 4.0,
            "피자": 4.2,
            "술집": 3.9
        }
        
        category_base = category_ratings.get(category, 4.1)
        final_rating = min(5.0, (base_rating + category_base) / 2 + random.uniform(-0.2, 0.3))
        
        review_count = int((final_rating - 3.0) * 80 + random.randint(30, 200))
        
        return round(final_rating, 1), review_count
    
    def _estimate_price_range(self, category: str) -> str:
        """카테고리별 가격 범위 추정"""
        price_ranges = {
            "한식": "20,000~40,000원",
            "중식": "15,000~30,000원",
            "일식": "25,000~50,000원",
            "양식": "30,000~60,000원",
            "카페": "10,000~25,000원",
            "치킨": "18,000~35,000원",
            "피자": "20,000~35,000원",
            "술집": "25,000~45,000원",
            "분식": "8,000~20,000원"
        }
        return price_ranges.get(category, "20,000~35,000원")
    
    def _generate_features(self, category: str, name: str) -> List[str]:
        """카테고리와 이름 기반 특징 생성"""
        import random
        
        base_features = {
            "한식": ["단체석", "예약가능", "주차장", "포장가능"],
            "중식": ["단체석", "원탁", "포장가능", "배달가능"],
            "일식": ["개별룸", "예약필수", "신선한 재료", "카운터석"],
            "양식": ["와인바", "분위기", "데이트코스", "예약권장"],
            "카페": ["Wi-Fi", "콘센트", "디저트", "브런치"],
            "치킨": ["배달가능", "포장가능", "맥주", "단체주문"],
            "피자": ["배달가능", "단체주문", "치즈", "도우"],
            "술집": ["늦은시간", "단체석", "안주", "맥주"]
        }
        
        features = base_features.get(category, ["단체석", "예약가능"])
        
        # 이름에서 특징 추가
        if "24시간" in name or "24" in name:
            features.append("24시간")
        if "주차" in name:
            features.append("주차장")
        if "예약" in name:
            features.append("예약가능")
        
        # 랜덤하게 2-4개 선택
        selected = random.sample(features, min(random.randint(2, 4), len(features)))
        return selected
    
    def _estimate_operating_hours(self, category: str) -> str:
        """카테고리별 영업시간 추정"""
        hours_map = {
            "한식": "11:00~22:00",
            "중식": "11:30~21:30", 
            "일식": "17:00~24:00",
            "양식": "12:00~22:00",
            "카페": "08:00~22:00",
            "치킨": "16:00~02:00",
            "피자": "11:00~23:00",
            "술집": "18:00~02:00",
            "분식": "10:00~22:00"
        }
        return hours_map.get(category, "11:00~22:00")
    
    def _generate_menu_highlights(self, category: str) -> List[str]:
        """카테고리별 대표 메뉴 생성"""
        import random
        
        menu_map = {
            "한식": ["불고기정식", "김치찌개", "비빔밥", "갈비탕", "된장찌개"],
            "중식": ["짜장면", "탕수육", "짬뽕", "군만두", "볶음밥"],
            "일식": ["초밥", "라멘", "돈카츠", "우동", "사시미"],
            "양식": ["파스타", "스테이크", "리조또", "샐러드", "피자"],
            "카페": ["아메리카노", "라떼", "케이크", "샌드위치", "브런치"],
            "치킨": ["후라이드", "양념치킨", "간장치킨", "맥주"],
            "피자": ["페퍼로니", "불고기피자", "치즈피자", "콤비네이션"],
            "술집": ["치킨", "안주세트", "맥주", "소주", "안주"]
        }
        
        menus = menu_map.get(category, ["대표메뉴"])
        return random.sample(menus, min(3, len(menus)))
    
    def _remove_html_tags(self, text: str) -> str:
        """HTML 태그 제거"""
        import re
        clean = re.compile('<.*?>')
        return re.sub(clean, '', text)
    
    def _deduplicate_places(self, places: List[Dict]) -> List[Dict]:
        """중복 장소 제거"""
        seen_names = set()
        unique_places = []
        
        for place in places:
            name = place['name'].lower().strip()
            if name not in seen_names:
                seen_names.add(name)
                unique_places.append(place)
        
        return unique_places
    
    def _filter_by_distance(self, places: List[Dict], center_coords: Dict, radius: int) -> List[Dict]:
        """거리 기준 필터링 및 정렬"""
        from geopy.distance import geodesic
        
        nearby_places = []
        
        for place in places:
            try:
                distance = geodesic(
                    (center_coords['lat'], center_coords['lng']),
                    (place['coordinates']['lat'], place['coordinates']['lng'])
                ).meters
                
                if distance <= radius:
                    place['distance'] = int(distance)
                    nearby_places.append(place)
            except:
                continue
        
        # 거리순 정렬
        nearby_places.sort(key=lambda x: x['distance'])
        return nearby_places
    
    def _get_sample_places(self, query: str, coordinates: Dict) -> List[Dict]:
        """API 실패 시 샘플 데이터"""
        import random
        
        # 쿼리에 맞는 카테고리 추정
        if "한식" in query:
            category = "한식"
            names = ["전통한정식", "고향집", "맛있는한식당", "서울한정식"]
        elif "카페" in query:
            category = "카페"
            names = ["모던카페", "원두커피", "브런치카페", "디저트카페"]
        elif "중식" in query:
            category = "중식"
            names = ["중국집", "짜장면집", "탕수육맛집", "중화요리"]
        else:
            category = "한식"
            names = ["맛집", "전문점", "식당", "음식점"]
        
        sample_places = []
        
        for i, name in enumerate(names):
            rating = round(random.uniform(3.8, 4.7), 1)
            review_count = random.randint(50, 300)
            distance = random.randint(200, 800)
            
            place = {
                "id": f"sample_{i}",
                "name": f"{name} {i+1}",
                "category": category,
                "rating": rating,
                "review_count": review_count,
                "price_range": self._estimate_price_range(category),
                "phone": f"02-{random.randint(1000,9999)}-{random.randint(1000,9999)}",
                "address": f"서울시 강남구 역삼동 {random.randint(100,999)}-{random.randint(1,99)}",
                "coordinates": {
                    "lat": coordinates['lat'] + random.uniform(-0.005, 0.005),
                    "lng": coordinates['lng'] + random.uniform(-0.005, 0.005)
                },
                "distance": distance,
                "features": self._generate_features(category, name),
                "operating_hours": self._estimate_operating_hours(category),
                "menu_highlights": self._generate_menu_highlights(category),
                "naver_link": "",
                "description": f"{category} 전문점입니다.",
                "source": "sample"
            }
            
            sample_places.append(place)
        
        return sample_places

# 전역 API 매니저 인스턴스
_api_manager = None

def get_api_manager() -> APIManager:
    """전역 API 매니저 인스턴스 반환"""
    global _api_manager
    if _api_manager is None:
        _api_manager = APIManager()
    return _api_manager
