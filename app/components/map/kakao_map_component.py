"""
카카오맵 컴포넌트 - 중간지점 계산 및 맛집 추천
"""

import streamlit as st
import os
import json
import asyncio
from typing import List, Dict, Optional, Tuple
import streamlit.components.v1 as components
from geopy.distance import geodesic
import numpy as np

# 서비스 임포트
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.append(str(project_root))

try:
    from app.services.kakao_api_service import kakao_api, search_places_sync, geocoding_sync, reverse_geocoding_sync
except ImportError as e:
    st.warning(f"카카오 API 서비스 임포트 실패: {e}")
    # 기본값 설정
    kakao_api = None
    search_places_sync = lambda *args, **kwargs: []
    geocoding_sync = lambda *args, **kwargs: None
    reverse_geocoding_sync = lambda *args, **kwargs: None

class KakaoMapComponent:
    """카카오맵 지도 컴포넌트"""
    
    def __init__(self):
        self.kakao_app_key = os.getenv('KAKAO_APP_KEY', 'bee1c4ce2fc41371e2af10c50fd5abb1')
        self.default_center = {"lat": 37.5665, "lng": 126.9780}  # 서울시청
        
    def calculate_center_point(self, participants: List[Dict]) -> Dict:
        """참석자들의 중간지점 계산"""
        if not participants:
            return self.default_center
            
        # 기하학적 중심점 계산
        lats = [p['coordinates']['lat'] for p in participants]
        lngs = [p['coordinates']['lng'] for p in participants]
        
        center_lat = sum(lats) / len(lats)
        center_lng = sum(lngs) / len(lngs)
        
        # 각 참석자별 이동거리 계산
        center_point = {"lat": center_lat, "lng": center_lng}
        distances = []
        
        for participant in participants:
            distance = geodesic(
                (participant['coordinates']['lat'], participant['coordinates']['lng']),
                (center_lat, center_lng)
            ).kilometers
            distances.append({
                'name': participant['name'],
                'distance_km': round(distance, 2),
                'travel_time_min': round(distance * 2.5, 0)  # 대략 24km/h 평균 속도
            })
        
        return {
            'center': center_point,
            'distances': distances,
            'max_distance': max([d['distance_km'] for d in distances]),
            'avg_distance': round(sum([d['distance_km'] for d in distances]) / len(distances), 2)
        }
    
    def search_restaurants_near_center(self, center_point: Dict, query: str = "맛집", radius: int = 1000) -> List[Dict]:
        """중간지점 주변 맛집 검색"""
        try:
            # 카카오 API로 맛집 검색
            places = search_places_sync(
                query=query,
                lat=center_point['lat'],
                lng=center_point['lng']
            )
            
            # 중간지점에서의 거리 계산 및 정렬
            enhanced_places = []
            for place in places[:10]:  # 상위 10개만
                distance = geodesic(
                    (center_point['lat'], center_point['lng']),
                    (place['latitude'], place['longitude'])
                ).meters
                
                if distance <= radius:  # 반경 내 장소만
                    place['distance_from_center'] = round(distance, 0)
                    place['walk_time_min'] = round(distance / 80, 0)  # 도보 4.8km/h
                    enhanced_places.append(place)
            
            # 거리순 정렬
            enhanced_places.sort(key=lambda x: x['distance_from_center'])
            return enhanced_places[:6]  # 상위 6개 반환
            
        except Exception as e:
            st.error(f"맛집 검색 중 오류: {e}")
            return []
    
    def generate_map_html(self, participants: List[Dict], center_result: Dict, restaurants: List[Dict]) -> str:
        """카카오맵 HTML 생성"""
        
        # 참석자 마커 데이터 준비
        participant_markers = []
        for i, participant in enumerate(participants):
            participant_markers.append({
                'lat': participant['coordinates']['lat'],
                'lng': participant['coordinates']['lng'],
                'name': participant['name'],
                'address': participant.get('address', ''),
                'marker_id': f'participant_{i}',
                'color': '#4285F4'  # 파란색
            })
        
        # 중간지점 마커
        center_marker = {
            'lat': center_result['center']['lat'],
            'lng': center_result['center']['lng'],
            'name': '중간지점',
            'address': '모든 참석자의 중간지점',
            'marker_id': 'center',
            'color': '#FF6B6B'  # 빨간색
        }
        
        # 맛집 마커 데이터 준비
        restaurant_markers = []
        for i, restaurant in enumerate(restaurants):
            restaurant_markers.append({
                'lat': restaurant['latitude'],
                'lng': restaurant['longitude'],
                'name': restaurant['name'],
                'category': restaurant.get('category', ''),
                'address': restaurant.get('road_address', restaurant.get('address', '')),
                'phone': restaurant.get('phone', ''),
                'distance': restaurant.get('distance_from_center', 0),
                'walk_time': restaurant.get('walk_time_min', 0),
                'marker_id': f'restaurant_{i}',
                'color': '#34A853',  # 초록색
                'number': i + 1
            })
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>모임 장소 추천 지도</title>
            <script type="text/javascript" src="//dapi.kakao.com/v2/maps/sdk.js?appkey={self.kakao_app_key}&libraries=services"></script>
            <style>
                #map {{ width: 100%; height: 600px; border-radius: 10px; }}
                .custom-overlay {{
                    position: relative;
                    bottom: 85px;
                    border-radius: 6px;
                    border: 1px solid #ccc;
                    border-bottom: 2px solid #ddd;
                    float: left;
                }}
                .custom-overlay:nth-of-type(n) {{ border: 0; box-shadow: 0px 1px 2px #888; }}
                .custom-overlay a {{
                    display: block;
                    text-decoration: none;
                    color: #000;
                    text-align: center;
                    border-radius: 6px;
                    font-size: 14px;
                    font-weight: bold;
                    overflow: hidden;
                    background: #d95050;
                    background: #d95050 url(https://t1.daumcdn.net/localimg/localimages/07/mapapidoc/arrow_white.png) no-repeat right 14px center;
                }}
                .custom-overlay .title {{
                    display: block;
                    text-align: center;
                    background: #fff;
                    margin-right: 35px;
                    padding: 10px 15px;
                    font-size: 14px;
                    font-weight: bold;
                }}
                .custom-overlay:after {{
                    content: '';
                    position: absolute;
                    margin-left: -12px;
                    left: 50%;
                    bottom: -12px;
                    width: 22px;
                    height: 12px;
                    background: url('https://t1.daumcdn.net/localimg/localimages/07/mapapidoc/vertex_white.png')
                }}
                .restaurant-marker {{
                    width: 36px;
                    height: 36px;
                    background: #FF6B6B;
                    border: 3px solid white;
                    border-radius: 50%;
                    color: white;
                    font-weight: bold;
                    font-size: 14px;
                    text-align: center;
                    line-height: 30px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.3);
                    cursor: pointer;
                }}
                .participant-marker {{
                    width: 32px;
                    height: 32px;
                    background: #4285F4;
                    border: 3px solid white;
                    border-radius: 50%;
                    color: white;
                    font-weight: bold;
                    font-size: 12px;
                    text-align: center;
                    line-height: 26px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.3);
                }}
                .center-marker {{
                    width: 40px;
                    height: 40px;
                    background: #FF6B6B;
                    border: 4px solid white;
                    border-radius: 50%;
                    color: white;
                    font-weight: bold;
                    font-size: 16px;
                    text-align: center;
                    line-height: 32px;
                    box-shadow: 0 3px 6px rgba(0,0,0,0.4);
                }}
                .info-window {{
                    padding: 10px;
                    min-width: 200px;
                }}
                .info-title {{
                    font-weight: bold;
                    font-size: 16px;
                    margin-bottom: 5px;
                    color: #333;
                }}
                .info-content {{
                    font-size: 13px;
                    color: #666;
                    line-height: 1.4;
                }}
                .restaurant-info {{
                    border-top: 1px solid #eee;
                    padding-top: 8px;
                    margin-top: 8px;
                }}
            </style>
        </head>
        <body>
            <div id="map"></div>
            
            <script>
                // 카카오맵 초기화
                var mapContainer = document.getElementById('map');
                var mapOption = {{
                    center: new kakao.maps.LatLng({center_result['center']['lat']}, {center_result['center']['lng']}),
                    level: 5
                }};
                
                var map = new kakao.maps.Map(mapContainer, mapOption);
                
                // 인포윈도우 생성
                var infowindow = new kakao.maps.InfoWindow({{zIndex:1}});
                
                // 참석자 마커들
                var participantMarkers = {json.dumps(participant_markers)};
                participantMarkers.forEach(function(markerData, index) {{
                    var markerPosition = new kakao.maps.LatLng(markerData.lat, markerData.lng);
                    
                    // 커스텀 마커 생성
                    var customOverlay = new kakao.maps.CustomOverlay({{
                        position: markerPosition,
                        content: '<div class="participant-marker">' + (index + 1) + '</div>',
                        yAnchor: 1
                    }});
                    
                    customOverlay.setMap(map);
                    
                    // 클릭 이벤트
                    kakao.maps.event.addListener(customOverlay, 'click', function() {{
                        var content = '<div class="info-window">' +
                                     '<div class="info-title">👤 ' + markerData.name + '</div>' +
                                     '<div class="info-content">' + markerData.address + '</div>' +
                                     '</div>';
                        infowindow.setContent(content);
                        infowindow.setPosition(markerPosition);
                        infowindow.open(map);
                    }});
                }});
                
                // 중간지점 마커
                var centerPosition = new kakao.maps.LatLng({center_result['center']['lat']}, {center_result['center']['lng']});
                var centerOverlay = new kakao.maps.CustomOverlay({{
                    position: centerPosition,
                    content: '<div class="center-marker">🎯</div>',
                    yAnchor: 1
                }});
                centerOverlay.setMap(map);
                
                // 중간지점 클릭 이벤트
                kakao.maps.event.addListener(centerOverlay, 'click', function() {{
                    var content = '<div class="info-window">' +
                                 '<div class="info-title">🎯 중간지점</div>' +
                                 '<div class="info-content">' +
                                 '평균 거리: {center_result["avg_distance"]}km<br>' +
                                 '최대 거리: {center_result["max_distance"]}km' +
                                 '</div></div>';
                    infowindow.setContent(content);
                    infowindow.setPosition(centerPosition);
                    infowindow.open(map);
                }});
                
                // 맛집 마커들
                var restaurantMarkers = {json.dumps(restaurant_markers)};
                restaurantMarkers.forEach(function(restaurant) {{
                    var markerPosition = new kakao.maps.LatLng(restaurant.lat, restaurant.lng);
                    
                    var customOverlay = new kakao.maps.CustomOverlay({{
                        position: markerPosition,
                        content: '<div class="restaurant-marker">' + restaurant.number + '</div>',
                        yAnchor: 1
                    }});
                    
                    customOverlay.setMap(map);
                    
                    // 맛집 마커 클릭 이벤트
                    kakao.maps.event.addListener(customOverlay, 'click', function() {{
                        var content = '<div class="info-window">' +
                                     '<div class="info-title">🍽️ ' + restaurant.name + '</div>' +
                                     '<div class="info-content">' +
                                     restaurant.category + '<br>' +
                                     restaurant.address + '<br>' +
                                     (restaurant.phone ? '📞 ' + restaurant.phone + '<br>' : '') +
                                     '</div>' +
                                     '<div class="restaurant-info">' +
                                     '🚶 도보 ' + restaurant.walk_time + '분 (' + Math.round(restaurant.distance) + 'm)' +
                                     '</div>' +
                                     '</div>';
                        infowindow.setContent(content);
                        infowindow.setPosition(markerPosition);
                        infowindow.open(map);
                    }});
                }});
                
                // 지도 범위 조정 (모든 마커가 보이도록)
                var bounds = new kakao.maps.LatLngBounds();
                
                // 참석자 마커들을 bounds에 추가
                participantMarkers.forEach(function(marker) {{
                    bounds.extend(new kakao.maps.LatLng(marker.lat, marker.lng));
                }});
                
                // 맛집 마커들을 bounds에 추가
                restaurantMarkers.forEach(function(marker) {{
                    bounds.extend(new kakao.maps.LatLng(marker.lat, marker.lng));
                }});
                
                // 중간지점도 추가
                bounds.extend(centerPosition);
                
                // 지도 범위 설정
                map.setBounds(bounds);
                
                // 줌 레벨 조정 (너무 확대되지 않도록)
                setTimeout(function() {{
                    var currentLevel = map.getLevel();
                    if (currentLevel < 3) {{
                        map.setLevel(3);
                    }}
                }}, 100);
                
            </script>
        </body>
        </html>
        """
        
        return html_content
    
    def render_map_with_recommendations(self, participants: List[Dict], search_query: str = "맛집"):
        """지도와 추천 결과를 함께 렌더링"""
        
        if not participants:
            st.warning("⚠️ 참석자 정보가 없습니다. 먼저 참석자를 등록해주세요.")
            return
        
        # 1. 중간지점 계산
        with st.spinner("🎯 중간지점을 계산하고 있습니다..."):
            center_result = self.calculate_center_point(participants)
        
        # 2. 맛집 검색
        with st.spinner("🍽️ 주변 맛집을 검색하고 있습니다..."):
            restaurants = self.search_restaurants_near_center(
                center_result['center'], 
                query=search_query
            )
        
        # 3. 결과 표시
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown("### 🗺️ 추천 지도")
            
            if restaurants:
                # 지도 HTML 생성 및 표시
                map_html = self.generate_map_html(participants, center_result, restaurants)
                components.html(map_html, height=650)
            else:
                st.error("🔍 주변에서 맛집을 찾을 수 없습니다.")
        
        with col2:
            # 중간지점 정보
            st.markdown("### 🎯 중간지점 정보")
            st.info(f"""
            **평균 거리**: {center_result['avg_distance']}km  
            **최대 거리**: {center_result['max_distance']}km  
            **참석자 수**: {len(participants)}명
            """)
            
            # 참석자별 이동거리
            with st.expander("👥 참석자별 이동거리"):
                for distance_info in center_result['distances']:
                    st.write(f"**{distance_info['name']}**: {distance_info['distance_km']}km ({distance_info['travel_time_min']:.0f}분)")
            
            # 추천 맛집 리스트
            if restaurants:
                st.markdown("### 🍽️ 추천 맛집")
                
                for i, restaurant in enumerate(restaurants):
                    with st.expander(f"{i+1}. {restaurant['name']}", expanded=(i == 0)):
                        st.write(f"**카테고리**: {restaurant.get('category', 'N/A')}")
                        st.write(f"**주소**: {restaurant.get('road_address', restaurant.get('address', 'N/A'))}")
                        if restaurant.get('phone'):
                            st.write(f"**전화**: {restaurant['phone']}")
                        st.write(f"**거리**: {restaurant.get('distance_from_center', 0):.0f}m")
                        st.write(f"**도보시간**: {restaurant.get('walk_time_min', 0):.0f}분")
                        
                        # 전화걸기 버튼
                        if restaurant.get('phone'):
                            st.markdown(f"[📞 전화걸기](tel:{restaurant['phone']})")
            else:
                st.warning("🔍 검색된 맛집이 없습니다.")
    
    def render_location_selector(self, participant_name: str = "사용자") -> Optional[Dict]:
        """위치 선택 인터페이스 (간단한 주소 입력)"""
        
        st.markdown(f"### 📍 {participant_name}님의 위치 선택")
        
        # 주소 입력
        address_input = st.text_input(
            "출발지 주소를 입력하세요",
            placeholder="예: 서울시 강남구 역삼동, 부산시 해운대구 등",
            help="정확한 주소를 입력하면 더 정확한 추천을 받을 수 있습니다."
        )
        
        if address_input and st.button("🔍 주소 검색"):
            with st.spinner("주소를 검색하고 있습니다..."):
                result = geocoding_sync(address_input)
                
                if result:
                    st.success(f"✅ 주소 검색 완료: {result['address']}")
                    
                    # 결과를 세션에 저장
                    location_data = {
                        'address': result['address'],
                        'coordinates': {
                            'lat': result['latitude'],
                            'lng': result['longitude']
                        }
                    }
                    
                    # 지도로 위치 확인
                    st.markdown("#### 📍 선택된 위치")
                    simple_map_html = f"""
                    <div id="simple-map" style="width:100%;height:300px;border-radius:8px;"></div>
                    <script type="text/javascript" src="//dapi.kakao.com/v2/maps/sdk.js?appkey={self.kakao_app_key}"></script>
                    <script>
                        var container = document.getElementById('simple-map');
                        var options = {{
                            center: new kakao.maps.LatLng({result['latitude']}, {result['longitude']}),
                            level: 3
                        }};
                        var map = new kakao.maps.Map(container, options);
                        
                        var markerPosition = new kakao.maps.LatLng({result['latitude']}, {result['longitude']});
                        var marker = new kakao.maps.Marker({{
                            position: markerPosition
                        }});
                        marker.setMap(map);
                    </script>
                    """
                    components.html(simple_map_html, height=320)
                    
                    return location_data
                else:
                    st.error("❌ 주소를 찾을 수 없습니다. 다른 주소로 다시 시도해주세요.")
        
        return None

# 컴포넌트 인스턴스 생성
kakao_map_component = KakaoMapComponent()
