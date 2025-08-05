"""
회식/모임 장소 추천기 - 실행 가능한 MVP 버전
Streamlit 기반 + 카카오맵 API 연동
"""

import streamlit as st
import streamlit.components.v1 as components
import json
import math
import random
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import pandas as pd

# 페이지 설정
st.set_page_config(
    page_title="모임 장소 추천기",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS 스타일링
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #FF6B6B 0%, #4ECDC4 100%);
        padding: 2rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
    }
    .participant-card {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #007bff;
        margin: 0.5rem 0;
    }
    .place-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        margin: 1rem 0;
        border-left: 5px solid #28a745;
    }
    .center-point {
        background: #fff3cd;
        padding: 1rem;
        border-radius: 8px;
        border: 1px solid #ffeaa7;
        margin: 1rem 0;
    }
    .stButton > button {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        border: none;
        color: white;
        border-radius: 25px;
        padding: 0.5rem 2rem;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

class SessionManager:
    """세션 관리 클래스"""
    
    @staticmethod
    def init_session():
        """세션 초기화"""
        if 'participants' not in st.session_state:
            st.session_state.participants = []
        if 'meeting_conditions' not in st.session_state:
            st.session_state.meeting_conditions = {}
        if 'center_point' not in st.session_state:
            st.session_state.center_point = None
        if 'recommendations' not in st.session_state:
            st.session_state.recommendations = []

class GeoCalculator:
    """지리 계산 클래스"""
    
    @staticmethod
    def calculate_center(participants: List[Dict]) -> Dict:
        """참석자들의 중간점 계산"""
        if not participants:
            return None
            
        lats = [p['coordinates']['lat'] for p in participants]
        lngs = [p['coordinates']['lng'] for p in participants]
        
        center_lat = sum(lats) / len(lats)
        center_lng = sum(lngs) / len(lngs)
        
        return {
            'lat': center_lat,
            'lng': center_lng,
            'address': f"중간지점 (위도: {center_lat:.4f}, 경도: {center_lng:.4f})"
        }
    
    @staticmethod
    def calculate_distance(point1: Dict, point2: Dict) -> float:
        """두 점 사이의 거리 계산 (km)"""
        lat1, lng1 = point1['lat'], point1['lng']
        lat2, lng2 = point2['lat'], point2['lng']
        
        # Haversine 공식
        R = 6371  # 지구 반지름 (km)
        dLat = math.radians(lat2 - lat1)
        dLng = math.radians(lng2 - lng1)
        
        a = (math.sin(dLat/2) * math.sin(dLat/2) +
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
             math.sin(dLng/2) * math.sin(dLng/2))
        
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        distance = R * c
        
        return round(distance, 2)

class PlaceRecommender:
    """장소 추천 클래스"""
    
    @staticmethod
    def get_mock_places(center_point: Dict, conditions: Dict) -> List[Dict]:
        """Mock 장소 데이터 생성"""
        base_places = [
            {
                "name": "맛있는 한식당",
                "category": "한식",
                "rating": 4.5,
                "review_count": 156,
                "price_range": "25,000~35,000원",
                "phone": "02-1234-5678",
                "features": ["단체석 가능", "주차 가능", "예약 필수"],
                "distance_offset": {"lat": 0.002, "lng": 0.001}
            },
            {
                "name": "이탈리안 파스타하우스",
                "category": "양식",
                "rating": 4.3,
                "review_count": 89,
                "price_range": "20,000~30,000원",
                "phone": "02-2345-6789",
                "features": ["분위기 좋음", "데이트 코스", "와인 전문"],
                "distance_offset": {"lat": -0.001, "lng": 0.002}
            },
            {
                "name": "사케동 일식당",
                "category": "일식",
                "rating": 4.7,
                "review_count": 203,
                "price_range": "30,000~45,000원",
                "phone": "02-3456-7890",
                "features": ["신선한 회", "사케 종류 다양", "조용한 분위기"],
                "distance_offset": {"lat": 0.001, "lng": -0.002}
            },
            {
                "name": "중화요리 전문점",
                "category": "중식",
                "rating": 4.2,
                "review_count": 134,
                "price_range": "18,000~28,000원",
                "phone": "02-4567-8901",
                "features": ["대형 원탁", "단체 할인", "빠른 서비스"],
                "distance_offset": {"lat": -0.002, "lng": -0.001}
            },
            {
                "name": "분위기 좋은 카페",
                "category": "카페",
                "rating": 4.4,
                "review_count": 67,
                "price_range": "8,000~15,000원",
                "phone": "02-5678-9012",
                "features": ["넓은 공간", "회의실 별도", "디저트 맛집"],
                "distance_offset": {"lat": 0.003, "lng": 0.001}
            }
        ]
        
        # 조건에 맞는 장소 필터링
        filtered_places = []
        budget_min = conditions.get('budget_min', 0)
        budget_max = conditions.get('budget_max', 100000)
        food_categories = conditions.get('food_categories', [])
        
        for place in base_places:
            # 카테고리 필터링
            if food_categories and place['category'] not in food_categories:
                continue
                
            # 좌표 계산
            place_lat = center_point['lat'] + place['distance_offset']['lat']
            place_lng = center_point['lng'] + place['distance_offset']['lng']
            
            place_coords = {'lat': place_lat, 'lng': place_lng}
            distance = GeoCalculator.calculate_distance(center_point, place_coords)
            
            # 추천 점수 계산
            score = PlaceRecommender._calculate_score(place, distance)
            
            filtered_places.append({
                **place,
                'coordinates': place_coords,
                'distance_from_center': distance,
                'recommendation_score': score,
                'address': f"서울시 강남구 {place['name']} 인근"
            })
        
        # 점수순으로 정렬
        filtered_places.sort(key=lambda x: x['recommendation_score'], reverse=True)
        return filtered_places[:5]
    
    @staticmethod
    def _calculate_score(place: Dict, distance: float) -> float:
        """추천 점수 계산"""
        # 거리 점수 (가까울수록 높은 점수)
        distance_score = max(0, 10 - distance * 2)
        
        # 평점 점수
        rating_score = place['rating'] * 2
        
        # 리뷰 수 점수 (정규화)
        review_score = min(10, place['review_count'] / 20)
        
        # 종합 점수 (가중평균)
        total_score = (distance_score * 0.4 + rating_score * 0.4 + review_score * 0.2)
        return round(total_score, 1)

def render_kakao_map(participants: List[Dict], center_point: Dict = None, places: List[Dict] = None):
    """카카오맵 렌더링"""
    
    kakao_api_key = "bee1c4ce2fc41371e2af10c50fd5abb1"  # JavaScript API 키
    
    # 기본 중심점 (서울 시청)
    default_center = {"lat": 37.5665, "lng": 126.9780}
    map_center = center_point or default_center
    
    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>모임 장소 추천 지도</title>
        <style>
            #map {{ width: 100%; height: 500px; border-radius: 10px; }}
            .info-window {{ padding: 10px; min-width: 200px; }}
            .participant-marker {{ background: #007bff; color: white; }}
            .center-marker {{ background: #dc3545; color: white; }}
            .place-marker {{ background: #28a745; color: white; }}
        </style>
    </head>
    <body>
        <div id="map"></div>
        
        <script type="text/javascript" src="//dapi.kakao.com/v2/maps/sdk.js?appkey={kakao_api_key}"></script>
        <script>
            var mapContainer = document.getElementById('map');
            var mapOption = {{
                center: new kakao.maps.LatLng({map_center['lat']}, {map_center['lng']}),
                level: 5
            }};
            
            var map = new kakao.maps.Map(mapContainer, mapOption);
            
            // 참석자 마커들
            var participants = {json.dumps(participants)};
            participants.forEach(function(participant, index) {{
                var position = new kakao.maps.LatLng(participant.coordinates.lat, participant.coordinates.lng);
                
                // 커스텀 마커 생성
                var marker = new kakao.maps.Marker({{
                    position: position,
                    map: map
                }});
                
                // 정보창 내용
                var infoContent = '<div class="info-window">' +
                    '<h4>👤 ' + participant.name + '</h4>' +
                    '<p>📍 ' + participant.address + '</p>' +
                    '</div>';
                
                var infowindow = new kakao.maps.InfoWindow({{
                    content: infoContent
                }});
                
                // 마커 클릭 이벤트
                kakao.maps.event.addListener(marker, 'click', function() {{
                    infowindow.open(map, marker);
                }});
            }});
            
            // 중간점 마커
            if ({json.dumps(center_point)}) {{
                var centerPosition = new kakao.maps.LatLng({map_center['lat']}, {map_center['lng']});
                var centerMarker = new kakao.maps.Marker({{
                    position: centerPosition,
                    map: map
                }});
                
                var centerInfo = new kakao.maps.InfoWindow({{
                    content: '<div class="info-window"><h4>🎯 중간지점</h4><p>최적의 만남 장소</p></div>'
                }});
                
                kakao.maps.event.addListener(centerMarker, 'click', function() {{
                    centerInfo.open(map, centerMarker);
                }});
            }}
            
            // 추천 장소 마커들
            var places = {json.dumps(places or [])};
            places.forEach(function(place, index) {{
                var position = new kakao.maps.LatLng(place.coordinates.lat, place.coordinates.lng);
                
                var placeMarker = new kakao.maps.Marker({{
                    position: position,
                    map: map
                }});
                
                var placeInfo = new kakao.maps.InfoWindow({{
                    content: '<div class="info-window">' +
                        '<h4>🍽️ ' + place.name + '</h4>' +
                        '<p>⭐ ' + place.rating + ' (' + place.review_count + '리뷰)</p>' +
                        '<p>💰 ' + place.price_range + '</p>' +
                        '<p>📞 ' + place.phone + '</p>' +
                        '</div>'
                }});
                
                kakao.maps.event.addListener(placeMarker, 'click', function() {{
                    placeInfo.open(map, placeMarker);
                }});
            }});
            
            // 지도 범위 재설정
            if (participants.length > 0) {{
                var bounds = new kakao.maps.LatLngBounds();
                participants.forEach(function(participant) {{
                    bounds.extend(new kakao.maps.LatLng(participant.coordinates.lat, participant.coordinates.lng));
                }});
                
                if ({json.dumps(center_point)}) {{
                    bounds.extend(new kakao.maps.LatLng({map_center['lat']}, {map_center['lng']}));
                }}
                
                map.setBounds(bounds);
            }}
        </script>
    </body>
    </html>
    """
    
    components.html(html_code, height=520)

def main():
    """메인 애플리케이션"""
    
    # 세션 초기화
    SessionManager.init_session()
    
    # 헤더
    st.markdown("""
    <div class="main-header">
        <h1>🍽️ 모임 장소 추천기</h1>
        <p>참석자들의 위치를 기반으로 최적의 모임 장소를 찾아드립니다!</p>
    </div>
    """, unsafe_allow_html=True)
    
    # 사이드바 - 참석자 입력
    with st.sidebar:
        st.header("👥 참석자 정보")
        
        # 참석자 추가 폼
        with st.form("add_participant"):
            name = st.text_input("이름", placeholder="홍길동")
            address = st.text_input("출발지 주소", placeholder="서울시 강남구 역삼동")
            
            # 미리 정의된 위치 선택
            preset_locations = {
                "강남역": {"lat": 37.4979, "lng": 127.0276, "address": "서울특별시 강남구 역삼동"},
                "홍대입구": {"lat": 37.5558, "lng": 126.9226, "address": "서울특별시 마포구 서교동"},
                "건대입구": {"lat": 37.5401, "lng": 127.0695, "address": "서울특별시 광진구 화양동"},
                "잠실역": {"lat": 37.5133, "lng": 127.1000, "address": "서울특별시 송파구 잠실동"},
                "신촌역": {"lat": 37.5560, "lng": 126.9370, "address": "서울특별시 서대문구 창천동"},
                "이태원": {"lat": 37.5347, "lng": 126.9946, "address": "서울특별시 용산구 이태원동"}
            }
            
            preset_location = st.selectbox("또는 미리 설정된 위치 선택", 
                                         ["직접 입력"] + list(preset_locations.keys()))
            
            if st.form_submit_button("참석자 추가", use_container_width=True):
                if name:
                    if preset_location != "직접 입력":
                        coords = preset_locations[preset_location]
                        address = coords["address"]
                    else:
                        # 실제로는 지오코딩 API를 사용해야 하지만, 여기서는 임의 좌표 생성
                        coords = {
                            "lat": 37.5665 + random.uniform(-0.1, 0.1),
                            "lng": 126.9780 + random.uniform(-0.1, 0.1)
                        }
                    
                    participant = {
                        "name": name,
                        "address": address or f"{preset_location} 인근",
                        "coordinates": coords
                    }
                    
                    st.session_state.participants.append(participant)
                    st.success(f"{name} 참석자가 추가되었습니다!")
                    st.rerun()
        
        # 현재 참석자 목록
        if st.session_state.participants:
            st.subheader("현재 참석자")
            for i, participant in enumerate(st.session_state.participants):
                with st.container():
                    st.markdown(f"""
                    <div class="participant-card">
                        <strong>👤 {participant['name']}</strong><br>
                        📍 {participant['address']}<br>
                        <small>위도: {participant['coordinates']['lat']:.4f}, 경도: {participant['coordinates']['lng']:.4f}</small>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    if st.button(f"삭제", key=f"del_{i}", use_container_width=True):
                        st.session_state.participants.pop(i)
                        st.rerun()
        
        # 모임 조건 설정
        st.header("⚙️ 모임 조건")
        
        budget_min = st.slider("최소 예산 (원)", 5000, 50000, 15000, 5000)
        budget_max = st.slider("최대 예산 (원)", 10000, 100000, 35000, 5000)
        
        food_categories = st.multiselect(
            "선호 음식 카테고리",
            ["한식", "중식", "일식", "양식", "카페", "술집"],
            default=["한식", "양식"]
        )
        
        meeting_time = st.selectbox("모임 시간", ["점심", "저녁", "늦은시간"])
        
        st.session_state.meeting_conditions = {
            "budget_min": budget_min,
            "budget_max": budget_max,
            "food_categories": food_categories,
            "meeting_time": meeting_time
        }
    
    # 메인 컨텐츠
    if len(st.session_state.participants) >= 2:
        # 중간점 계산
        if st.button("🎯 최적 장소 찾기", type="primary", use_container_width=True):
            with st.spinner("최적의 모임 장소를 찾는 중..."):
                # 중간점 계산
                center_point = GeoCalculator.calculate_center(st.session_state.participants)
                st.session_state.center_point = center_point
                
                # 장소 추천
                recommendations = PlaceRecommender.get_mock_places(
                    center_point, st.session_state.meeting_conditions
                )
                st.session_state.recommendations = recommendations
            
            st.success("분석 완료! 아래 결과를 확인하세요.")
        
        # 결과 표시
        if st.session_state.center_point:
            # 중간점 정보
            center = st.session_state.center_point
            st.markdown(f"""
            <div class="center-point">
                <h3>🎯 계산된 중간지점</h3>
                <p><strong>위치:</strong> {center['address']}</p>
                <p><strong>좌표:</strong> {center['lat']:.4f}, {center['lng']:.4f}</p>
            </div>
            """, unsafe_allow_html=True)
            
            # 지도 표시
            st.subheader("🗺️ 위치 지도")
            render_kakao_map(
                st.session_state.participants, 
                st.session_state.center_point,
                st.session_state.recommendations
            )
            
            # 추천 장소들
            if st.session_state.recommendations:
                st.subheader("🍽️ 추천 장소")
                
                for i, place in enumerate(st.session_state.recommendations):
                    col1, col2 = st.columns([3, 1])
                    
                    with col1:
                        st.markdown(f"""
                        <div class="place-card">
                            <h4>{i+1}. {place['name']}</h4>
                            <p><strong>⭐ 평점:</strong> {place['rating']}/5.0 ({place['review_count']}개 리뷰)</p>
                            <p><strong>🍽️ 카테고리:</strong> {place['category']}</p>
                            <p><strong>💰 가격대:</strong> {place['price_range']}</p>
                            <p><strong>📍 중간점으로부터:</strong> {place['distance_from_center']}km</p>
                            <p><strong>🏆 추천점수:</strong> {place['recommendation_score']}/10.0</p>
                            <p><strong>✨ 특징:</strong> {', '.join(place['features'])}</p>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    with col2:
                        st.markdown(f"**📞 전화예약**")
                        st.code(place['phone'])
                        
                        if st.button(f"위치 보기", key=f"show_{i}"):
                            st.info(f"📍 {place['address']}")
                
                # 참석자별 이동 정보
                st.subheader("🚶 참석자별 이동 정보")
                
                for participant in st.session_state.participants:
                    distance = GeoCalculator.calculate_distance(
                        participant['coordinates'], 
                        st.session_state.center_point
                    )
                    
                    # 예상 이동시간 (대중교통 기준 평균 20km/h)
                    travel_time = round(distance * 3, 0)  # 분 단위
                    
                    st.info(f"👤 **{participant['name']}**: {distance}km, 예상 이동시간 {travel_time}분")
        
        else:
            # 지도만 표시 (참석자 위치)
            st.subheader("🗺️ 참석자 위치")
            render_kakao_map(st.session_state.participants)
    
    else:
        # 시작 안내
        st.info("""
        ### 👋 시작하기
        
        1. 왼쪽 사이드바에서 **참석자 정보**를 입력하세요
        2. 최소 **2명 이상**의 참석자가 필요합니다
        3. **모임 조건**을 설정하세요
        4. **"최적 장소 찾기"** 버튼을 클릭하세요
        
        ### 📋 기능
        - 🎯 참석자 위치 기반 중간점 계산
        - 🗺️ 카카오맵 시각화
        - 🍽️ 맞춤형 장소 추천
        - 📞 바로 전화 연결
        """)
        
        # 샘플 데이터 로드 버튼
        if st.button("📝 샘플 데이터로 테스트하기", type="secondary"):
            sample_participants = [
                {
                    "name": "김철수",
                    "address": "서울특별시 강남구 역삼동",
                    "coordinates": {"lat": 37.4979, "lng": 127.0276}
                },
                {
                    "name": "이영희",
                    "address": "서울특별시 마포구 서교동",
                    "coordinates": {"lat": 37.5558, "lng": 126.9226}
                },
                {
                    "name": "박민수",
                    "address": "서울특별시 송파구 잠실동",
                    "coordinates": {"lat": 37.5133, "lng": 127.1000}
                }
            ]
            
            st.session_state.participants = sample_participants
            st.success("샘플 데이터가 로드되었습니다! '최적 장소 찾기'를 클릭하세요.")
            st.rerun()

if __name__ == "__main__":
    main()
