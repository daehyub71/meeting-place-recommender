# app/components/map_interface.py
"""
지도 기반 위치 선택 인터페이스
- Folium 기반 인터랙티브 지도
- 클릭으로 위치 선택
- 현재 위치 자동 감지
- 주소 검색 기능
"""

import streamlit as st
import folium
from streamlit_folium import st_folium
import json
from typing import Dict, Optional, Tuple, List
from datetime import datetime

# 카카오 API 서비스 임포트
try:
    from app.services.kakao_api_service import geocoding_sync, reverse_geocoding_sync
except ImportError:
    def geocoding_sync(address: str) -> Optional[Dict]:
        return None
    def reverse_geocoding_sync(lat: float, lng: float) -> Optional[Dict]:
        return None

class MapInterface:
    def __init__(self):
        # 서울 중심 좌표
        self.default_center = [37.5665, 126.9780]
        self.default_zoom = 11
        
        # 지도 스타일 설정
        self.map_style = {
            "width": "100%",
            "height": 400,
        }
    
    def render_location_selector(self, session_id: str = None, participant_name: str = None) -> Optional[Dict]:
        """위치 선택 지도 렌더링"""
        st.markdown("### 📍 출발지 위치 선택")
        
        # 세션 상태 초기화
        if f'selected_location_{session_id}' not in st.session_state:
            st.session_state[f'selected_location_{session_id}'] = None
        
        # 주소 검색 기능
        search_col1, search_col2 = st.columns([3, 1])
        
        with search_col1:
            search_address = st.text_input(
                "🔍 주소 검색",
                placeholder="예: 서울특별시 강남구 역삼동",
                help="주소를 입력하면 해당 위치로 지도가 이동합니다",
                key=f"address_search_{session_id}"
            )
        
        with search_col2:
            st.markdown("<br>", unsafe_allow_html=True)  # 버튼 정렬용
            search_button = st.button("🔍 검색", key=f"search_btn_{session_id}")
        
        # 현재 위치 버튼
        current_location_col1, current_location_col2, current_location_col3 = st.columns([1, 2, 1])
        with current_location_col2:
            if st.button("📱 현재 위치 사용", key=f"current_location_{session_id}", type="secondary"):
                st.info("💡 브라우저에서 위치 권한을 허용해주세요. (현재는 서울 중심으로 설정)")
                # 실제로는 JavaScript geolocation API를 사용해야 함
                map_center = self.default_center
            else:
                map_center = self.default_center
        
        # 주소 검색 처리
        if search_button and search_address:
            with st.spinner("주소를 검색하는 중..."):
                geocode_result = geocoding_sync(search_address)
                if geocode_result:
                    map_center = [geocode_result['latitude'], geocode_result['longitude']]
                    st.success(f"✅ '{search_address}' 위치를 찾았습니다!")
                else:
                    st.error("❌ 주소를 찾을 수 없습니다. 다른 주소를 시도해보세요.")
                    map_center = self.default_center
        else:
            map_center = self.default_center
        
        # 지도 생성
        folium_map = self._create_interactive_map(map_center, participant_name)
        
        # 지도 렌더링
        st.markdown("#### 지도에서 출발지를 클릭해주세요")
        st.info("🖱️ 지도를 클릭하면 해당 위치가 출발지로 설정됩니다.")
        
        # Streamlit-Folium으로 지도 표시
        map_data = st_folium(
            folium_map,
            width=700,
            height=400,
            returned_objects=["last_object_clicked"],
            key=f"location_map_{session_id}"
        )
        
        # 클릭 이벤트 처리
        selected_location = None
        if map_data["last_object_clicked"]:
            clicked_data = map_data["last_object_clicked"]
            if clicked_data and "lat" in clicked_data and "lng" in clicked_data:
                lat = clicked_data["lat"]
                lng = clicked_data["lng"]
                
                # 역지오코딩으로 주소 조회
                with st.spinner("선택한 위치의 주소를 확인하는 중..."):
                    address_result = reverse_geocoding_sync(lat, lng)
                    address = address_result.get("address", f"위도: {lat:.6f}, 경도: {lng:.6f}") if address_result else f"위도: {lat:.6f}, 경도: {lng:.6f}"
                
                selected_location = {
                    "latitude": lat,
                    "longitude": lng,
                    "address": address,
                    "selected_at": datetime.now()
                }
                
                # 세션에 저장
                st.session_state[f'selected_location_{session_id}'] = selected_location
        
        # 선택된 위치 표시
        current_selection = st.session_state.get(f'selected_location_{session_id}')
        if current_selection:
            st.success("✅ 출발지가 선택되었습니다!")
            
            col_info1, col_info2 = st.columns([2, 1])
            
            with col_info1:
                st.markdown(f"""
                **📍 선택된 위치**  
                **주소**: {current_selection['address']}  
                **좌표**: {current_selection['latitude']:.6f}, {current_selection['longitude']:.6f}  
                **선택 시간**: {current_selection['selected_at'].strftime('%Y-%m-%d %H:%M:%S')}
                """)
            
            with col_info2:
                if st.button("🔄 다시 선택", key=f"reselect_{session_id}"):
                    st.session_state[f'selected_location_{session_id}'] = None
                    st.rerun()
        
        return current_selection
    
    def _create_interactive_map(self, center: List[float], participant_name: str = None) -> folium.Map:
        """인터랙티브 지도 생성"""
        # 기본 지도 생성
        folium_map = folium.Map(
            location=center,
            zoom_start=self.default_zoom,
            tiles="OpenStreetMap"
        )
        
        # 추가 타일 레이어
        folium.TileLayer(
            tiles="Stamen Terrain",
            name="지형도"
        ).add_to(folium_map)
        
        folium.TileLayer(
            tiles="Stamen Toner",
            name="흑백"
        ).add_to(folium_map)
        
        # 지도 컨트롤 추가
        folium.LayerControl().add_to(folium_map)
        
        # 클릭 위치 표시용 마커 (JavaScript)
        click_marker_js = """
        var clickMarker = null;
        
        function onMapClick(e) {
            if (clickMarker) {
                map.removeLayer(clickMarker);
            }
            
            clickMarker = L.marker(e.latlng, {
                icon: L.divIcon({
                    html: '<div style="background-color: #FF6B6B; color: white; border-radius: 50%; width: 30px; height: 30px; display: flex; align-items: center; justify-content: center; font-weight: bold; box-shadow: 0 2px 6px rgba(0,0,0,0.3);">📍</div>',
                    iconSize: [30, 30],
                    className: 'custom-marker'
                })
            }).addTo(map);
            
            clickMarker.bindPopup('선택된 위치<br>위도: ' + e.latlng.lat.toFixed(6) + '<br>경도: ' + e.latlng.lng.toFixed(6)).openPopup();
        }
        
        map.on('click', onMapClick);
        """
        
        # JavaScript 추가
        folium_map.get_root().html.add_child(
            folium.Element(f'<script>{click_marker_js}</script>')
        )
        
        # 참가자 이름이 있으면 중심에 임시 마커 표시
        if participant_name:
            folium.Marker(
                center,
                popup=f"{participant_name}님의 위치를 선택해주세요",
                tooltip="클릭하여 정확한 위치를 선택하세요",
                icon=folium.Icon(color="blue", icon="user", prefix="fa")
            ).add_to(folium_map)
        
        return folium_map
    
    def render_participants_map(self, participants: List[Dict], center_point: Dict = None, 
                              recommended_places: List[Dict] = None) -> folium.Map:
        """참석자들과 추천 장소를 표시하는 지도"""
        # 참석자들의 중심점 계산 (center_point가 없는 경우)
        if not center_point and participants:
            avg_lat = sum(p['coordinates']['lat'] for p in participants) / len(participants)
            avg_lng = sum(p['coordinates']['lng'] for p in participants) / len(participants)
            map_center = [avg_lat, avg_lng]
        elif center_point:
            map_center = [center_point['lat'], center_point['lng']]
        else:
            map_center = self.default_center
        
        # 지도 생성
        folium_map = folium.Map(
            location=map_center,
            zoom_start=12,
            tiles="OpenStreetMap"
        )
        
        # 참석자 마커 추가
        for i, participant in enumerate(participants):
            coords = participant['coordinates']
            
            # 다양한 색상의 마커
            colors = ['red', 'blue', 'green', 'purple', 'orange', 'darkred', 'lightred', 'beige', 'darkblue', 'darkgreen']
            color = colors[i % len(colors)]
            
            folium.Marker(
                [coords['lat'], coords['lng']],
                popup=f"""
                <div style='font-family: Arial; font-size: 12px;'>
                    <h4 style='margin: 0; color: {color};'>{participant['name']}</h4>
                    <p style='margin: 5px 0;'><strong>주소:</strong> {participant.get('address', '주소 없음')}</p>
                    <p style='margin: 5px 0;'><strong>좌표:</strong> {coords['lat']:.4f}, {coords['lng']:.4f}</p>
                    <p style='margin: 5px 0; font-size: 10px; color: #666;'>
                        참여 시간: {participant.get('joined_at', datetime.now()).strftime('%m-%d %H:%M') if isinstance(participant.get('joined_at'), datetime) else '정보 없음'}
                    </p>
                </div>
                """,
                tooltip=f"👤 {participant['name']}",
                icon=folium.Icon(color=color, icon="user", prefix="fa")
            ).add_to(folium_map)
        
        # 중간 지점 마커 추가
        if center_point:
            folium.Marker(
                [center_point['lat'], center_point['lng']],
                popup="""
                <div style='font-family: Arial; font-size: 12px; text-align: center;'>
                    <h4 style='margin: 0; color: #FF6B6B;'>🎯 최적 중간 지점</h4>
                    <p style='margin: 5px 0;'>모든 참석자를 고려한<br>최적의 만남 장소입니다</p>
                </div>
                """,
                tooltip="🎯 최적 중간 지점",
                icon=folium.Icon(color="red", icon="star", prefix="fa")
            ).add_to(folium_map)
            
            # 중간점 주변 원형 표시 (1km 반경)
            folium.Circle(
                [center_point['lat'], center_point['lng']],
                radius=1000,
                popup="추천 장소 검색 범위 (1km)",
                color="red",
                fillColor="red",
                fillOpacity=0.1
            ).add_to(folium_map)
        
        # 추천 장소 마커 추가
        if recommended_places:
            for i, place in enumerate(recommended_places[:5]):  # 상위 5개만
                if 'latitude' in place and 'longitude' in place:
                    folium.Marker(
                        [place['latitude'], place['longitude']],
                        popup=f"""
                        <div style='font-family: Arial; font-size: 12px;'>
                            <h4 style='margin: 0; color: #4ECDC4;'>{i+1}. {place['name']}</h4>
                            <p style='margin: 5px 0;'><strong>분류:</strong> {place.get('category', '정보없음')}</p>
                            <p style='margin: 5px 0;'><strong>주소:</strong> {place.get('address', '주소없음')}</p>
                            <p style='margin: 5px 0;'><strong>전화:</strong> {place.get('phone', '정보없음')}</p>
                            <p style='margin: 5px 0;'><strong>평점:</strong> ⭐ {place.get('rating', 'N/A')}</p>
                            {f"<p style='margin: 5px 0;'><strong>중심점에서:</strong> {place.get('distance_from_center', 'N/A')}m</p>" if place.get('distance_from_center') else ""}
                        </div>
                        """,
                        tooltip=f"🍽️ {place['name']}",
                        icon=folium.Icon(color="green", icon="cutlery", prefix="fa")
                    ).add_to(folium_map)
        
        # 레이어 컨트롤 추가
        folium.LayerControl().add_to(folium_map)
        
        return folium_map
    
    def render_final_result_map(self, participants: List[Dict], center_point: Dict, 
                              selected_place: Dict) -> folium.Map:
        """최종 선택된 장소를 강조하는 지도"""
        # 선택된 장소 중심으로 지도 생성
        folium_map = folium.Map(
            location=[selected_place['latitude'], selected_place['longitude']],
            zoom_start=14,
            tiles="OpenStreetMap"
        )
        
        # 선택된 장소 마커 (크고 눈에 띄게)
        folium.Marker(
            [selected_place['latitude'], selected_place['longitude']],
            popup=f"""
            <div style='font-family: Arial; font-size: 14px; text-align: center;'>
                <h3 style='margin: 0; color: #FF6B6B;'>🎉 선택된 모임 장소</h3>
                <h4 style='margin: 10px 0; color: #333;'>{selected_place['name']}</h4>
                <p style='margin: 5px 0;'><strong>주소:</strong> {selected_place.get('address', '')}</p>
                <p style='margin: 5px 0;'><strong>전화:</strong> {selected_place.get('phone', '정보없음')}</p>
                <p style='margin: 5px 0;'><strong>평점:</strong> ⭐ {selected_place.get('rating', 'N/A')}</p>
            </div>
            """,
            tooltip="🎉 최종 선택 장소",
            icon=folium.Icon(color="red", icon="star", prefix="fa", icon_size=(50, 50))
        ).add_to(folium_map)
        
        # 참석자 마커들 (작게)
        for participant in participants:
            coords = participant['coordinates']
            
            folium.CircleMarker(
                [coords['lat'], coords['lng']],
                radius=8,
                popup=f"👤 {participant['name']}",
                tooltip=participant['name'],
                color="blue",
                fillColor="lightblue",
                fillOpacity=0.7
            ).add_to(folium_map)
            
            # 참석자에서 선택된 장소까지 선 그리기
            folium.PolyLine(
                locations=[
                    [coords['lat'], coords['lng']],
                    [selected_place['latitude'], selected_place['longitude']]
                ],
                color="gray",
                weight=2,
                opacity=0.6,
                dash_array="5, 5"
            ).add_to(folium_map)
        
        # 중간점 마커 (참고용)
        if center_point:
            folium.CircleMarker(
                [center_point['lat'], center_point['lng']],
                radius=6,
                popup="🎯 계산된 중간점",
                tooltip="중간점",
                color="orange",
                fillColor="orange",
                fillOpacity=0.5
            ).add_to(folium_map)
        
        return folium_map

# 전역 인스턴스
map_interface = MapInterface()

# 편의 함수들
def render_location_selector(session_id: str, participant_name: str = None) -> Optional[Dict]:
    """위치 선택 지도 렌더링 (편의 함수)"""
    return map_interface.render_location_selector(session_id, participant_name)

def render_participants_map(participants: List[Dict], center_point: Dict = None, 
                          recommended_places: List[Dict] = None):
    """참석자 및 추천 장소 지도 표시 (편의 함수)"""
    folium_map = map_interface.render_participants_map(participants, center_point, recommended_places)
    st_folium(folium_map, width=700, height=500)

def render_final_result_map(participants: List[Dict], center_point: Dict, selected_place: Dict):
    """최종 결과 지도 표시 (편의 함수)"""
    folium_map = map_interface.render_final_result_map(participants, center_point, selected_place)
    st_folium(folium_map, width=700, height=500)

# __init__.py에서 요구하는 함수들 추가
def create_interactive_map(center: List[float] = None, participants: List[Dict] = None, 
                          zoom: int = 12, key: str = "map") -> folium.Map:
    """인터랙티브 지도 생성 (공용 함수)"""
    if center is None:
        center = [37.5665, 126.9780]  # 서울 중심
    
    return map_interface._create_interactive_map(center, participants[0]['name'] if participants else None)

def create_participant_map(participants: List[Dict], center_point: Dict = None) -> folium.Map:
    """참석자 지도 생성"""
    return map_interface.render_participants_map(participants, center_point)

def create_results_map(participants: List[Dict], center_point: Dict, selected_place: Dict) -> folium.Map:
    """결과 지도 생성"""
    return map_interface.render_final_result_map(participants, center_point, selected_place)

# 마커 타입 열거형
class MapMarkerType:
    PARTICIPANT = "participant"
    CENTER = "center"
    RECOMMENDED = "recommended"
    TRANSPORT = "transport"