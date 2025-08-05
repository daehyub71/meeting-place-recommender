# app/services/recommendation_engine.py

"""
장소 추천 엔진
- 중간점 주변 장소 검색 및 추천
- 다중 조건 필터링
- 추천 점수 계산 알고리즘
- 상위 N개 장소 추천
"""

import re
import asyncio
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from app.services.api_manager import APIManager
from app.services.kakao_api_service import search_places_sync, kakao_api
from app.models.session import MeetingConditions
from app.models.place import Place, PlaceRecommendation
from app.utils.logger import setup_logger
from app.utils.cache_manager import CacheManager

logger = setup_logger()

class FoodCategory(Enum):
    """음식 카테고리"""
    KOREAN = "한식"
    CHINESE = "중식"
    JAPANESE = "일식"
    WESTERN = "양식"
    CAFE = "카페"
    BAR = "술집"
    FAST_FOOD = "패스트푸드"
    BUFFET = "뷔페"
    BBQ = "고기집"
    SEAFOOD = "해산물"

class MeetingTime(Enum):
    """모임 시간대"""
    BREAKFAST = "아침"
    LUNCH = "점심"
    AFTERNOON = "오후"
    DINNER = "저녁"
    LATE_NIGHT = "늦은시간"

@dataclass
class SearchCriteria:
    """검색 조건"""
    center_point: Dict[str, float]
    radius: int
    budget_min: int
    budget_max: int
    food_categories: List[str]
    meeting_time: str
    party_size: int
    special_requirements: List[str]

class RecommendationEngine:
    """장소 추천 엔진"""
    
    def __init__(self):
        self.api_manager = APIManager()
        self.cache = CacheManager()
        
        # 추천 가중치 설정
        self.weights = {
            'distance': 0.4,      # 거리 점수
            'rating': 0.3,        # 리뷰 점수  
            'price': 0.2,         # 가격 적합성
            'convenience': 0.1    # 편의성 점수
        }
        
        # 카테고리별 검색 키워드 매핑
        self.category_keywords = {
            "한식": ["한식", "한정식", "김치찌개", "불고기", "갈비", "삼겹sal"],
            "중식": ["중식", "중국집", "짜장면", "짬뽕", "탕수육", "마라탕"],
            "일식": ["일식", "초밥", "라멘", "우동", "돈까스", "회"],
            "양식": ["양식", "스테이크", "파스타", "피자", "햄버거"],
            "카페": ["카페", "커피", "디저트", "베이커리", "브런치"],
            "술집": ["술집", "호프", "맥주", "소주", "치킨", "안주"],
            "고기집": ["고기집", "삼겹살", "갈비", "소고기", "돼지고기", "BBQ"],
            "해산물": ["해산물", "횟집", "조개구이", "대게", "랍스터"]
        }
    
    async def recommend_places(
        self, 
        center_point: Dict[str, float],
        conditions: MeetingConditions,
        max_results: int = 5
    ) -> List[PlaceRecommendation]:
        """
        장소 추천 메인 함수
        
        Args:
            center_point: 중간점 좌표
            conditions: 모임 조건
            max_results: 최대 추천 개수
            
        Returns:
            추천 장소 리스트
        """
        logger.info(f"장소 추천 시작: 중심점({center_point['lat']:.4f}, {center_point['lng']:.4f})")
        
        # 검색 조건 생성
        search_criteria = self._create_search_criteria(center_point, conditions)
        
        # 장소 검색
        places = await self._search_places_by_criteria(search_criteria)
        logger.info(f"검색된 장소 수: {len(places)}")
        
        if not places:
            logger.warning("검색된 장소가 없습니다")
            return []
        
        # 장소 필터링
        filtered_places = self._filter_places(places, search_criteria)
        logger.info(f"필터링 후 장소 수: {len(filtered_places)}")
        
        # 추천 점수 계산
        scored_places = await self._calculate_recommendation_scores(
            filtered_places, search_criteria
        )
        
        # 상위 결과 선택
        top_places = sorted(scored_places, key=lambda x: x.recommendation_score, reverse=True)
        recommendations = top_places[:max_results]
        
        logger.info(f"최종 추천 장소 수: {len(recommendations)}")
        return recommendations
    
    def _create_search_criteria(
        self, 
        center_point: Dict[str, float], 
        conditions: MeetingConditions
    ) -> SearchCriteria:
        """검색 조건 객체 생성"""
        return SearchCriteria(
            center_point=center_point,
            radius=1000,  # 기본 1km
            budget_min=conditions.budget_min,
            budget_max=conditions.budget_max,
            food_categories=conditions.food_categories,
            meeting_time=conditions.meeting_time,
            party_size=getattr(conditions, 'party_size', 4),
            special_requirements=conditions.special_requirements
        )
    
    async def _search_places_by_criteria(self, criteria: SearchCriteria) -> List[Place]:
        """검색 조건에 따른 장소 검색"""
        all_places = []
        
        # 카테고리별 검색
        for category in criteria.food_categories:
            if category in self.category_keywords:
                for keyword in self.category_keywords[category]:
                    try:
                        places = await self._search_places_by_keyword(
                            keyword, criteria.center_point, criteria.radius
                        )
                        all_places.extend(places)
                        
                        # API 호출 제한 고려한 딜레이
                        await asyncio.sleep(0.1)
                        
                    except Exception as e:
                        logger.error(f"키워드 '{keyword}' 검색 실패: {e}")
                        continue
        
        # 중복 제거
        unique_places = self._remove_duplicate_places(all_places)
        return unique_places
    
    async def _search_places_by_keyword(
        self, 
        keyword: str, 
        center_point: Dict[str, float], 
        radius: int
    ) -> List[Place]:
        """키워드로 장소 검색"""
        try:
            api_results = await self.api_manager.search_places(keyword, center_point, radius)
            places = []
            
            for result in api_results:
                # 좌표 정보가 없는 경우 지오코딩 수행
                coordinates = result.get('coordinates')
                if not coordinates and result.get('address'):
                    geo_result = await self.api_manager.geocoding(result['address'])
                    if geo_result:
                        coordinates = {
                            'lat': geo_result['latitude'],
                            'lng': geo_result['longitude']
                        }
                
                if coordinates:
                    place = Place(
                        name=result['name'],
                        category=result.get('category', ''),
                        address=result.get('address', ''),
                        coordinates=coordinates,
                        phone=result.get('phone', ''),
                        rating=result.get('rating', 0.0),
                        review_count=result.get('review_count', 0),
                        price_range=self._extract_price_range(result),
                        description=result.get('description', ''),
                        link=result.get('link', ''),
                        features=self._extract_features(result)
                    )
                    places.append(place)
            
            return places
            
        except Exception as e:
            logger.error(f"장소 검색 실패 - 키워드: {keyword}, 오류: {e}")
            return []
    
    def _remove_duplicate_places(self, places: List[Place]) -> List[Place]:
        """중복 장소 제거"""
        seen_places = {}
        unique_places = []
        
        for place in places:
            # 이름과 주소로 중복 판별
            key = f"{place.name}_{place.address}"
            
            if key not in seen_places:
                seen_places[key] = place
                unique_places.append(place)
            else:
                # 기존 장소 정보가 더 상세하면 교체
                existing = seen_places[key]
                if (place.rating > existing.rating 
                    or place.review_count > existing.review_count):
                    seen_places[key] = place
                    # 기존 장소를 새 장소로 교체
                    for i, p in enumerate(unique_places):
                        if p.name == existing.name and p.address == existing.address:
                            unique_places[i] = place
                            break
        
        return unique_places
    
    def _filter_places(self, places: List[Place], criteria: SearchCriteria) -> List[Place]:
        """조건에 따른 장소 필터링"""
        filtered = []
        
        for place in places:
            # 거리 필터링
            if not self._is_within_radius(place, criteria.center_point, criteria.radius):
                continue
            
            # 예산 필터링
            if not self._matches_budget(place, criteria.budget_min, criteria.budget_max):
                continue
            
            # 특별 요구사항 필터링
            if not self._meets_special_requirements(place, criteria.special_requirements):
                continue
            
            # 모임 시간대 적합성 확인
            if not self._suitable_for_meeting_time(place, criteria.meeting_time):
                continue
            
            filtered.append(place)
        
        return filtered
    
    def _is_within_radius(
        self, 
        place: Place, 
        center: Dict[str, float], 
        radius: int
    ) -> bool:
        """반경 내 위치 확인"""
        from geopy.distance import geodesic
        
        place_coords = (place.coordinates['lat'], place.coordinates['lng'])
        center_coords = (center['lat'], center['lng'])
        
        distance = geodesic(place_coords, center_coords).meters
        return distance <= radius
    
    def _matches_budget(self, place: Place, budget_min: int, budget_max: int) -> bool:
        """예산 범위 확인"""
        if not place.price_range:
            return True  # 가격 정보가 없으면 통과
        
        # 가격 범위 파싱
        price_info = self._parse_price_range(place.price_range)
        if not price_info:
            return True
        
        place_min, place_max = price_info
        
        # 겹치는 구간이 있는지 확인
        return not (place_max < budget_min or place_min > budget_max)
    
    def _meets_special_requirements(
        self, 
        place: Place, 
        requirements: List[str]
    ) -> bool:
        """특별 요구사항 확인"""
        if not requirements:
            return True
        
        place_features = place.features + [place.description.lower()]
        place_text = ' '.join(place_features).lower()
        
        requirement_keywords = {
            '단체석': ['단체', '룸', '방', '예약'],
            '주차가능': ['주차', '주차장', '파킹'],
            '예약가능': ['예약', '예약가능', '콜'],
            '24시간': ['24시간', '24H', '심야'],
            '배달가능': ['배달', '딜리버리', '포장']
        }
        
        for requirement in requirements:
            if requirement in requirement_keywords:
                keywords = requirement_keywords[requirement]
                if not any(keyword in place_text for keyword in keywords):
                    return False
        
        return True
    
    def _suitable_for_meeting_time(self, place: Place, meeting_time: str) -> bool:
        """모임 시간대 적합성 확인"""
        time_category_mapping = {
            '아침': ['카페', '브런치', '베이커리'],
            '점심': ['한식', '중식', '일식', '양식', '카페'],
            '오후': ['카페', '디저트', '브런치'],
            '저녁': ['한식', '중식', '일식', '양식', '고기집', '해산물'],
            '늦은시간': ['술집', '호프', '치킨', '카페']
        }
        
        if meeting_time in time_category_mapping:
            suitable_categories = time_category_mapping[meeting_time]
            place_category = place.category.lower()
            
            return any(cat.lower() in place_category for cat in suitable_categories)
        
        return True
    
    async def _calculate_recommendation_scores(
        self, 
        places: List[Place], 
        criteria: SearchCriteria
    ) -> List[PlaceRecommendation]:
        """추천 점수 계산"""
        recommendations = []
        
        for place in places:
            # 각 점수 계산
            distance_score = self._calculate_distance_score(place, criteria.center_point)
            rating_score = self._calculate_rating_score(place)
            price_score = self._calculate_price_score(place, criteria.budget_min, criteria.budget_max)
            convenience_score = self._calculate_convenience_score(place, criteria.special_requirements)
            
            # 가중 평균 점수
            total_score = (
                distance_score * self.weights['distance'] +
                rating_score * self.weights['rating'] +
                price_score * self.weights['price'] +
                convenience_score * self.weights['convenience']
            )
            
            # 추천 이유 생성
            reasons = self._generate_recommendation_reasons(
                place, distance_score, rating_score, price_score, convenience_score
            )
            
            recommendation = PlaceRecommendation(
                place=place,
                recommendation_score=total_score,
                distance_score=distance_score,
                rating_score=rating_score,
                price_score=price_score,
                convenience_score=convenience_score,
                reasons=reasons
            )
            
            recommendations.append(recommendation)
        
        return recommendations
    
    def _calculate_distance_score(
        self, 
        place: Place, 
        center_point: Dict[str, float]
    ) -> float:
        """거리 점수 계산 (가까울수록 높은 점수)"""
        from geopy.distance import geodesic
        
        place_coords = (place.coordinates['lat'], place.coordinates['lng'])
        center_coords = (center_point['lat'], center_point['lng'])
        
        distance_m = geodesic(place_coords, center_coords).meters
        
        # 0~1 점수 (500m 이내는 1점, 2km 이상은 0점)
        if distance_m <= 500:
            return 1.0
        elif distance_m >= 2000:
            return 0.0
        else:
            return 1.0 - (distance_m - 500) / 1500
    
    def _calculate_rating_score(self, place: Place) -> float:
        """평점 점수 계산"""
        if place.rating <= 0:
            return 0.5  # 평점 정보가 없으면 중간 점수
        
        # 5점 만점을 1점 만점으로 변환
        base_score = place.rating / 5.0
        
        # 리뷰 수가 많을수록 신뢰도 높음
        review_bonus = min(place.review_count / 100, 0.2)  # 최대 0.2 보너스
        
        return min(base_score + review_bonus, 1.0)
    
    def _calculate_price_score(
        self, 
        place: Place, 
        budget_min: int, 
        budget_max: int
    ) -> float:
        """가격 적합도 점수 계산"""
        if not place.price_range:
            return 0.7  # 가격 정보가 없으면 평균 점수
        
        price_info = self._parse_price_range(place.price_range)
        if not price_info:
            return 0.7
        
        place_min, place_max = price_info
        place_avg = (place_min + place_max) / 2
        budget_avg = (budget_min + budget_max) / 2
        
        # 예산 중심값과의 차이에 따른 점수
        price_diff = abs(place_avg - budget_avg)
        max_acceptable_diff = budget_max - budget_min
        
        if price_diff <= max_acceptable_diff * 0.3:
            return 1.0
        elif price_diff >= max_acceptable_diff:
            return 0.0
        else:
            return 1.0 - (price_diff / max_acceptable_diff)
    
    def _calculate_convenience_score(
        self, 
        place: Place, 
        requirements: List[str]
    ) -> float:
        """편의성 점수 계산"""
        if not requirements:
            return 0.8  # 특별 요구사항이 없으면 기본 점수
        
        met_requirements = 0
        total_requirements = len(requirements)
        
        place_text = (place.description + ' ' + ' '.join(place.features)).lower()
        
        requirement_keywords = {
            '단체석': ['단체', '룸', '방'],
            '주차가능': ['주차', '주차장'],
            '예약가능': ['예약', '콜'],
            '24시간': ['24시간', '24H'],
            '배달가능': ['배달', '포장']
        }
        
        for requirement in requirements:
            if requirement in requirement_keywords:
                keywords = requirement_keywords[requirement]
                if any(keyword in place_text for keyword in keywords):
                    met_requirements += 1
        
        return met_requirements / total_requirements if total_requirements > 0 else 0.8
    
    def _generate_recommendation_reasons(
        self, 
        place: Place,
        distance_score: float,
        rating_score: float, 
        price_score: float,
        convenience_score: float
    ) -> List[str]:
        """추천 이유 생성"""
        reasons = []
        
        if distance_score >= 0.8:
            reasons.append("중간 지점에서 매우 가까움")
        elif distance_score >= 0.6:
            reasons.append("중간 지점에서 적당한 거리")
        
        if rating_score >= 0.8:
            if place.review_count >= 50:
                reasons.append(f"높은 평점 ({place.rating:.1f}점, 리뷰 {place.review_count}개)")
            else:
                reasons.append(f"높은 평점 ({place.rating:.1f}점)")
        
        if price_score >= 0.8:
            reasons.append("예산에 적합한 가격대")
        
        if convenience_score >= 0.8:
            reasons.append("편의시설이 잘 갖춰져 있음")
        
        if not reasons:
            reasons.append("무난한 선택지")
        
        return reasons
    
    # 유틸리티 메서드들
    
    def _extract_price_range(self, result: Dict) -> Optional[str]:
        """API 결과에서 가격 정보 추출"""
        description = result.get('description', '')
        
        # 가격 패턴 매칭
        price_patterns = [
            r'(\d{1,2}[,.]?\d{0,3})원',
            r'(\d{1,2}[,.]?\d{0,3})천원',
            r'(\d{1,2}[,.]?\d{0,3})만원'
        ]
        
        for pattern in price_patterns:
            match = re.search(pattern, description)
            if match:
                return match.group(0)
        
        return None
    
    def _parse_price_range(self, price_str: str) -> Optional[Tuple[int, int]]:
        """가격 문자열 파싱"""
        try:
            # "15,000원~25,000원" 형태
            if '~' in price_str or '-' in price_str:
                parts = re.split(r'[~-]', price_str)
                if len(parts) == 2:
                    min_price = self._parse_single_price(parts[0])
                    max_price = self._parse_single_price(parts[1])
                    if min_price and max_price:
                        return min_price, max_price
            
            # 단일 가격
            single_price = self._parse_single_price(price_str)
            if single_price:
                # 단일 가격의 경우 ±20% 범위로 설정
                margin = single_price * 0.2
                return int(single_price - margin), int(single_price + margin)
            
        except Exception as e:
            logger.debug(f"가격 파싱 실패: {price_str}, {e}")
        
        return None
    
    def _parse_single_price(self, price_str: str) -> Optional[int]:
        """단일 가격 파싱"""
        price_str = price_str.strip()
        
        # 숫자 추출
        numbers = re.findall(r'\d+', price_str.replace(',', ''))
        if not numbers:
            return None
        
        base_price = int(numbers[0])
        
        # 단위 확인
        if '만원' in price_str:
            return base_price * 10000
        elif '천원' in price_str:
            return base_price * 1000
        elif '원' in price_str:
            return base_price
        else:
            # 단위가 없으면 원으로 가정
            return base_price
    
    def _extract_features(self, result: Dict) -> List[str]:
        """장소 특징 추출"""
        features = []
        description = result.get('description', '').lower()
        
        feature_keywords = {
            '주차': ['주차', '주차장', '파킹'],
            '예약': ['예약', '콜', '전화'],
            '단체': ['단체', '룸', '방'],
            '배달': ['배달', '포장', '테이크아웃'],
            '24시간': ['24시간', '24H', '심야']
        }
        
        for feature, keywords in feature_keywords.items():
            if any(keyword in description for keyword in keywords):
                features.append(feature)
        
        return features


# 전역 추천 엔진 인스턴스
recommendation_engine = RecommendationEngine()
