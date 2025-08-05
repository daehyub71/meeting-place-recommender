"""
지도 인터페이스 컴포넌트
- Folium 기반 인터랙티브 지도 제공
- 다양한 마커 타입 지원
- 참석자, 중심점, 추천 장소 시각화
"""

import streamlit as st
import folium
from streamlit_folium import st_folium
from enum import Enum
from typing import Dict, List, Optional, Tuple, Union
from datetime import datetime
import json


class MapMarkerType(Enum):
    """지도 마커 타입 정의"""
    PARTICIPANT = "participant"
    CENTER = "center"
    RECOMMENDED = "recommended"
    TRANSPORT = "transport"
    CUSTOM = "custom"


class MapInterface:
    """지도 인터페이스 메인 클래스"""
    
    def __init__(self, center: Tuple[float, float] = (37.5665, 126.9780), zoom: int = 12):
        self.center = center
        self.zoom = zoom
        self.colors = {
            MapMarkerType.PARTICIPANT: ['red', 'blue', 'green', 'purple', 'orange', 'darkred', 'darkblue', 'darkgreen', 'cadetblue', 'pink'],
            MapMarkerType.CENTER: 'lightred',
            MapMarkerType.RECOMMENDED: 'green',
            MapMarkerType.TRANSPORT: 'orange',
            MapMarkerType.CUSTOM: 'gray'
        }
        
        self.icons = {
            MapMarkerType.PARTICIPANT: 'user',
            MapMarkerType.CENTER: 'bullseye',
            MapMarkerType.RECOMMENDED: 'cutlery',
            MapMarkerType.TRANSPORT: 'subway',
            MapMarkerType.CUSTOM: 'info'
        }
    
    def create_base_map(self, center: Optional[Tuple[float, float]] = None, zoom: Optional[int] = None) -> folium.Map:
        """기본 지도 생성"""
        map_center = center or self.center
        map_zoom = zoom or self.zoom
        
        return folium.Map(
            location=map_center,
            zoom_start=map_zoom,
            tiles='OpenStreetMap'
        )
    
    def add_marker(
        self, 
        map_obj: folium.Map, 
        location: Tuple[float, float], 
        marker_type: MapMarkerType,
        popup_content: str = "",
        tooltip: str = "",
        color_index: int = 0,
        custom_icon: Optional[str] = None,
        custom_color: Optional[str] = None
    ) -> folium.Marker:
        """마커 추가"""
        
        # 색상 결정
        if custom_color:
            color = custom_color
        elif marker_type == MapMarkerType.PARTICIPANT:
            colors = self.colors[marker_type]
            color = colors[color_index % len(colors)]
        else:
            color = self.colors[marker_type]
        
        # 아이콘 결정
        icon_name = custom_icon or self.icons[marker_type]
        
        # 마커 생성
        marker = folium.Marker(
            location=location,
            popup=folium.Popup(popup_content, max_width=300) if popup_content else None,
            tooltip=tooltip,
            icon=folium.Icon(color=color, icon=icon_name, prefix='fa')
        )
        
        marker.add_to(map_obj)
        return marker
    
    def add_circle(
        self, 
        map_obj: folium.Map, 
        center: Tuple[float, float], 
        radius: int,
        popup: str = "",
        color: str = 'red',
        fill_opacity: float = 0.1
    ) -> folium.Circle:
        """원형 영역 추가"""
        circle = folium.Circle(
            location=center,
            radius=radius,
            popup=popup,
            color=color,
            fillColor=color,
            fillOpacity=fill_opacity,
            weight=2,
            dashArray='5, 5'
        )
        
        circle.add_to(map_obj)
        return circle


def create_interactive_map(
    center: Tuple[float, float] = (37.5665, 126.9780),
    zoom: int = 12,
    height: int = 400,
    width: int = 700
) -> Dict:
    """기본 인터랙티브 지도 생성"""
    
    map_interface = MapInterface(center, zoom)
    map_obj = map_interface.create_base_map()
    
    # Streamlit에 지도 표시
    map_data = st_folium(
        map_obj,
        width=width,
        height=height,
        returned_objects=["last_object_clicked", "last_clicked"]
    )
    
    return map_data


def create_participant_map(participants: List[Dict], show_center: bool = True) -> folium.Map:
    """참석자 위치 표시 지도 생성"""
    
    if not participants:
        return MapInterface().create_base_map()
    
    # 지도 중심점과 줌 레벨 계산
    center = calculate_map_center(participants)
    zoom = calculate_optimal_zoom(participants)
    
    map_interface = MapInterface(center, zoom)
    map_obj = map_interface.create_base_map()
    
    # 참석자 마커 추가
    for i, participant in enumerate(participants):
        transport_icons = {
            '대중교통': '🚇',
            '자가용': '🚗', 
            '도보': '🚶',
            '택시/카풀': '🚕'
        }
        
        transport_icon = transport_icons.get(participant.get('transport_preference', '대중교통'), '📍')
        
        popup_html = create_participant_popup(participant, transport_icon, i)
        
        map_interface.add_marker(
            map_obj,
            location=(participant['coordinates']['lat'], participant['coordinates']['lng']),
            marker_type=MapMarkerType.PARTICIPANT,
            popup_content=popup_html,
            tooltip=f"{transport_icon} {participant['name']}",
            color_index=i
        )
    
    # 중심점 표시
    if show_center and len(participants) >= 2:
        center_popup = f"""
        <div style="text-align: center; font-family: Arial, sans-serif;">
            <h4 style="color: #FF6B6B;">🎯 기하학적 중심점</h4>
            <p>모든 참석자의 중간 지점</p>
            <p style="font-size: 12px; color: #666;">
                ({center[0]:.6f}, {center[1]:.6f})
            </p>
        </div>
        """
        
        map_interface.add_marker(
            map_obj,
            location=center,
            marker_type=MapMarkerType.CENTER,
            popup_content=center_popup,
            tooltip="🎯 중심점"
        )
        
        # 중심점 주변 반경 표시
        map_interface.add_circle(
            map_obj,
            center=center,
            radius=1000,
            popup="중심점 기준 1km 반경",
            color='red'
        )
    
    return map_obj


def create_results_map(
    center_point: Dict,
    participants: List[Dict], 
    recommended_places: List[Dict]
) -> folium.Map:
    """추천 결과 지도 생성"""
    
    center = (center_point['lat'], center_point['lng'])
    map_interface = MapInterface(center, 14)
    map_obj = map_interface.create_base_map()
    
    # 참석자 위치 마커 (파란색)
    for i, participant in enumerate(participants):
        map_interface.add_marker(
            map_obj,
            location=(participant['coordinates']['lat'], participant['coordinates']['lng']),
            marker_type=MapMarkerType.PARTICIPANT,
            popup_content=f"👤 {participant['name']}",
            tooltip=f"{participant['name']} ({participant.get('transport_preference', '대중교통')})",
            color_index=1  # 파란색으로 고정
        )
    
    # 중심점 마커 (빨간색)
    map_interface.add_marker(
        map_obj,
        location=center,
        marker_type=MapMarkerType.CENTER,
        popup_content="🎯 최적 중심점",
        tooltip="모든 참석자의 중간 지점"
    )
    
    # 추천 장소 마커 (초록색)
    for i, place in enumerate(recommended_places, 1):
        popup_html = create_place_popup(place, i)
        
        # 번호가 있는 마커 생성 (folium의 기본 기능 활용)
        folium.Marker(
            location=[place['coordinates']['lat'], place['coordinates']['lng']],
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=f"{i}. {place['name']} ⭐{place['rating']}",
            icon=folium.DivIcon(
                html=f"""
                <div style="
                    background-color: green; 
                    color: white; 
                    border-radius: 50%; 
                    width: 30px; 
                    height: 30px; 
                    display: flex; 
                    align-items: center; 
                    justify-content: center; 
                    font-weight: bold;
                    border: 2px solid white;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.3);
                ">{i}</div>
                """,
                icon_size=(30, 30),
                icon_anchor=(15, 15)
            )
        ).add_to(map_obj)
    
    # 검색 반경 표시
    map_interface.add_circle(
        map_obj,
        center=center,
        radius=1000,
        popup="검색 반경 1km",
        color='red'
    )
    
    return map_obj


def create_location_selector_map(
    center: Tuple[float, float] = (37.5665, 126.9780),
    zoom: int = 12,
    on_click_callback = None
) -> Dict:
    """위치 선택용 인터랙티브 지도"""
    
    map_interface = MapInterface(center, zoom)
    map_obj = map_interface.create_base_map()
    
    # 클릭 이벤트를 위한 JavaScript 추가
    click_handler = """
    <script>
    function onMapClick(e) {
        const lat = e.latlng.lat;
        const lng = e.latlng.lng;
        
        // 기존 마커 제거
        if (window.selectedMarker) {
            map.removeLayer(window.selectedMarker);
        }
        
        // 새 마커 추가
        window.selectedMarker = L.marker([lat, lng], {
            icon: L.divIcon({
                html: '<div style="background: red; width: 20px; height: 20px; border-radius: 50%; border: 2px solid white;"></div>',
                iconSize: [20, 20],
                iconAnchor: [10, 10]
            })
        }).addTo(map);
        
        // 좌표 정보 저장
        window.selectedLocation = {lat: lat, lng: lng};
        
        // 콜백 함수 호출
        if (window.onLocationSelected) {
            window.onLocationSelected(lat, lng);
        }
    }
    
    // 지도 클릭 이벤트 리스너 추가
    map.on('click', onMapClick);
    </script>
    """
    
    # HTML에 스크립트 추가
    st.components.v1.html(click_handler, height=0)
    
    # Streamlit에 지도 표시
    map_data = st_folium(
        map_obj,
        width=700,
        height=500,
        returned_objects=["last_object_clicked", "last_clicked"]
    )
    
    return map_data


def render_map_legend(map_type: str = "participant"):
    """지도 범례 렌더링"""
    
    legends = {
        "participant": """
        **🗺 지도 범례**
        - 👤 **색깔 마커**: 각 참석자 위치
        - 🎯 **빨간 마커**: 기하학적 중간 지점 (2명 이상)
        - ⭕ **빨간 원**: 중심점 기준 1km 반경
        """,
        
        "results": """
        **🗺 지도 범례**
        - 👤 **파란 마커**: 참석자 위치
        - 🎯 **빨간 마커**: 최적 중심점
        - 🍽 **초록 마커**: 추천 장소 (번호순)
        - ⭕ **점선 원**: 검색 반경 1km
        """,
        
        "selector": """
        **🗺 지도 사용법**
        - 지도를 클릭하여 위치를 선택하세요
        - 빨간 마커가 선택된 위치를 표시합니다
        - 확대/축소로 정확한 위치를 찾으세요
        """
    }
    
    st.markdown(legends.get(map_type, legends["participant"]))


# 유틸리티 함수들
def calculate_map_center(participants: List[Dict]) -> Tuple[float, float]:
    """참석자들의 중심점 계산"""
    if not participants:
        return (37.5665, 126.9780)  # 서울 시청 기본값
    
    lats = [p['coordinates']['lat'] for p in participants]
    lngs = [p['coordinates']['lng'] for p in participants]
    
    center_lat = sum(lats) / len(lats)
    center_lng = sum(lngs) / len(lngs)
    
    return (center_lat, center_lng)


def calculate_optimal_zoom(participants: List[Dict]) -> int:
    """참석자들 위치에 따른 적절한 줌 레벨 계산"""
    if len(participants) <= 1:
        return 13
    
    lats = [p['coordinates']['lat'] for p in participants]
    lngs = [p['coordinates']['lng'] for p in participants]
    
    lat_range = max(lats) - min(lats)
    lng_range = max(lngs) - min(lngs)
    max_range = max(lat_range, lng_range)
    
    if max_range > 0.1:
        return 11
    elif max_range > 0.05:
        return 12
    elif max_range > 0.02:
        return 13
    elif max_range > 0.01:
        return 14
    else:
        return 15


def create_participant_popup(participant: Dict, transport_icon: str, index: int) -> str:
    """참석자 팝업 HTML 생성"""
    colors = ['red', 'blue', 'green', 'purple', 'orange', 'darkred', 'darkblue', 'darkgreen', 'cadetblue', 'pink']
    color = colors[index % len(colors)]
    
    return f"""
    <div style="font-family: Arial, sans-serif; min-width: 200px;">
        <h4 style="margin: 0 0 10px 0; color: {color};">{transport_icon} {participant['name']}</h4>
        <p style="margin: 5px 0;"><strong>주소:</strong><br>{participant.get('address', '주소 정보 없음')}</p>
        <p style="margin: 5px 0;"><strong>교통수단:</strong> {participant.get('transport_preference', '미설정')}</p>
        <p style="margin: 5px 0;"><strong>참여 시간:</strong><br>{participant.get('joined_at', datetime.now()).strftime('%m-%d %H:%M')}</p>
        {f'<p style="margin: 5px 0;"><strong>특별사항:</strong><br>{participant.get("special_note")}</p>' if participant.get('special_note') else ''}
        <p style="margin: 5px 0; font-size: 12px; color: #666;">
            좌표: ({participant['coordinates']['lat']:.6f}, {participant['coordinates']['lng']:.6f})
        </p>
    </div>
    """


def create_place_popup(place: Dict, index: int) -> str:
    """장소 팝업 HTML 생성"""
    return f"""
    <div style="font-family: Arial, sans-serif; min-width: 250px;">
        <h4 style="margin: 0 0 10px 0; color: green;">{index}. {place['name']}</h4>
        <p><strong>⭐ {place['rating']}</strong> ({place['review_count']}개 리뷰)</p>
        <p><strong>💰</strong> {place['price_range']}</p>
        <p><strong>📍</strong> {place['distance']}m</p>
        <p><strong>📞</strong> {place['phone']}</p>
        <p><strong>🕒</strong> {place['operating_hours']}</p>
        <div style="margin-top: 10px;">
            {''.join([f'<span style="background: #e8f5e8; padding: 2px 6px; border-radius: 3px; margin: 2px; font-size: 12px;">{feature}</span>' for feature in place.get('features', [])])}
        </div>
    </div>
    """


def render_map_with_folium(
    map_obj: folium.Map, 
    width: int = 700, 
    height: int = 500,
    key: Optional[str] = None
) -> Dict:
    """Folium 지도를 Streamlit에 렌더링"""
    
    return st_folium(
        map_obj,
        width=width,
        height=height,
        returned_objects=["last_object_clicked", "last_clicked"],
        key=key
    )


# 편의 함수들
def quick_participant_map(participants: List[Dict]) -> None:
    """빠른 참석자 지도 표시"""
    if participants:
        map_obj = create_participant_map(participants)
        render_map_with_folium(map_obj)
        render_map_legend("participant")
    else:
        st.info("참석자가 없습니다.")


def quick_results_map(center_point: Dict, participants: List[Dict], places: List[Dict]) -> None:
    """빠른 결과 지도 표시"""
    if participants and places:
        map_obj = create_results_map(center_point, participants, places)
        render_map_with_folium(map_obj)
        render_map_legend("results")
    else:
        st.warning("표시할 데이터가 부족합니다.")
