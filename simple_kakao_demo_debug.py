"""
카카오맵 데모 - 지도 로딩 문제 해결 버전
"""

import streamlit as st
import os
import json
import streamlit.components.v1 as components
from geopy.distance import geodesic
import requests
import time

def get_kakao_api_key():
    """카카오 API 키 가져오기"""
    return os.getenv('KAKAO_APP_KEY', 'bee1c4ce2fc41371e2af10c50fd5abb1')

def get_kakao_rest_api_key():
    """카카오 REST API 키 가져오기"""
    # 여러 방법으로 환경변수 읽기 시도
    import os
    from pathlib import Path
    
    # 1. 직접 os.getenv
    rest_key = os.getenv('KAKAO_REST_API_KEY', '')
    
    # 2. .env 파일에서 직접 읽기
    if not rest_key or rest_key == 'your_kakao_rest_api_key_here':
        try:
            env_file_path = Path(__file__).parent / '.env'
            if env_file_path.exists():
                with open(env_file_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    for line in lines:
                        if 'KAKAO_REST_API_KEY=' in line and not line.strip().startswith('#'):
                            rest_key = line.split('=', 1)[1].strip()
                            break
        except Exception as e:
            st.sidebar.warning(f"환경변수 읽기 오류: {e}")
    
    return rest_key

def geocoding_simple(address: str):
    """간단한 지오코딩 함수"""
    rest_api_key = get_kakao_rest_api_key()
    
    if not rest_api_key or rest_api_key == 'your_kakao_rest_api_key_here':
        # Mock 데이터 반환
        mock_locations = {
            "강남": {"latitude": 37.4979, "longitude": 127.0276, "address": "서울특별시 강남구 역삼동"},
            "홍대": {"latitude": 37.5558, "longitude": 126.9226, "address": "서울특별시 마포구 서교동"},
            "건대": {"latitude": 37.5401, "longitude": 127.0695, "address": "서울특별시 광진구 화양동"},
            "신촌": {"latitude": 37.5556, "longitude": 126.9368, "address": "서울특별시 서대문구 신촌동"},
            "잠실": {"latitude": 37.5133, "longitude": 127.1006, "address": "서울특별시 송파구 잠실동"},
            "서울": {"latitude": 37.5665, "longitude": 126.9780, "address": "서울특별시 중구"},
            "부산": {"latitude": 35.1796, "longitude": 129.0756, "address": "부산광역시 중구"},
            "대구": {"latitude": 35.8714, "longitude": 128.6014, "address": "대구광역시 중구"},
            "인천": {"latitude": 37.4563, "longitude": 126.7052, "address": "인천광역시 중구"}
        }
        
        for keyword, location in mock_locations.items():
            if keyword in address:
                return location
        
        return {"latitude": 37.5665, "longitude": 126.9780, "address": "서울특별시 중구"}
    
    try:
        # 실제 카카오 API 호출
        url = "https://dapi.kakao.com/v2/local/search/address.json"
        headers = {"Authorization": f"KakaoAK {rest_api_key}"}
        params = {"query": address}
        
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            data = response.json()
            if data.get("documents"):
                doc = data["documents"][0]
                if doc.get("road_address"):
                    return {
                        "latitude": float(doc["road_address"]["y"]),
                        "longitude": float(doc["road_address"]["x"]),
                        "address": doc["road_address"]["address_name"]
                    }
                else:
                    return {
                        "latitude": float(doc["address"]["y"]),
                        "longitude": float(doc["address"]["x"]),
                        "address": doc["address"]["address_name"]
                    }
        
        # API 실패 시 Mock 데이터
        return {"latitude": 37.5665, "longitude": 126.9780, "address": address}
        
    except Exception as e:
        st.warning(f"지오코딩 API 오류: {e}")
        return {"latitude": 37.5665, "longitude": 126.9780, "address": address}

def search_places_simple(query: str, lat: float, lng: float):
    """간단한 장소 검색"""
    # Mock 맛집 데이터
    mock_places = [
        {
            "name": f"맛있는 {query} 1번점",
            "category": "음식점 > 한식",
            "address": "서울특별시 강남구 역삼동 123-45",
            "road_address": "서울특별시 강남구 테헤란로 123",
            "phone": "02-1234-5678",
            "latitude": lat + 0.001,
            "longitude": lng + 0.001,
            "rating": 4.5,
            "review_count": 156
        },
        {
            "name": f"유명한 {query} 2번점",
            "category": "음식점 > 일식",
            "address": "서울특별시 강남구 논현동 234-56",
            "road_address": "서울특별시 강남구 강남대로 234",
            "phone": "02-2345-6789",
            "latitude": lat - 0.001,
            "longitude": lng + 0.002,
            "rating": 4.3,
            "review_count": 89
        },
        {
            "name": f"인기 {query} 3번점",
            "category": "음식점 > 중식",
            "address": "서울특별시 강남구 삼성동 345-67",
            "road_address": "서울특별시 강남구 봉은사로 345",
            "phone": "02-3456-7890",
            "latitude": lat + 0.002,
            "longitude": lng - 0.001,
            "rating": 4.1,
            "review_count": 203
        },
        {
            "name": f"전통 {query} 4번점",
            "category": "음식점 > 양식",
            "address": "서울특별시 강남구 청담동 456-78",
            "road_address": "서울특별시 강남구 청담로 456",
            "phone": "02-4567-8901",
            "latitude": lat - 0.002,
            "longitude": lng - 0.002,
            "rating": 4.7,
            "review_count": 324
        },
        {
            "name": f"신선한 {query} 5번점",
            "category": "음식점 > 해산물",
            "address": "서울특별시 강남구 대치동 567-89",
            "road_address": "서울특별시 강남구 선릉로 567",
            "phone": "02-5678-9012",
            "latitude": lat + 0.0015,
            "longitude": lng + 0.0015,
            "rating": 4.2,
            "review_count": 97
        }
    ]
    
    # 거리 계산 및 정렬
    for place in mock_places:
        distance = geodesic((lat, lng), (place['latitude'], place['longitude'])).meters
        place['distance_from_center'] = round(distance, 0)
        place['walk_time_min'] = round(distance / 80, 0)
    
    mock_places.sort(key=lambda x: x['distance_from_center'])
    return mock_places

def calculate_center_point(participants):
    """중간지점 계산"""
    if not participants:
        return {"lat": 37.5665, "lng": 126.9780}
    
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
            'travel_time_min': round(distance * 2.5, 0)
        })
    
    return {
        'center': center_point,
        'distances': distances,
        'max_distance': max([d['distance_km'] for d in distances]) if distances else 0,
        'avg_distance': round(sum([d['distance_km'] for d in distances]) / len(distances), 2) if distances else 0
    }

def generate_map_html(participants, center_result, restaurants):
    """카카오맵 HTML 생성 - 개선된 디버그 버전"""
    kakao_app_key = get_kakao_api_key()
    
    # 참석자 마커 데이터
    participant_markers = []
    for i, participant in enumerate(participants):
        participant_markers.append({
            'lat': participant['coordinates']['lat'],
            'lng': participant['coordinates']['lng'],
            'name': participant['name'],
            'address': participant.get('address', ''),
            'number': i + 1
        })
    
    # 맛집 마커 데이터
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
            'rating': restaurant.get('rating', 4.0),
            'review_count': restaurant.get('review_count', 0),
            'number': i + 1
        })
    
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>모임 장소 추천 지도</title>
        <script type="text/javascript" src="//dapi.kakao.com/v2/maps/sdk.js?appkey={kakao_app_key}&libraries=services"></script>
        <style>
            #map {{ 
                width: 100%; 
                height: 600px; 
                border-radius: 10px; 
                border: 2px solid #ddd;
                position: relative;
            }}
            
            #loading {{
                position: absolute;
                top: 50%;
                left: 50%;
                transform: translate(-50%, -50%);
                text-align: center;
                z-index: 1000;
                background: white;
                padding: 20px;
                border-radius: 10px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }}
            
            #debug-info {{
                position: absolute;
                top: 10px;
                left: 10px;
                background: rgba(0,0,0,0.8);
                color: white;
                padding: 10px;
                border-radius: 5px;
                font-size: 12px;
                z-index: 1000;
                max-width: 300px;
            }}
            
            .participant-marker {{
                width: 32px;
                height: 32px;
                background: #4285F4;
                border: 3px solid white;
                border-radius: 50%;
                color: white;
                font-weight: bold;
                font-size: 14px;
                text-align: center;
                line-height: 26px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.3);
                cursor: pointer;
            }}
            .center-marker {{
                width: 40px;
                height: 40px;
                background: #FF6B6B;
                border: 4px solid white;
                border-radius: 50%;
                color: white;
                font-weight: bold;
                font-size: 18px;
                text-align: center;
                line-height: 32px;
                box-shadow: 0 3px 6px rgba(0,0,0,0.4);
                cursor: pointer;
            }}
            .restaurant-marker {{
                width: 36px;
                height: 36px;
                background: #34A853;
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
            .info-window {{
                padding: 15px;
                min-width: 250px;
                font-family: Arial, sans-serif;
            }}
            .info-title {{
                font-weight: bold;
                font-size: 16px;
                margin-bottom: 8px;
                color: #333;
            }}
            .info-content {{
                font-size: 13px;
                color: #666;
                line-height: 1.5;
            }}
            .rating {{
                color: #FF6B6B;
                font-weight: bold;
            }}
            
            .spinner {{
                border: 4px solid #f3f3f3;
                border-top: 4px solid #FF6B6B;
                border-radius: 50%;
                width: 40px;
                height: 40px;
                animation: spin 1s linear infinite;
                margin: 0 auto 15px;
            }}
            
            @keyframes spin {{
                0% {{ transform: rotate(0deg); }}
                100% {{ transform: rotate(360deg); }}
            }}
        </style>
    </head>
    <body>
        <div id="map">
            <div id="loading">
                <div class="spinner"></div>
                <div>지도를 로딩하고 있습니다...</div>
            </div>
        </div>
        
        <div id="debug-info" style="display: none;">
            <div><strong>디버그 정보:</strong></div>
            <div>API Key: {kakao_app_key[:10]}...</div>
            <div>참석자 수: {len(participant_markers)}</div>
            <div>맛집 수: {len(restaurant_markers)}</div>
            <div>중심점: {center_result['center']['lat']:.4f}, {center_result['center']['lng']:.4f}</div>
        </div>
        
        <script>
            console.log('🗺️ 카카오맵 초기화 시작...');
            console.log('API Key:', '{kakao_app_key[:10]}...');
            
            // 로딩 표시
            function showLoading(show) {{
                const loading = document.getElementById('loading');
                if (loading) {{
                    loading.style.display = show ? 'block' : 'none';
                }}
            }}
            
            // 디버그 정보 토글
            function toggleDebug() {{
                const debug = document.getElementById('debug-info');
                debug.style.display = debug.style.display === 'none' ? 'block' : 'none';
            }}
            
            // 더블클릭으로 디버그 정보 토글
            document.getElementById('map').addEventListener('dblclick', toggleDebug);
            
            try {{
                // 카카오맵 초기화
                console.log('📍 지도 컨테이너 설정...');
                var mapContainer = document.getElementById('map');
                var mapOption = {{
                    center: new kakao.maps.LatLng({center_result['center']['lat']}, {center_result['center']['lng']}),
                    level: 5
                }};
                
                console.log('🗺️ 지도 객체 생성...');
                var map = new kakao.maps.Map(mapContainer, mapOption);
                
                // 지도 로딩 완료 후 로딩 숨기기
                kakao.maps.event.addListener(map, 'tilesloaded', function() {{
                    console.log('✅ 지도 타일 로딩 완료');
                    showLoading(false);
                }});
                
                // 인포윈도우 생성
                var infowindow = new kakao.maps.InfoWindow({{zIndex:1}});
                console.log('💬 인포윈도우 생성 완료');
                
                // 참석자 마커들
                console.log('👥 참석자 마커 생성 중...');
                var participantMarkers = {json.dumps(participant_markers)};
                participantMarkers.forEach(function(marker, index) {{
                    var position = new kakao.maps.LatLng(marker.lat, marker.lng);
                    
                    var customOverlay = new kakao.maps.CustomOverlay({{
                        position: position,
                        content: '<div class="participant-marker">' + marker.number + '</div>',
                        yAnchor: 1
                    }});
                    
                    customOverlay.setMap(map);
                    console.log('👤 참석자 마커 생성:', marker.name);
                    
                    // 클릭 이벤트
                    kakao.maps.event.addListener(customOverlay, 'click', function() {{
                        var content = '<div class="info-window">' +
                                     '<div class="info-title">👤 ' + marker.name + '</div>' +
                                     '<div class="info-content">' + marker.address + '</div>' +
                                     '</div>';
                        infowindow.setContent(content);
                        infowindow.setPosition(position);
                        infowindow.open(map);
                    }});
                }});
                
                // 중간지점 마커
                console.log('🎯 중간지점 마커 생성 중...');
                var centerPosition = new kakao.maps.LatLng({center_result['center']['lat']}, {center_result['center']['lng']});
                var centerOverlay = new kakao.maps.CustomOverlay({{
                    position: centerPosition,
                    content: '<div class="center-marker">🎯</div>',
                    yAnchor: 1
                }});
                centerOverlay.setMap(map);
                console.log('🎯 중간지점 마커 생성 완료');
                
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
                console.log('🍽️ 맛집 마커 생성 중...');
                var restaurantMarkers = {json.dumps(restaurant_markers)};
                restaurantMarkers.forEach(function(restaurant) {{
                    var position = new kakao.maps.LatLng(restaurant.lat, restaurant.lng);
                    
                    var customOverlay = new kakao.maps.CustomOverlay({{
                        position: position,
                        content: '<div class="restaurant-marker">' + restaurant.number + '</div>',
                        yAnchor: 1
                    }});
                    
                    customOverlay.setMap(map);
                    console.log('🍽️ 맛집 마커 생성:', restaurant.name);
                    
                    kakao.maps.event.addListener(customOverlay, 'click', function() {{
                        var content = '<div class="info-window">' +
                                     '<div class="info-title">🍽️ ' + restaurant.name + '</div>' +
                                     '<div class="info-content">' +
                                     '<div class="rating">⭐ ' + restaurant.rating + '/5.0 (' + restaurant.review_count + '개 리뷰)</div>' +
                                     restaurant.category + '<br>' +
                                     restaurant.address + '<br>' +
                                     (restaurant.phone ? '📞 ' + restaurant.phone + '<br>' : '') +
                                     '🚶 도보 ' + restaurant.walk_time + '분 (' + Math.round(restaurant.distance) + 'm)' +
                                     '</div>' +
                                     '</div>';
                        infowindow.setContent(content);
                        infowindow.setPosition(position);
                        infowindow.open(map);
                    }});
                }});
                
                // 지도 범위 조정
                console.log('📏 지도 범위 조정 중...');
                var bounds = new kakao.maps.LatLngBounds();
                
                participantMarkers.forEach(function(marker) {{
                    bounds.extend(new kakao.maps.LatLng(marker.lat, marker.lng));
                }});
                
                restaurantMarkers.forEach(function(marker) {{
                    bounds.extend(new kakao.maps.LatLng(marker.lat, marker.lng));
                }});
                
                bounds.extend(centerPosition);
                map.setBounds(bounds);
                
                // 줌 레벨 조정
                setTimeout(function() {{
                    var currentLevel = map.getLevel();
                    if (currentLevel < 3) {{
                        map.setLevel(3);
                    }}
                    console.log('✅ 지도 초기화 완료! 줌 레벨:', currentLevel);
                    showLoading(false);
                }}, 500);
                
            }} catch (error) {{
                console.error('❌ 지도 초기화 오류:', error);
                showLoading(false);
                document.getElementById('map').innerHTML = 
                    '<div style="padding: 50px; text-align: center; color: red;">' +
                    '<h3>❌ 지도 로딩 실패</h3>' +
                    '<p>오류: ' + error.message + '</p>' +
                    '<p>F12 Console에서 자세한 오류를 확인하세요.</p>' +
                    '</div>';
            }}
            
            console.log('🏁 스크립트 실행 완료');
        </script>
    </body>
    </html>
    """
    
    return html_content

def render_location_selector(participant_name="사용자"):
    """위치 선택 인터페이스"""
    st.markdown(f"### 📍 {participant_name}님의 위치 선택")
    
    address_input = st.text_input(
        "출발지 주소를 입력하세요",
        placeholder="예: 서울시 강남구 역삼동, 부산시 해운대구 등",
        help="정확한 주소를 입력하면 더 정확한 추천을 받을 수 있습니다."
    )
    
    if address_input and st.button("🔍 주소 검색"):
        with st.spinner("주소를 검색하고 있습니다..."):
            result = geocoding_simple(address_input)
            
            if result:
                st.success(f"✅ 주소 검색 완료: {result['address']}")
                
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
                <div id="simple-map" style="width:100%;height:300px;border-radius:8px;border:2px solid #ddd;"></div>
                <script type="text/javascript" src="//dapi.kakao.com/v2/maps/sdk.js?appkey={get_kakao_api_key()}"></script>
                <script>
                    try {{
                        console.log('🗺️ 단일 지도 초기화...');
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
                        console.log('✅ 단일 지도 초기화 완료');
                    }} catch (error) {{
                        console.error('❌ 단일 지도 오류:', error);
                        document.getElementById('simple-map').innerHTML = 
                            '<div style="padding: 50px; text-align: center; color: red;">지도 로딩 실패: ' + error.message + '</div>';
                    }}
                </script>
                """
                components.html(simple_map_html, height=320)
                
                return location_data
            else:
                st.error("❌ 주소를 찾을 수 없습니다. 다른 주소로 다시 시도해주세요.")
    
    return None

def render_demo():
    """카카오맵 데모 렌더링"""
    
    st.markdown("# 🗺️ 카카오맵 모임 장소 추천 데모")
    st.markdown("참석자들의 위치를 입력하고 중간지점 맛집을 추천받아보세요!")
    
    # 사이드바에서 참석자 관리
    st.sidebar.markdown("## 👥 참석자 관리")
    
    # 세션 상태 초기화
    if 'demo_participants' not in st.session_state:
        st.session_state.demo_participants = []
    
    # 샘플 데이터 추가 버튼
    with st.sidebar:
        if st.button("📝 샘플 데이터 추가"):
            st.session_state.demo_participants = [
                {
                    'name': '김철수',
                    'address': '서울특별시 강남구 역삼동',
                    'coordinates': {'lat': 37.4979, 'lng': 127.0276}
                },
                {
                    'name': '이영희', 
                    'address': '서울특별시 마포구 홍대입구',
                    'coordinates': {'lat': 37.5558, 'lng': 126.9226}
                },
                {
                    'name': '박민수',
                    'address': '서울특별시 송파구 잠실동',
                    'coordinates': {'lat': 37.5133, 'lng': 127.1006}
                },
                {
                    'name': '최지은',
                    'address': '서울특별시 종로구 인사동',
                    'coordinates': {'lat': 37.5717, 'lng': 126.9857}
                }
            ]
            st.success("✅ 샘플 데이터가 추가되었습니다!")
            st.rerun()
        
        # 참석자 추가
        st.markdown("### ➕ 새 참석자 추가")
        new_name = st.text_input("이름", key="new_participant_name")
        
        if new_name:
            location_result = render_location_selector(new_name)
            
            if location_result and st.button("✅ 참석자 추가"):
                new_participant = {
                    'name': new_name,
                    'address': location_result['address'],
                    'coordinates': location_result['coordinates']
                }
                st.session_state.demo_participants.append(new_participant)
                st.success(f"✅ {new_name}님이 추가되었습니다!")
                st.rerun()
        
        # 현재 참석자 목록
        st.markdown("### 👥 현재 참석자")
        if st.session_state.demo_participants:
            for i, participant in enumerate(st.session_state.demo_participants):
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.write(f"**{participant['name']}**")
                    st.caption(participant['address'])
                with col2:
                    if st.button("❌", key=f"remove_{i}"):
                        st.session_state.demo_participants.pop(i)
                        st.rerun()
        else:
            st.info("아직 참석자가 없습니다.")
        
        # 전체 삭제
        if st.session_state.demo_participants and st.button("🗑️ 전체 삭제"):
            st.session_state.demo_participants = []
            st.rerun()
    
    # 메인 영역
    st.markdown("---")
    
    # 지도 디버그 옵션 추가
    debug_mode = st.checkbox("🔧 지도 디버그 모드", help="지도 로딩 문제를 진단합니다")
    
    # 검색 옵션
    col1, col2 = st.columns([1, 1])
    with col1:
        search_query = st.selectbox(
            "🔍 검색할 음식 종류",
            ["맛집", "한식", "중식", "일식", "양식", "카페", "치킨", "피자", "술집", "고기집"],
            index=0
        )
    
    with col2:
        if st.button("🔄 새로고침"):
            st.rerun()
    
    # 지도 및 추천 결과 표시
    if len(st.session_state.demo_participants) >= 2:
        try:
            # 중간지점 계산
            with st.spinner("🎯 중간지점을 계산하고 있습니다..."):
                center_result = calculate_center_point(st.session_state.demo_participants)
            
            # 맛집 검색
            with st.spinner("🍽️ 주변 맛집을 검색하고 있습니다..."):
                restaurants = search_places_simple(
                    search_query,
                    center_result['center']['lat'],
                    center_result['center']['lng']
                )
            
            # 결과 표시
            col_map, col_summary = st.columns([2, 1])
            
            with col_map:
                st.markdown("### 🗺️ 추천 지도")
                
                if debug_mode:
                    st.info(f"""
                    **🔧 디버그 정보:**
                    - API Key: {get_kakao_api_key()[:10]}...
                    - 참석자 수: {len(st.session_state.demo_participants)}
                    - 맛집 수: {len(restaurants)}
                    - 중심점: {center_result['center']['lat']:.4f}, {center_result['center']['lng']:.4f}
                    """)
                
                if restaurants:
                    # 지도 HTML 생성 및 표시
                    map_html = generate_map_html(st.session_state.demo_participants, center_result, restaurants)
                    components.html(map_html, height=650)
                    
                    # 지도 사용법 안내
                    st.info("""
                    **🗺 지도 사용법:**
                    - **마커 클릭**: 상세 정보 확인
                    - **더블클릭**: 디버그 정보 토글
                    - **F12 Console**: 상세 로그 확인
                    """)
                    
                    # 지도 범례
                    st.markdown("""
                    **🗺 지도 범례**
                    - 🔵 **파란 마커**: 참석자 위치 (번호순)
                    - 🔴 **빨간 마커**: 최적 중간점  
                    - 🟢 **초록 마커**: 추천 맛집 (추천순)
                    """)
                else:
                    st.error("🔍 주변에서 맛집을 찾을 수 없습니다.")
            
            with col_summary:
                # 중간지점 정보
                st.markdown("### 🎯 중간지점 정보")
                st.info(f"""
                **평균 거리**: {center_result['avg_distance']}km  
                **최대 거리**: {center_result['max_distance']}km  
                **참석자 수**: {len(st.session_state.demo_participants)}명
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
                            st.write(f"**평점**: ⭐ {restaurant['rating']}/5.0 ({restaurant['review_count']}개 리뷰)")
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
        
        except Exception as e:
            st.error(f"지도 렌더링 중 오류가 발생했습니다: {e}")
            
            # 디버그 정보 표시
            with st.expander("🔧 디버그 정보"):
                st.json({
                    "participants": st.session_state.demo_participants,
                    "search_query": search_query,
                    "error": str(e),
                    "api_key": get_kakao_api_key()[:10] + "...",
                    "rest_key_length": len(get_kakao_rest_api_key())
                })
                
                st.markdown("""
                **해결 방법:**
                1. **F12 → Console**에서 상세 오류 확인
                2. 페이지 새로고침
                3. 브라우저 캐시 삭제
                4. 다른 브라우저에서 테스트
                """)
    
    elif len(st.session_state.demo_participants) == 1:
        st.warning("⚠️ 중간지점 계산을 위해 최소 2명의 참석자가 필요합니다.")
        
        # 단일 참석자 위치 표시
        participant = st.session_state.demo_participants[0]
        st.markdown(f"### 📍 {participant['name']}님의 위치")
        
        single_map_html = f"""
        <div id="single-map" style="width:100%;height:400px;border-radius:8px;border:2px solid #ddd;"></div>
        <script type="text/javascript" src="//dapi.kakao.com/v2/maps/sdk.js?appkey={get_kakao_api_key()}"></script>
        <script>
            try {{
                console.log('🗺️ 단일 참석자 지도 초기화...');
                var container = document.getElementById('single-map');
                var options = {{
                    center: new kakao.maps.LatLng({participant['coordinates']['lat']}, {participant['coordinates']['lng']}),
                    level: 4
                }};
                var map = new kakao.maps.Map(container, options);
                
                var markerPosition = new kakao.maps.LatLng({participant['coordinates']['lat']}, {participant['coordinates']['lng']});
                var marker = new kakao.maps.Marker({{
                    position: markerPosition
                }});
                marker.setMap(map);
                
                var infowindow = new kakao.maps.InfoWindow({{
                    content: '<div style="padding:5px;">{participant['name']}<br>{participant['address']}</div>'
                }});
                infowindow.open(map, marker);
                console.log('✅ 단일 참석자 지도 완료');
            }} catch (error) {{
                console.error('❌ 단일 지도 오류:', error);
                document.getElementById('single-map').innerHTML = 
                    '<div style="padding: 50px; text-align: center; color: red;">지도 로딩 실패: ' + error.message + '</div>';
            }}
        </script>
        """
        
        components.html(single_map_html, height=420)
        
    else:
        st.info("👆 사이드바에서 참석자를 추가하시거나 '샘플 데이터 추가' 버튼을 클릭해보세요!")
        
        # 사용법 안내
        st.markdown("### 📖 사용법")
        st.markdown("""
        1. **사이드바**에서 **'샘플 데이터 추가'** 버튼 클릭 (빠른 테스트)
        2. 또는 **직접 참석자 추가**:
           - 이름 입력 → 주소 입력 → 주소 검색 → 참석자 추가
        3. **최소 2명** 이상 등록하면 **중간지점 계산** 및 **맛집 추천**
        4. 지도에서 **마커 클릭**으로 상세 정보 확인
        5. **F12 Console**에서 지도 로딩 상태 확인 가능
        """)
        
        # 기능 소개
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("""
            #### 🎯 중간지점 계산
            - 모든 참석자의 기하학적 중심점
            - 개별 이동거리 및 시간 계산
            - 최적화된 만남 위치 제안
            """)
        
        with col2:
            st.markdown("""
            #### 🍽️ 맛집 추천
            - 카테고리별 맛집 검색
            - 거리별 정렬 및 필터링
            - 도보 이동시간 계산
            """)
        
        with col3:
            st.markdown("""
            #### 🗺️ 인터랙티브 지도
            - 카카오맵 기반 시각화
            - 클릭으로 상세정보 표시
            - 디버그 모드 지원
            """)

def main():
    """메인 함수"""
    try:
        # 페이지 설정
        st.set_page_config(
            page_title="카카오맵 데모",
            page_icon="🗺️",
            layout="wide"
        )
        
        # API 키 상태 확인
        st.sidebar.markdown("## 🔧 API 설정 상태")
        
        kakao_app_key = get_kakao_api_key()
        kakao_rest_key = get_kakao_rest_api_key()
        
        # 디버그 정보 표시
        if st.sidebar.checkbox("🔍 디버그 모드"):
            st.sidebar.write(f"**JavaScript Key**: {kakao_app_key[:10]}...")
            st.sidebar.write(f"**REST API Key**: {kakao_rest_key[:10] if kakao_rest_key else '비어있음'}...")
            st.sidebar.write(f"**REST Key Length**: {len(kakao_rest_key)}")
        
        if kakao_app_key and len(kakao_app_key) > 10:
            st.sidebar.success("✅ 카카오 JavaScript 키 설정됨")
        else:
            st.sidebar.error("❌ 카카오 JavaScript 키 미설정")
        
        if kakao_rest_key and len(kakao_rest_key) > 10 and kakao_rest_key != 'your_kakao_rest_api_key_here':
            st.sidebar.success("✅ 카카오 REST API 키 설정됨")
            st.sidebar.info("🎆 실제 카카오 API 사용 가능!")
        else:
            st.sidebar.warning("⚠️ 카카오 REST API 키 미설정")
            st.sidebar.info("💡 Mock 데이터로 동작합니다")
        
        # 데모 렌더링
        render_demo()
        
    except Exception as e:
        st.error(f"데모 실행 중 오류가 발생했습니다: {e}")
        
        # 에러 정보 표시
        with st.expander("🔧 에러 상세정보"):
            st.exception(e)

if __name__ == "__main__":
    main()
