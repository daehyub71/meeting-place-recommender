"""
장소 추천 카드 컴포넌트
- 장소 정보 카드 렌더링
- 추천 점수 계산 및 표시
- 액션 버튼 (전화, 지도, 예약 등)
- 상세 정보 토글
"""

import streamlit as st
from typing import Dict, List, Optional, Tuple, Any
import math
from datetime import datetime
import json


class PlaceRecommendationEngine:
    """장소 추천 엔진"""
    
    @staticmethod
    def calculate_recommendation_score(
        place: Dict, 
        center_point: Dict, 
        travel_times: Dict,
        user_preferences: Dict = None
    ) -> Dict[str, float]:
        """추천 점수 계산"""
        
        # 기본 가중치
        weights = {
            'distance': 0.4,      # 거리 점수 40%
            'rating': 0.3,        # 평점 점수 30%
            'price': 0.2,         # 가격 점수 20%
            'convenience': 0.1    # 편의성 점수 10%
        }
        
        # 사용자 선호도가 있으면 가중치 조정
        if user_preferences:
            weights.update(user_preferences.get('weights', {}))
        
        # 각 점수 계산
        scores = {}
        
        # 거리 점수 (가까울수록 높은 점수)
        distance = place.get('distance', 1000)
        scores['distance'] = max(0, 1 - distance / 2000)  # 2km 기준
        
        # 평점 점수
        rating = place.get('rating', 0)
        review_count = place.get('review_count', 0)
        
        # 평점과 리뷰 수를 모두 고려
        rating_score = rating / 5.0 if rating > 0 else 0
        review_score = min(1.0, review_count / 100)  # 100개 리뷰 기준
        scores['rating'] = rating_score * 0.7 + review_score * 0.3
        
        # 가격 점수 (적정 가격대 점수)
        price_range = place.get('price_range', '')
        scores['price'] = PlaceRecommendationEngine._calculate_price_score(
            price_range, user_preferences
        )
        
        # 편의성 점수 (특별 기능들)
        features = place.get('features', [])
        scores['convenience'] = len(features) / 10.0  # 10개 기능 기준
        
        # 이동 시간 페널티
        if travel_times:
            max_travel_time = max([t.get('time_minutes', 0) for t in travel_times.values()])
            time_penalty = max(0.5, 1 - max_travel_time / 60)  # 60분 기준, 최소 0.5
        else:
            time_penalty = 1.0
        
        # 총 점수 계산
        total_score = sum(scores[key] * weights[key] for key in scores.keys())
        total_score *= time_penalty
        
        # 점수 정보 반환
        return {
            'total': min(1.0, total_score),
            'breakdown': scores,
            'weights': weights,
            'penalty': time_penalty
        }
    
    @staticmethod
    def _calculate_price_score(price_range: str, user_preferences: Dict = None) -> float:
        """가격 점수 계산"""
        if not price_range:
            return 0.5  # 중간 점수
        
        try:
            # 가격 범위에서 최소값 추출 (예: "20,000~30,000원" -> 20000)
            price_str = price_range.split('~')[0].replace(',', '').replace('원', '')
            min_price = int(price_str)
            
            # 사용자 예산과 비교
            if user_preferences and 'budget_range' in user_preferences:
                budget_min, budget_max = user_preferences['budget_range']
                
                if budget_min <= min_price <= budget_max:
                    return 1.0  # 예산 범위 내
                elif min_price < budget_min:
                    return 0.8  # 예산보다 저렴
                else:
                    # 예산 초과 시 거리에 따라 점수 차감
                    over_ratio = min_price / budget_max
                    return max(0.2, 1.0 - (over_ratio - 1.0))
            else:
                # 기본 적정 가격대 (2-5만원) 기준
                if 20000 <= min_price <= 50000:
                    return 1.0
                elif min_price < 20000:
                    return 0.8
                else:
                    return max(0.3, 1.0 - (min_price - 50000) / 50000)
        
        except (ValueError, IndexError):
            return 0.5  # 파싱 실패 시 중간 점수


def render_place_card(
    place: Dict, 
    index: int,
    travel_times: Dict = None,
    center_point: Dict = None,
    show_actions: bool = True,
    user_preferences: Dict = None,
    key_prefix: str = "place"
) -> None:
    """장소 추천 카드 렌더링"""
    
    # 추천 점수 계산
    if center_point and travel_times:
        score_info = PlaceRecommendationEngine.calculate_recommendation_score(
            place, center_point, travel_times, user_preferences
        )
        score = score_info['total']
        score_breakdown = score_info['breakdown']
    else:
        score = 0.5
        score_breakdown = {}
    
    # 카드 컨테이너
    with st.container():
        # 카드 스타일
        st.markdown(f"""
        <div style="
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            padding: 20px;
            margin: 15px 0;
            background: white;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            {f'border-color: #4CAF50; box-shadow: 0 4px 8px rgba(76,175,80,0.3);' if score > 0.8 else ''}
        ">
        """, unsafe_allow_html=True)
        
        # 카드 헤더
        col_header1, col_header2, col_header3 = st.columns([3, 1, 1])
        
        with col_header1:
            # 장소명과 카테고리
            st.markdown(f"### {index}. {place['name']}")
            
            # 카테고리와 기본 정보
            category_badge = f"<span style='background: #e3f2fd; color: #1976d2; padding: 4px 8px; border-radius: 12px; font-size: 12px;'>{place.get('category', 'N/A')}</span>"
            rating_stars = "⭐" * int(place.get('rating', 0))
            st.markdown(f"{category_badge} {rating_stars} {place.get('rating', 0)} ({place.get('review_count', 0)}개 리뷰)", unsafe_allow_html=True)
        
        with col_header2:
            # 추천 점수
            score_color = "#4CAF50" if score > 0.7 else "#FFC107" if score > 0.4 else "#F44336"
            st.markdown(f"""
            <div style="text-align: center;">
                <div style="font-size: 24px; font-weight: bold; color: {score_color};">
                    {score*100:.0f}점
                </div>
                <div style="font-size: 12px; color: #666;">추천 점수</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col_header3:
            # 거리 정보
            distance = place.get('distance', 0)
            distance_text = f"{distance}m" if distance < 1000 else f"{distance/1000:.1f}km"
            st.markdown(f"""
            <div style="text-align: center;">
                <div style="font-size: 20px; font-weight: bold; color: #666;">
                    📍 {distance_text}
                </div>
                <div style="font-size: 12px; color: #666;">중심점까지</div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("</div>", unsafe_allow_html=True)
        
        # 카드 본문
        render_place_details(place, travel_times, score_breakdown)
        
        # 액션 버튼들
        if show_actions:
            render_place_actions(place, index, key_prefix)
        
        # 상세 정보 토글
        detail_key = f"{key_prefix}_detail_{index}"
        if st.button(f"📋 상세 정보 {'닫기' if st.session_state.get(detail_key, False) else '보기'}", key=f"{key_prefix}_toggle_{index}"):
            st.session_state[detail_key] = not st.session_state.get(detail_key, False)
        
        if st.session_state.get(detail_key, False):
            render_place_detailed_info(place, score_breakdown, travel_times, index, key_prefix)
        
        st.markdown("---")


def render_place_details(place: Dict, travel_times: Dict = None, score_breakdown: Dict = None) -> None:
    """장소 기본 상세 정보"""
    
    col_info1, col_info2, col_info3 = st.columns(3)
    
    with col_info1:
        st.markdown("**📍 기본 정보**")
        st.write(f"**주소**: {place.get('address', 'N/A')}")
        st.write(f"**전화**: {place.get('phone', 'N/A')}")
        st.write(f"**영업시간**: {place.get('operating_hours', 'N/A')}")
        st.write(f"**가격대**: {place.get('price_range', 'N/A')}")
    
    with col_info2:
        st.markdown("**🍽 메뉴 & 특징**")
        
        # 대표 메뉴
        menu_highlights = place.get('menu_highlights', [])
        if menu_highlights:
            menu_text = ", ".join(menu_highlights[:3])  # 최대 3개만
            st.write(f"**대표 메뉴**: {menu_text}")
        
        # 편의시설
        features = place.get('features', [])
        if features:
            features_html = "".join([
                f'<span style="background: #e8f5e8; color: #2e7d32; padding: 2px 8px; border-radius: 12px; margin: 2px; font-size: 12px;">{feature}</span>'
                for feature in features[:5]  # 최대 5개만
            ])
            st.markdown(f"**편의시설**: {features_html}", unsafe_allow_html=True)
    
    with col_info3:
        st.markdown("**🚇 이동 정보**")
        
        if travel_times:
            # 각 참석자별 이동 시간 표시
            for name, travel_info in list(travel_times.items())[:4]:  # 최대 4명만
                additional_time = place.get('distance', 0) / 1000 * 3  # 1km당 3분 추가
                total_time = travel_info.get('time_minutes', 0) + additional_time
                st.write(f"• {name}: {total_time:.0f}분")
            
            # 평균 이동 시간
            avg_time = sum([info.get('time_minutes', 0) for info in travel_times.values()]) / len(travel_times)
            avg_total_time = avg_time + (place.get('distance', 0) / 1000 * 3)
            st.write(f"**평균**: {avg_total_time:.0f}분")
        else:
            st.info("이동 시간 정보 없음")


def render_place_actions(place: Dict, index: int, key_prefix: str = "place") -> None:
    """장소 액션 버튼들"""
    
    col_action1, col_action2, col_action3, col_action4 = st.columns(4)
    
    with col_action1:
        # 전화 버튼
        phone = place.get('phone', '')
        if phone:
            if st.button("📞 전화", key=f"{key_prefix}_call_{index}", use_container_width=True):
                st.success(f"📞 {phone}")
                st.info("모바일에서는 자동으로 전화앱이 열립니다.")
        else:
            st.button("📞 전화", disabled=True, key=f"{key_prefix}_call_disabled_{index}", use_container_width=True)
    
    with col_action2:
        # 지도 보기 버튼
        place_name = place.get('name', '')
        if place_name:
            naver_map_url = f"https://map.naver.com/v5/search/{place_name}"
            st.markdown(f"""
            <a href="{naver_map_url}" target="_blank">
                <button style="background: #03C75A; color: white; border: none; padding: 8px 16px; border-radius: 4px; cursor: pointer; width: 100%;">
                    🗺 네이버지도
                </button>
            </a>
            """, unsafe_allow_html=True)
    
    with col_action3:
        # 길찾기 버튼
        if st.button("🚗 길찾기", key=f"{key_prefix}_directions_{index}", use_container_width=True):
            coordinates = place.get('coordinates', {})
            if coordinates:
                directions_url = f"https://map.naver.com/v5/directions"
                st.markdown(f"""
                <script>
                window.open('{directions_url}', '_blank');
                </script>
                """, unsafe_allow_html=True)
                st.success("길찾기 페이지가 열립니다.")
            else:
                st.error("위치 정보가 없습니다.")
    
    with col_action4:
        # 즐겨찾기/공유 버튼
        if st.button("⭐ 즐겨찾기", key=f"{key_prefix}_favorite_{index}", use_container_width=True):
            # 즐겨찾기 기능 (세션에 저장)
            if 'favorite_places' not in st.session_state:
                st.session_state.favorite_places = []
            
            if place not in st.session_state.favorite_places:
                st.session_state.favorite_places.append(place)
                st.success("⭐ 즐겨찾기에 추가되었습니다!")
            else:
                st.info("이미 즐겨찾기에 있습니다.")


def render_place_detailed_info(
    place: Dict, 
    score_breakdown: Dict, 
    travel_times: Dict, 
    index: int, 
    key_prefix: str
) -> None:
    """장소 상세 정보 표시"""
    
    with st.expander(f"📋 {place['name']} 상세 정보", expanded=True):
        
        # 탭으로 정보 분리
        tab1, tab2, tab3, tab4 = st.tabs(["📊 점수 분석", "💡 추천 이유", "🗺 위치 정보", "📱 추가 액션"])
        
        with tab1:
            render_score_analysis(place, score_breakdown)
        
        with tab2:
            render_recommendation_reasons(place, score_breakdown)
        
        with tab3:
            render_location_details(place)
        
        with tab4:
            render_additional_actions(place, index, key_prefix)


def render_score_analysis(place: Dict, score_breakdown: Dict) -> None:
    """점수 분석 표시"""
    
    st.markdown("**📊 점수 구성 요소**")
    
    if score_breakdown:
        col_score1, col_score2 = st.columns(2)
        
        with col_score1:
            # 점수 막대 그래프
            for category, score in score_breakdown.items():
                category_names = {
                    'distance': '거리 점수',
                    'rating': '평점 점수',
                    'price': '가격 점수',
                    'convenience': '편의 점수'
                }
                
                category_name = category_names.get(category, category)
                st.write(f"**{category_name}**: {score*100:.0f}점")
                st.progress(score)
        
        with col_score2:
            # 점수 설명
            st.markdown("**점수 기준**")
            st.write("• **거리**: 중심점으로부터의 거리")
            st.write("• **평점**: 리뷰 점수 + 리뷰 수")
            st.write("• **가격**: 예산 대비 적정성")
            st.write("• **편의**: 부대시설 및 서비스")
    else:
        st.info("점수 분석 정보가 없습니다.")


def render_recommendation_reasons(place: Dict, score_breakdown: Dict) -> None:
    """추천 이유 표시"""
    
    st.markdown("**💡 이 장소를 추천하는 이유**")
    
    reasons = []
    
    # 평점 기반 추천 이유
    rating = place.get('rating', 0)
    if rating >= 4.5:
        reasons.append(f"⭐ 높은 평점 ({rating}/5.0)")
    elif rating >= 4.0:
        reasons.append(f"⭐ 좋은 평점 ({rating}/5.0)")
    
    # 거리 기반 추천 이유
    distance = place.get('distance', 1000)
    if distance <= 300:
        reasons.append("📍 중심점에서 매우 가까움 (300m 이내)")
    elif distance <= 500:
        reasons.append("📍 중심점에서 가까움 (500m 이내)")
    
    # 편의시설 기반 추천 이유
    features = place.get('features', [])
    important_features = ['단체석', '예약가능', '주차장', 'Wi-Fi']
    matching_features = [f for f in features if f in important_features]
    
    if matching_features:
        reasons.append(f"🏢 {', '.join(matching_features)} 보유")
    
    # 리뷰 수 기반
    review_count = place.get('review_count', 0)
    if review_count >= 200:
        reasons.append(f"📝 풍부한 리뷰 ({review_count}개)")
    elif review_count >= 100:
        reasons.append(f"📝 충분한 리뷰 ({review_count}개)")
    
    # 추천 이유 표시
    if reasons:
        for reason in reasons:
            st.write(f"• {reason}")
    else:
        st.write("• 기본 조건을 만족하는 장소입니다")
    
    # 주의사항
    warnings = []
    
    if distance > 1000:
        warnings.append("⚠️ 중심점에서 다소 멀 수 있습니다")
    
    if rating < 4.0:
        warnings.append("⚠️ 평점이 다소 낮을 수 있습니다")
    
    if review_count < 50:
        warnings.append("⚠️ 리뷰가 적어 신뢰도가 낮을 수 있습니다")
    
    if warnings:
        st.markdown("**⚠️ 참고사항**")
        for warning in warnings:
            st.write(f"• {warning}")


def render_location_details(place: Dict) -> None:
    """위치 상세 정보"""
    
    col_loc1, col_loc2 = st.columns(2)
    
    with col_loc1:
        st.markdown("**📍 주소 정보**")
        st.write(f"**전체 주소**: {place.get('address', 'N/A')}")
        
        coordinates = place.get('coordinates', {})
        if coordinates:
            st.write(f"**위도**: {coordinates.get('lat', 0):.6f}")
            st.write(f"**경도**: {coordinates.get('lng', 0):.6f}")
    
    with col_loc2:
        st.markdown("**🚇 교통 접근성**")
        
        # 근처 지하철역 정보 (모의 데이터)
        nearby_stations = [
            "강남역 (2호선) - 250m",
            "역삼역 (2호선) - 400m"
        ]
        
        for station in nearby_stations:
            st.write(f"• {station}")
        
        # 버스 정보
        st.write("• 다수 버스 노선 이용 가능")


def render_additional_actions(place: Dict, index: int, key_prefix: str) -> None:
    """추가 액션들"""
    
    col_add1, col_add2 = st.columns(2)
    
    with col_add1:
        st.markdown("**📱 추가 기능**")
        
        # 공유하기
        if st.button("📤 이 장소 공유", key=f"{key_prefix}_share_{index}"):
            share_text = f"""
🏆 추천 장소: {place['name']}
⭐ 평점: {place.get('rating', 0)}/5.0
📍 주소: {place.get('address', 'N/A')}
📞 전화: {place.get('phone', 'N/A')}
💰 가격: {place.get('price_range', 'N/A')}
"""
            st.text_area("공유할 내용", share_text, height=150)
        
        # 비교하기
        if st.button("⚖️ 다른 장소와 비교", key=f"{key_prefix}_compare_{index}"):
            st.session_state[f'compare_mode_{index}'] = True
            st.info("비교 모드가 활성화되었습니다.")
    
    with col_add2:
        st.markdown("**📝 개인 메모**")
        
        # 개인 메모 기능
        memo_key = f"memo_{place.get('name', '')}"
        current_memo = st.session_state.get(memo_key, "")
        
        new_memo = st.text_area(
            "메모 작성",
            value=current_memo,
            height=100,
            key=f"{key_prefix}_memo_{index}",
            placeholder="이 장소에 대한 개인적인 메모를 작성하세요..."
        )
        
        if st.button("💾 메모 저장", key=f"{key_prefix}_save_memo_{index}"):
            st.session_state[memo_key] = new_memo
            st.success("메모가 저장되었습니다!")


def render_place_summary(places: List[Dict], title: str = "추천 장소 요약") -> None:
    """장소 요약 정보 표시"""
    
    if not places:
        st.info("추천된 장소가 없습니다.")
        return
    
    st.markdown(f"### {title}")
    
    # 요약 통계
    col_sum1, col_sum2, col_sum3, col_sum4 = st.columns(4)
    
    with col_sum1:
        st.metric("추천 장소 수", len(places))
    
    with col_sum2:
        avg_rating = sum([p.get('rating', 0) for p in places]) / len(places)
        st.metric("평균 평점", f"⭐ {avg_rating:.1f}")
    
    with col_sum3:
        avg_distance = sum([p.get('distance', 0) for p in places]) / len(places)
        distance_text = f"{avg_distance:.0f}m" if avg_distance < 1000 else f"{avg_distance/1000:.1f}km"
        st.metric("평균 거리", distance_text)
    
    with col_sum4:
        categories = list(set([p.get('category', 'N/A') for p in places]))
        st.metric("카테고리 수", len(categories))
    
    # 카테고리별 분포
    st.markdown("**🍽 카테고리 분포**")
    category_counts = {}
    for place in places:
        category = place.get('category', 'N/A')
        category_counts[category] = category_counts.get(category, 0) + 1
    
    for category, count in category_counts.items():
        percentage = count / len(places) * 100
        st.write(f"• {category}: {count}개 ({percentage:.0f}%)")


# 유틸리티 함수들
def calculate_recommendation_score(place: Dict, center_point: Dict, travel_times: Dict, preferences: Dict = None) -> float:
    """추천 점수 계산 (외부 접근용)"""
    score_info = PlaceRecommendationEngine.calculate_recommendation_score(
        place, center_point, travel_times, preferences
    )
    return score_info['total']


def format_price_range(price_range: str) -> str:
    """가격 범위 포맷팅"""
    if not price_range:
        return "가격 정보 없음"
    
    # 숫자에 천 단위 구분자 추가
    try:
        parts = price_range.split('~')
        formatted_parts = []
        
        for part in parts:
            # 숫자만 추출
            numbers = ''.join(filter(str.isdigit, part))
            if numbers:
                formatted_number = f"{int(numbers):,}"
                formatted_parts.append(formatted_number + "원")
        
        return "~".join(formatted_parts)
    
    except (ValueError, IndexError):
        return price_range


def get_category_icon(category: str) -> str:
    """카테고리별 아이콘 반환"""
    icons = {
        '한식': '🍚',
        '중식': '🥢',
        '일식': '🍣',
        '양식': '🍝',
        '카페': '☕',
        '술집': '🍺',
        '치킨': '🍗',
        '피자': '🍕',
        '분식': '🍜'
    }
    return icons.get(category, '🍽')


def sort_places_by_score(places: List[Dict], center_point: Dict, travel_times: Dict) -> List[Dict]:
    """점수순으로 장소 정렬"""
    
    def get_score(place):
        return calculate_recommendation_score(place, center_point, travel_times)
    
    return sorted(places, key=get_score, reverse=True)


def filter_places_by_criteria(places: List[Dict], criteria: Dict) -> List[Dict]:
    """조건에 따른 장소 필터링"""
    
    filtered = places.copy()
    
    # 평점 필터링
    min_rating = criteria.get('min_rating', 0)
    if min_rating > 0:
        filtered = [p for p in filtered if p.get('rating', 0) >= min_rating]
    
    # 거리 필터링
    max_distance = criteria.get('max_distance', float('inf'))
    if max_distance < float('inf'):
        filtered = [p for p in filtered if p.get('distance', 0) <= max_distance]
    
    # 카테고리 필터링
    categories = criteria.get('categories', [])
    if categories:
        filtered = [p for p in filtered if p.get('category') in categories]
    
    # 특징 필터링
    required_features = criteria.get('required_features', [])
    if required_features:
        filtered = [
            p for p in filtered 
            if all(feature in p.get('features', []) for feature in required_features)
        ]
    
    return filtered
