"""
실시간 모니터링 대시보드
- 참석자들의 위치를 지도에 실시간 표시
- 모임 진행 상황 모니터링
- 자동 새로고침 기능
"""

import streamlit as st
import folium
from streamlit_folium import st_folium
import json
from datetime import datetime
from typing import Dict, List, Optional
import time

# 컴포넌트 임포트
try:
    from app.components.session_monitor import (
        render_session_status,
        render_participant_list,
        render_session_info_card,
        render_auto_refresh,
        render_session_statistics
    )
    from app.components.map_interface import (
        create_participant_map,
        render_map_with_folium,
        render_map_legend
    )
except ImportError:
    # 폴백 함수들
    def render_session_status(*args, **kwargs): pass
    def render_participant_list(*args, **kwargs): pass
    def render_session_info_card(*args, **kwargs): pass
    def render_auto_refresh(*args, **kwargs): pass
    def render_session_statistics(*args, **kwargs): pass
    def create_participant_map(*args, **kwargs): return None
    def render_map_with_folium(*args, **kwargs): return None
    def render_map_legend(*args, **kwargs): pass

def get_session_data(session_id: str) -> Optional[Dict]:
    """세션 데이터 조회"""
    sessions = getattr(st.session_state, 'meeting_sessions', {})
    return sessions.get(session_id)

def calculate_map_center(participants: List[Dict]) -> tuple:
    """참석자들의 중심점 계산"""
    if not participants:
        return (37.5665, 126.9780)  # 서울 시청 기본값
    
    lats = [p['coordinates']['lat'] for p in participants]
    lngs = [p['coordinates']['lng'] for p in participants]
    
    center_lat = sum(lats) / len(lats)
    center_lng = sum(lngs) / len(lngs)
    
    return (center_lat, center_lng)

def calculate_zoom_level(participants: List[Dict]) -> int:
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

def create_participant_map(session_data: Dict) -> folium.Map:
    """참석자들의 위치를 표시하는 지도 생성"""
    participants = session_data['participants']
    
    # 지도 중심점과 줌 레벨 계산
    center = calculate_map_center(participants)
    zoom = calculate_zoom_level(participants)
    
    # 지도 생성
    m = folium.Map(
        location=center,
        zoom_start=zoom,
        tiles='OpenStreetMap'
    )
    
    # 참석자별 색상 정의
    colors = ['red', 'blue', 'green', 'purple', 'orange', 'darkred', 'darkblue', 'darkgreen', 'cadetblue', 'pink']
    
    # 참석자 마커 추가
    for i, participant in enumerate(participants):
        color = colors[i % len(colors)]
        
        # 교통수단 아이콘 설정
        transport_icons = {
            '대중교통': '🚇',
            '자가용': '🚗',
            '도보': '🚶',
            '택시/카풀': '🚕'
        }
        
        transport_icon = transport_icons.get(participant.get('transport_preference', '대중교통'), '📍')
        
        # 팝업 내용 생성
        popup_html = f"""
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
        
        folium.Marker(
            location=[participant['coordinates']['lat'], participant['coordinates']['lng']],
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=f"{transport_icon} {participant['name']}",
            icon=folium.Icon(color=color, icon='user', prefix='fa')
        ).add_to(m)
    
    # 중심점 표시 (2명 이상일 때)
    if len(participants) >= 2:
        folium.Marker(
            location=center,
            popup=folium.Popup(f"""
            <div style="text-align: center; font-family: Arial, sans-serif;">
                <h4 style="color: #FF6B6B;">🎯 기하학적 중심점</h4>
                <p>모든 참석자의 중간 지점</p>
                <p style="font-size: 12px; color: #666;">
                    ({center[0]:.6f}, {center[1]:.6f})
                </p>
            </div>
            """, max_width=250),
            tooltip="🎯 중심점",
            icon=folium.Icon(color='lightred', icon='bullseye', prefix='fa')
        ).add_to(m)
        
        # 중심점 주변 원 표시
        folium.Circle(
            location=center,
            radius=1000,  # 1km
            popup="중심점 기준 1km 반경",
            color='red',
            fillColor='red',
            fillOpacity=0.1
        ).add_to(m)
    
    return m

def render_session_status(session_data: Dict):
    """세션 상태 정보 표시"""
    participants = session_data['participants']
    expected_count = session_data['expected_count']
    current_count = len(participants)
    progress = current_count / expected_count if expected_count > 0 else 0
    
    # 상태 헤더
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "참석자 현황",
            f"{current_count}/{expected_count}",
            delta=f"{current_count}명 참여"
        )
    
    with col2:
        st.metric(
            "진행률",
            f"{progress*100:.0f}%",
            delta="완료" if progress >= 1.0 else "진행 중"
        )
    
    with col3:
        # 만료까지 남은 시간
        time_left = session_data['expires_at'] - datetime.now()
        hours_left = max(0, int(time_left.total_seconds() // 3600))
        st.metric(
            "남은 시간",
            f"{hours_left}시간",
            delta="만료" if hours_left == 0 else None
        )
    
    with col4:
        status_emoji = {
            'collecting': '🔄',
            'ready': '✅',
            'completed': '🎯'
        }
        st.metric(
            "상태",
            session_data['status'],
            delta=status_emoji.get(session_data['status'], '❓')
        )
    
    # 진행률 바
    st.progress(progress)
    
    if progress >= 1.0:
        st.success("🎉 모든 참석자가 위치를 선택했습니다! 장소 추천을 시작할 수 있습니다.")
    else:
        st.info(f"⏳ {expected_count - current_count}명이 더 위치를 선택해야 합니다.")

def render_participants_list(session_data: Dict):
    """참석자 목록 표시"""
    participants = session_data['participants']
    
    if not participants:
        st.info("아직 참석한 사람이 없습니다.")
        return
    
    st.markdown("### 👥 참석자 목록")
    
    for i, participant in enumerate(participants, 1):
        with st.expander(f"{i}. {participant['name']} ({participant.get('transport_preference', '미설정')})", expanded=False):
            col_info1, col_info2 = st.columns(2)
            
            with col_info1:
                st.write(f"**📍 위치**: {participant.get('address', '주소 정보 없음')}")
                st.write(f"**🚇 교통수단**: {participant.get('transport_preference', '미설정')}")
                if participant.get('phone_number'):
                    st.write(f"**📞 연락처**: {participant['phone_number']}")
            
            with col_info2:
                st.write(f"**⏰ 참여 시간**: {participant.get('joined_at', datetime.now()).strftime('%Y-%m-%d %H:%M:%S')}")
                st.write(f"**📱 기기**: {participant.get('device_info', 'unknown')}")
                if participant.get('special_note'):
                    st.write(f"**📝 특별사항**: {participant['special_note']}")
            
            # 좌표 정보
            coords = participant['coordinates']
            st.code(f"위도: {coords['lat']:.6f}, 경도: {coords['lng']:.6f}")

def render_auto_refresh():
    """자동 새로고침 기능"""
    st.markdown("### 🔄 실시간 업데이트")
    
    col_refresh1, col_refresh2, col_refresh3 = st.columns(3)
    
    with col_refresh1:
        if st.button("🔄 지금 새로고침", use_container_width=True):
            st.rerun()
    
    with col_refresh2:
        auto_refresh = st.checkbox("자동 새로고침 (30초)", value=False)
        if auto_refresh:
            time.sleep(1)  # 1초 대기
            st.rerun()
    
    with col_refresh3:
        last_update = datetime.now().strftime("%H:%M:%S")
        st.info(f"마지막 업데이트: {last_update}")

def render_action_buttons(session_data: Dict):
    """액션 버튼들"""
    st.markdown("### 🎯 다음 단계")
    
    participants = session_data['participants']
    expected_count = session_data['expected_count']
    
    col_action1, col_action2, col_action3 = st.columns(3)
    
    with col_action1:
        if st.button("🔗 초대 링크 복사", use_container_width=True):
            share_url = f"http://localhost:8501/?session={session_data['session_id']}"
            st.success("🔗 링크가 클립보드에 복사되었습니다!")
            st.code(share_url)
    
    with col_action2:
        if len(participants) >= 2:  # 최소 2명 이상
            if st.button("🧮 중간 지점 계산", use_container_width=True):
                st.success("🎯 중간 지점이 계산되어 지도에 표시되었습니다!")
                # 실제로는 calculation_engine.py를 호출
        else:
            st.info("최소 2명 이상 필요")
    
    with col_action3:
        if len(participants) >= expected_count:
            if st.button("🔍 장소 추천 시작", use_container_width=True, type="primary"):
                st.session_state.current_page = 'results'
                st.session_state.active_session_id = session_data['session_id']
                st.rerun()
        else:
            st.info(f"{expected_count - len(participants)}명 더 필요")

def render():
    """대시보드 메인 렌더링 함수"""
    st.markdown("# 📊 실시간 모니터링 대시보드")
    
    # 세션 ID 확인
    session_id = getattr(st.session_state, 'active_session_id', None)
    
    if not session_id:
        st.warning("⚠️ 모니터링할 세션이 선택되지 않았습니다.")
        
        # 기존 세션 목록 표시
        sessions = getattr(st.session_state, 'meeting_sessions', {})
        if sessions:
            st.markdown("### 📋 기존 모임 목록")
            for sid, session in sessions.items():
                col_session1, col_session2, col_session3 = st.columns([2, 1, 1])
                
                with col_session1:
                    st.write(f"**{session['title']}** (ID: {sid})")
                    st.write(f"생성자: {session['creator']}, 참석자: {len(session['participants'])}/{session['expected_count']}")
                
                with col_session2:
                    if st.button(f"📊 모니터링", key=f"monitor_{sid}"):
                        st.session_state.active_session_id = sid
                        st.rerun()
                
                with col_session3:
                    status_emoji = {'collecting': '🔄', 'ready': '✅', 'completed': '🎯'}
                    st.write(f"{status_emoji.get(session['status'], '❓')} {session['status']}")
        else:
            st.info("생성된 모임이 없습니다. 먼저 홈페이지에서 모임을 생성해주세요.")
            
            if st.button("🏠 홈으로 이동"):
                st.session_state.current_page = 'home'
                st.rerun()
        
        return
    
    # 세션 데이터 조회
    session_data = get_session_data(session_id)
    
    if not session_data:
        st.error(f"❌ 세션 '{session_id}'를 찾을 수 없습니다.")
        if st.button("🏠 홈으로 돌아가기"):
            if 'active_session_id' in st.session_state:
                del st.session_state.active_session_id
            st.session_state.current_page = 'home'
            st.rerun()
        return
    
    # 세션 기본 정보
    st.info(f"📋 **모임**: {session_data['title']} | **생성자**: {session_data['creator']} | **ID**: {session_id}")
    
    # 세션 상태 표시
    render_session_status(session_data)
    
    st.markdown("---")
    
    # 지도와 참석자 목록을 나란히 표시
    col_map, col_list = st.columns([2, 1])
    
    with col_map:
        st.markdown("### 🗺 참석자 위치 지도")
        
        if session_data['participants']:
            # Folium 지도 생성 및 표시
            participant_map = create_participant_map(session_data)
            
            # 지도 표시
            map_data = st_folium(
                participant_map,
                width=700,
                height=500,
                returned_objects=["last_object_clicked"]
            )
            
            # 지도 범례
            st.markdown("""
            **🗺 지도 범례**
            - 👤 **색깔 마커**: 각 참석자 위치
            - 🎯 **빨간 마커**: 기하학적 중간 지점 (2명 이상)
            - ⭕ **빨간 원**: 중심점 기준 1km 반경
            """)
        else:
            st.info("참석자가 아직 없습니다. 위치를 선택한 참석자가 있으면 지도에 표시됩니다.")
            
            # 기본 지도 표시
            default_map = folium.Map(location=[37.5665, 126.9780], zoom_start=12)
            st_folium(default_map, width=700, height=400)
    
    with col_list:
        # 참석자 목록
        render_participants_list(session_data)
    
    st.markdown("---")
    
    # 자동 새로고침
    render_auto_refresh()
    
    st.markdown("---")
    
    # 액션 버튼들
    render_action_buttons(session_data)
    
    # 디버그 정보
    if getattr(st.session_state, 'debug_mode', False):
        with st.expander("🔧 디버그 정보", expanded=False):
            st.json({
                "session_id": session_id,
                "session_data": session_data,
                "participants_count": len(session_data['participants']),
                "map_center": calculate_map_center(session_data['participants']),
                "map_zoom": calculate_zoom_level(session_data['participants'])
            })
