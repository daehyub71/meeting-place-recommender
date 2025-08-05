"""
참석자 위치 선택 페이지 (간단 버전)
- 기본 기능 테스트용
- 네이버 지도 없이도 작동
"""

import streamlit as st
from datetime import datetime
from typing import Dict, Optional
import uuid

# 컴포넌트 임포트
try:
    from app.components.participant_form import (
        render_location_selector,
        render_participant_input_form,
        render_participant_success_actions,
        validate_participant_data
    )
except ImportError:
    # 폴백 함수들
    def render_location_selector(*args, **kwargs):
        return None
    def render_participant_input_form(*args, **kwargs):
        return None
    def render_participant_success_actions(*args, **kwargs):
        pass
    def validate_participant_data(*args, **kwargs):
        return True, []

def get_session_data(session_id: str) -> Optional[Dict]:
    """세션 데이터 조회"""
    sessions = getattr(st.session_state, 'meeting_sessions', {})
    return sessions.get(session_id)

def save_participant_to_session(session_id: str, participant_data: Dict) -> bool:
    """참석자 데이터를 세션에 저장"""
    try:
        if not hasattr(st.session_state, 'meeting_sessions'):
            st.session_state.meeting_sessions = {}
        
        session = st.session_state.meeting_sessions.get(session_id)
        if not session:
            return False
        
        # 기존 참석자 중복 확인 (이름 기준)
        existing_participant = None
        for i, p in enumerate(session['participants']):
            if p['name'].lower() == participant_data['name'].lower():
                existing_participant = i
                break
        
        # 참석자 데이터에 ID와 가입 시간 추가
        participant_data['id'] = str(uuid.uuid4())[:8]
        participant_data['joined_at'] = datetime.now()
        participant_data['device_info'] = 'web'
        
        if existing_participant is not None:
            # 기존 참석자 정보 업데이트
            session['participants'][existing_participant] = participant_data
            st.success(f"✅ {participant_data['name']}님의 위치 정보가 업데이트되었습니다!")
        else:
            # 새 참석자 추가
            session['participants'].append(participant_data)
            st.success(f"✅ {participant_data['name']}님이 모임에 참석하셨습니다!")
        
        # 세션 상태 업데이트
        current_count = len(session['participants'])
        if current_count >= session['expected_count']:
            session['status'] = 'ready'
        
        return True
        
    except Exception as e:
        st.error(f"참석자 정보 저장 실패: {e}")
        return False

def render_simple_location_selector():
    """간단한 위치 선택기"""
    st.markdown("## 📍 출발지 선택")
    
    # 주요 지역 선택 옵션
    location_options = {
        "서울역": {"lat": 37.5546, "lng": 126.9706, "address": "서울특별시 중구 봉래동2가 서울역"},
        "강남역": {"lat": 37.4979, "lng": 127.0276, "address": "서울특별시 강남구 역삼동 강남역"},
        "홍대입구역": {"lat": 37.5558, "lng": 126.9226, "address": "서울특별시 마포구 서교동 홍대입구역"},
        "건대입구역": {"lat": 37.5401, "lng": 127.0695, "address": "서울특별시 광진구 화양동 건대입구역"},
        "신촌역": {"lat": 37.5556, "lng": 126.9368, "address": "서울특별시 서대문구 신촌동 신촌역"},
        "잠실역": {"lat": 37.5133, "lng": 127.1006, "address": "서울특별시 송파구 잠실동 잠실역"},
        "사직장": {"lat": 37.5715, "lng": 126.9685, "address": "서울특별시 종로구 사직동"},
        "가용자 위치": {"lat": 0, "lng": 0, "address": "직접 입력"}
    }
    
    selected_location_name = st.selectbox(
        "주요 지역에서 선택하거나 직접 입력하세요",
        options=list(location_options.keys()),
        help="가장 가까운 지역을 선택하세요"
    )
    
    if selected_location_name == "사용자 위치":
        st.markdown("### 🏠 직접 위치 입력")
        
        col1, col2 = st.columns(2)
        with col1:
            custom_lat = st.number_input(
                "위도 (Latitude)",
                min_value=33.0,
                max_value=39.0,
                value=37.5665,
                step=0.0001,
                format="%.6f"
            )
        
        with col2:
            custom_lng = st.number_input(
                "경도 (Longitude)", 
                min_value=124.0,
                max_value=132.0,
                value=126.9780,
                step=0.0001,
                format="%.6f"
            )
        
        custom_address = st.text_input(
            "주소 입력",
            placeholder="예: 서울특별시 중구 태평로1가",
            help="정확한 주소를 입력해주세요"
        )
        
        if st.button("📍 사용자 위치 설정", type="primary"):
            selected_location = {
                "lat": custom_lat,
                "lng": custom_lng, 
                "address": custom_address or f"위도: {custom_lat}, 경도: {custom_lng}"
            }
            st.session_state.selected_location = selected_location
            st.success("📍 사용자 위치가 설정되었습니다!")
            st.rerun()
    
    else:
        # 미리 정의된 위치 사용
        selected_location = location_options[selected_location_name]
        
        st.info(f"""
        **선택된 위치**: {selected_location_name}  
        **주소**: {selected_location['address']}  
        **좌표**: ({selected_location['lat']:.6f}, {selected_location['lng']:.6f})
        """)
        
        if st.button(f"📍 {selected_location_name} 선택", type="primary"):
            st.session_state.selected_location = selected_location
            st.success(f"📍 {selected_location_name}이(가) 선택되었습니다!")
            st.rerun()
    
    return getattr(st.session_state, 'selected_location', None)

def render_participant_form(session_data: Dict, selected_location: Dict = None):
    """참석자 정보 입력 폼"""
    if not selected_location:
        st.info("🗺 먼저 위에서 출발지를 선택해주세요.")
        return
    
    st.markdown("---")
    st.markdown("## 👤 참석자 정보 입력")
    
    with st.form("participant_form", clear_on_submit=False):
        col1, col2 = st.columns(2)
        
        with col1:
            participant_name = st.text_input(
                "이름 *",
                placeholder="김철수",
                help="다른 참석자들에게 표시될 이름입니다"
            )
            
            phone_number = st.text_input(
                "연락처 (선택)",
                placeholder="010-1234-5678",
                help="긴급 연락용"
            )
        
        with col2:
            transport_preference = st.selectbox(
                "선호 교통수단 *",
                ["대중교통", "자가용", "도보", "택시/카풀"],
                help="이동할 때 주로 사용하는 교통수단"
            )
            
            special_note = st.text_input(
                "특별 요청사항 (선택)",
                placeholder="예: 휠체어 접근, 주차 필요 등",
                help="고려해야 할 특별한 사항이 있다면 입력하세요"
            )
        
        # 선택된 위치 정보 재확인
        st.markdown("### 📍 선택된 출발지")
        st.info(f"""
        **주소**: {selected_location.get('address', '주소 정보 없음')}  
        **좌표**: ({selected_location['lat']:.6f}, {selected_location['lng']:.6f})
        """)
        
        # 폼 제출
        st.markdown("---")
        submitted = st.form_submit_button(
            "✅ 참석 확정하기",
            type="primary",
            use_container_width=True
        )
        
        if submitted:
            # 입력 검증
            if not participant_name or len(participant_name.strip()) < 1:
                st.error("이름을 입력해주세요.")
                return
            
            if len(participant_name.strip()) > 20:
                st.error("이름은 20자 이내로 입력해주세요.")
                return
            
            # 참석자 데이터 생성
            participant_data = {
                'name': participant_name.strip(),
                'coordinates': {
                    'lat': selected_location['lat'],
                    'lng': selected_location['lng']
                },
                'address': selected_location.get('address', ''),
                'transport_preference': transport_preference,
                'phone_number': phone_number.strip() if phone_number else '',
                'special_note': special_note.strip() if special_note else ''
            }
            
            # 세션에 저장
            if save_participant_to_session(session_data['session_id'], participant_data):
                st.balloons()
                
                # 성공 후 옵션들
                st.markdown("### 🎉 참석이 완료되었습니다!")
                
                col_success1, col_success2 = st.columns(2)
                
                with col_success1:
                    if st.button("📊 모임 현황 보기", use_container_width=True):
                        st.session_state.current_page = 'dashboard'
                        st.session_state.active_session_id = session_data['session_id']
                        st.rerun()
                
                with col_success2:
                    if st.button("🏠 홈으로 돌아가기", use_container_width=True):
                        st.session_state.current_page = 'home'
                        st.rerun()
                
                # 진행 상황 표시
                current_count = len(session_data['participants']) + 1
                progress = min(current_count / session_data['expected_count'], 1.0)
                
                st.markdown("### 📈 모임 진행 상황")
                st.progress(progress)
                st.info(f"""
                **현재 참석자**: {current_count}명 / {session_data['expected_count']}명  
                **진행률**: {progress*100:.0f}%
                
                {'🎯 모든 참석자가 위치를 선택하면 자동으로 장소 추천이 시작됩니다!' if progress >= 1.0 else '⏳ 다른 참석자들의 위치 선택을 기다리고 있습니다.'}
                """)

def render_participation_progress_component(session_data: Dict) -> None:
    """참여 진행 상황 컴포넌트"""
    
    st.markdown("### 📈 모임 진행 상황")
    
    participants = session_data.get('participants', [])
    current_count = len(participants) + 1  # 방금 참석한 사용자 포함
    expected_count = session_data.get('expected_count', 0)
    progress = min(current_count / expected_count, 1.0) if expected_count > 0 else 0
    
    # 진행률 바
    st.progress(progress)
    
    # 상태 정보
    col_prog1, col_prog2, col_prog3 = st.columns(3)
    
    with col_prog1:
        st.metric("현재 참석자", f"{current_count}명")
    
    with col_prog2:
        st.metric("전체 참석자", f"{expected_count}명")
    
    with col_prog3:
        st.metric("진행률", f"{progress*100:.0f}%")
    
    # 상태 메시지
    if progress >= 1.0:
        st.success("🎯 모든 참석자가 위치를 선택하면 자동으로 장소 추천이 시작됩니다!")
    else:
        remaining = expected_count - current_count
        st.info(f"⏳ {remaining}명이 더 위치를 선택해야 합니다.")


def render_session_info(session_data: Dict):
    """모임 정보 표시"""
    with st.expander("📋 모임 정보", expanded=True):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("모임 제목", session_data['title'])
            st.metric("생성자", session_data['creator'])
        
        with col2:
            current_participants = len(session_data['participants'])
            st.metric("참석자", f"{current_participants}/{session_data['expected_count']}")
            
            progress = current_participants / session_data['expected_count']
            st.metric("진행률", f"{progress*100:.0f}%")
        
        with col3:
            # 만료 시간
            expires_at = session_data['expires_at']
            time_left = expires_at - datetime.now()
            hours_left = max(0, int(time_left.total_seconds() // 3600))
            
            st.metric("남은 시간", f"{hours_left}시간")
            
            status_colors = {
                'collecting': '🔄',
                'ready': '✅', 
                'completed': '🎯'
            }
            status_texts = {
                'collecting': '수집 중',
                'ready': '준비 완료',
                'completed': '완료'
            }
            
            st.metric("상태", f"{status_colors.get(session_data['status'], '❓')} {status_texts.get(session_data['status'], '알 수 없음')}")

def render():
    """참석자 위치 선택 페이지 메인 렌더링"""
    st.markdown("# 📍 참석자 위치 선택")
    
    # 디버그 정보
    st.info("🚀 **테스트 버전**: 기본 기능 테스트용 간단한 버전입니다.")
    
    # URL에서 세션 ID 가져오기
    session_id = getattr(st.session_state, 'join_session_id', None)
    
    # 직접 세션 ID 입력
    if not session_id:
        st.markdown("## 🔗 모임 참여")
        
        col1, col2 = st.columns([3, 1])
        with col1:
            input_session_id = st.text_input(
                "세션 ID를 입력하세요",
                placeholder="8자리 세션 ID",
                help="모임 생성자가 공유한 세션 ID를 입력하세요"
            )
        
        with col2:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("참여하기", type="primary", use_container_width=True):
                if input_session_id:
                    st.session_state.join_session_id = input_session_id.strip().upper()
                    st.rerun()
                else:
                    st.error("세션 ID를 입력해주세요.")
        
        st.info("💡 먼저 홈페이지에서 모임을 생성하여 세션 ID를 얻으세요.")
        
        # 빠른 테스트용 버튼
        st.markdown("### 🧪 빠른 테스트")
        if st.button("🚀 테스트 세션 생성 및 참여", type="secondary"):
            # 테스트용 세션 자동 생성
            test_session_id = "TEST1234"
            test_session = {
                'session_id': test_session_id,
                'title': '테스트 모임',
                'creator': '테스트 생성자',
                'expected_count': 3,
                'created_at': datetime.now(),
                'expires_at': datetime.now().replace(hour=23, minute=59),
                'status': 'collecting',
                'participants': []
            }
            
            if not hasattr(st.session_state, 'meeting_sessions'):
                st.session_state.meeting_sessions = {}
            
            st.session_state.meeting_sessions[test_session_id] = test_session
            st.session_state.join_session_id = test_session_id
            
            st.success("✅ 테스트 세션이 생성되고 참여되었습니다!")
            st.rerun()
        
        return
    
    # 세션 데이터 확인
    session_data = get_session_data(session_id)
    
    if not session_data:
        st.error("❌ 존재하지 않는 모임입니다.")
        if st.button("🏠 홈으로 돌아가기"):
            if 'join_session_id' in st.session_state:
                del st.session_state.join_session_id
            st.session_state.current_page = 'home'
            st.rerun()
        return
    
    # 세션 만료 확인
    if datetime.now() > session_data['expires_at']:
        st.error("⏰ 만료된 모임입니다.")
        if st.button("🏠 홈으로 돌아가기"):
            if 'join_session_id' in st.session_state:
                del st.session_state.join_session_id
            st.session_state.current_page = 'home'
            st.rerun()
        return
    
    # 모임 정보 표시
    render_session_info(session_data)
    
    st.markdown("---")
    
    # 컴포넌트 기반 위치 선택기
    st.markdown("🎆 **컴포넌트 버전**: 새로운 컴포넌트 기반 위치 선택기를 사용합니다.")
    
    try:
        # 컴포넌트 사용
        selected_location = render_location_selector(key="join_location")
        
        if selected_location:
            # 참석자 정보 입력 컴포넌트
            participant_data = render_participant_input_form(
                selected_location=selected_location,
                key="join_participant",
                show_advanced_options=False
            )
            
            if participant_data:
                # 참석자 데이터 저장
                success = save_participant_to_session(session_id, participant_data)
                
                if success:
                    # 성공 액션 컴포넌트
                    render_participant_success_actions(session_data, participant_data)
                    
                    # 진행 상황 표시
                    render_participation_progress_component(session_data)
    
    except Exception as e:
        # 폴백: 기존 방식 사용
        st.warning(f"컴포넌트 로딩 실패: {e}. 기본 버전을 사용합니다.")
        
        # 기존 내장 함수 사용
        selected_location = render_simple_location_selector()
        render_participant_form(session_data, selected_location)
    
    # 디버그 정보
    with st.expander("🔧 디버그 정보", expanded=False):
        st.json({
            "session_id": session_id,
            "session_data": session_data,
            "selected_location": selected_location,
            "session_state_keys": list(st.session_state.keys())
        })
