"""
참석자 입력 폼 컴포넌트
- 참석자 정보 입력 폼
- 위치 선택 인터페이스
- 데이터 검증 및 처리
"""

import streamlit as st
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
import uuid
import re


class ParticipantFormValidator:
    """참석자 폼 데이터 검증 클래스"""
    
    @staticmethod
    def validate_name(name: str) -> Tuple[bool, str]:
        """이름 검증"""
        if not name or len(name.strip()) < 1:
            return False, "이름을 입력해주세요."
        
        if len(name.strip()) > 20:
            return False, "이름은 20자 이내로 입력해주세요."
        
        # 특수문자 제한 (한글, 영문, 숫자, 공백만 허용)
        if not re.match(r'^[가-힣a-zA-Z0-9\s]+$', name.strip()):
            return False, "이름에는 한글, 영문, 숫자, 공백만 사용할 수 있습니다."
        
        return True, ""
    
    @staticmethod
    def validate_phone(phone: str) -> Tuple[bool, str]:
        """전화번호 검증"""
        if not phone:
            return True, ""  # 선택사항이므로 빈 값 허용
        
        # 한국 전화번호 패턴 (010-1234-5678, 02-123-4567 등)
        patterns = [
            r'^010-\d{4}-\d{4}$',  # 휴대폰
            r'^01[1-9]-\d{3,4}-\d{4}$',  # 기타 휴대폰
            r'^0\d{1,2}-\d{3,4}-\d{4}$',  # 지역번호
            r'^1588-\d{4}$',  # 대표번호
        ]
        
        if not any(re.match(pattern, phone) for pattern in patterns):
            return False, "올바른 전화번호 형식이 아닙니다. (예: 010-1234-5678)"
        
        return True, ""
    
    @staticmethod
    def validate_coordinates(coordinates: Dict[str, float]) -> Tuple[bool, str]:
        """좌표 검증"""
        if not coordinates or 'lat' not in coordinates or 'lng' not in coordinates:
            return False, "위치 좌표가 필요합니다."
        
        lat, lng = coordinates['lat'], coordinates['lng']
        
        # 대한민국 영역 내 좌표 확인
        if not (33.0 <= lat <= 38.5 and 124.0 <= lng <= 132.0):
            return False, "대한민국 내 위치를 선택해주세요."
        
        return True, ""
    
    @staticmethod
    def validate_participant_data(data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """전체 참석자 데이터 검증"""
        errors = []
        
        # 이름 검증
        name_valid, name_error = ParticipantFormValidator.validate_name(data.get('name', ''))
        if not name_valid:
            errors.append(name_error)
        
        # 전화번호 검증
        phone_valid, phone_error = ParticipantFormValidator.validate_phone(data.get('phone_number', ''))
        if not phone_valid:
            errors.append(phone_error)
        
        # 좌표 검증
        coord_valid, coord_error = ParticipantFormValidator.validate_coordinates(data.get('coordinates', {}))
        if not coord_valid:
            errors.append(coord_error)
        
        return len(errors) == 0, errors


def render_location_selector(
    key: str = "location_selector",
    default_locations: Optional[Dict[str, Dict]] = None
) -> Optional[Dict]:
    """위치 선택기 렌더링"""
    
    # 기본 위치 옵션들
    if default_locations is None:
        default_locations = {
            "서울역": {"lat": 37.5546, "lng": 126.9706, "address": "서울특별시 중구 봉래동2가 서울역"},
            "강남역": {"lat": 37.4979, "lng": 127.0276, "address": "서울특별시 강남구 역삼동 강남역"},
            "홍대입구역": {"lat": 37.5558, "lng": 126.9226, "address": "서울특별시 마포구 서교동 홍대입구역"},
            "건대입구역": {"lat": 37.5401, "lng": 127.0695, "address": "서울특별시 광진구 화양동 건대입구역"},
            "신촌역": {"lat": 37.5556, "lng": 126.9368, "address": "서울특별시 서대문구 신촌동 신촌역"},
            "잠실역": {"lat": 37.5133, "lng": 127.1006, "address": "서울특별시 송파구 잠실동 잠실역"},
            "사용자 위치": {"lat": 0, "lng": 0, "address": "직접 입력"}
        }
    
    st.markdown("## 📍 출발지 선택")
    
    # 위치 선택 방법 탭
    tab1, tab2 = st.tabs(["🗺 주요 지역 선택", "📍 직접 위치 입력"])
    
    selected_location = None
    
    with tab1:
        # 주요 지역 선택
        location_options = list(default_locations.keys())
        if "사용자 위치" in location_options:
            location_options.remove("사용자 위치")
        
        selected_location_name = st.selectbox(
            "주요 지역에서 선택하세요",
            options=location_options,
            help="가장 가까운 지역을 선택하세요",
            key=f"{key}_selectbox"
        )
        
        if selected_location_name:
            selected_location = default_locations[selected_location_name]
            
            # 선택된 위치 정보 표시
            with st.container():
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.info(f"""
                    **선택된 위치**: {selected_location_name}  
                    **주소**: {selected_location['address']}  
                    **좌표**: ({selected_location['lat']:.6f}, {selected_location['lng']:.6f})
                    """)
                
                with col2:
                    if st.button(f"📍 {selected_location_name} 확정", type="primary", key=f"{key}_confirm_preset"):
                        st.session_state[f'{key}_selected_location'] = selected_location
                        st.success(f"📍 {selected_location_name}이(가) 선택되었습니다!")
                        st.rerun()
    
    with tab2:
        # 직접 좌표 입력
        st.markdown("### 🏠 직접 위치 입력")
        
        col_coord1, col_coord2 = st.columns(2)
        
        with col_coord1:
            custom_lat = st.number_input(
                "위도 (Latitude)",
                min_value=33.0,
                max_value=39.0,
                value=37.5665,
                step=0.0001,
                format="%.6f",
                key=f"{key}_lat"
            )
        
        with col_coord2:
            custom_lng = st.number_input(
                "경도 (Longitude)",
                min_value=124.0,
                max_value=132.0,
                value=126.9780,
                step=0.0001,
                format="%.6f",
                key=f"{key}_lng"
            )
        
        custom_address = st.text_input(
            "주소 입력",
            placeholder="예: 서울특별시 중구 태평로1가",
            help="정확한 주소를 입력해주세요",
            key=f"{key}_address"
        )
        
        # 좌표 검증
        coord_valid, coord_error = ParticipantFormValidator.validate_coordinates({
            'lat': custom_lat, 'lng': custom_lng
        })
        
        if not coord_valid:
            st.error(coord_error)
        
        if st.button("📍 사용자 위치 확정", type="primary", key=f"{key}_confirm_custom", disabled=not coord_valid):
            custom_location = {
                "lat": custom_lat,
                "lng": custom_lng,
                "address": custom_address or f"위도: {custom_lat}, 경도: {custom_lng}"
            }
            st.session_state[f'{key}_selected_location'] = custom_location
            st.success("📍 사용자 위치가 설정되었습니다!")
            st.rerun()
    
    # 세션에서 선택된 위치 반환
    return st.session_state.get(f'{key}_selected_location')


def render_participant_input_form(
    selected_location: Optional[Dict] = None,
    key: str = "participant_form",
    show_advanced_options: bool = True
) -> Optional[Dict]:
    """참석자 정보 입력 폼"""
    
    if not selected_location:
        st.info("🗺 먼저 위에서 출발지를 선택해주세요.")
        return None
    
    st.markdown("---")
    st.markdown("## 👤 참석자 정보 입력")
    
    with st.form(f"{key}_form", clear_on_submit=False):
        # 기본 정보
        col1, col2 = st.columns(2)
        
        with col1:
            participant_name = st.text_input(
                "이름 *",
                placeholder="김철수",
                help="다른 참석자들에게 표시될 이름입니다",
                key=f"{key}_name"
            )
            
            phone_number = st.text_input(
                "연락처 (선택)",
                placeholder="010-1234-5678",
                help="긴급 연락용 (선택사항)",
                key=f"{key}_phone"
            )
        
        with col2:
            transport_preference = st.selectbox(
                "선호 교통수단 *",
                options=["대중교통", "자가용", "도보", "택시/카풀"],
                help="이동할 때 주로 사용하는 교통수단",
                key=f"{key}_transport"
            )
            
            special_note = st.text_input(
                "특별 요청사항 (선택)",
                placeholder="예: 휠체어 접근, 주차 필요 등",
                help="고려해야 할 특별한 사항이 있다면 입력하세요",
                key=f"{key}_note"
            )
        
        # 고급 옵션 (선택적)
        if show_advanced_options:
            with st.expander("🔧 고급 옵션", expanded=False):
                col_adv1, col_adv2 = st.columns(2)
                
                with col_adv1:
                    arrival_time = st.time_input(
                        "희망 도착 시간",
                        value=datetime.now().time().replace(hour=19, minute=0, second=0, microsecond=0),
                        help="모임 장소에 도착하고 싶은 시간",
                        key=f"{key}_time"
                    )
                    
                    dietary_restrictions = st.multiselect(
                        "식이 제한사항",
                        options=["채식", "비건", "할랄", "코셔", "글루텐프리", "견과류 알레르기", "해산물 알레르기"],
                        help="음식 관련 제한사항이 있으면 선택하세요",
                        key=f"{key}_dietary"
                    )
                
                with col_adv2:
                    max_travel_time = st.slider(
                        "최대 허용 이동 시간 (분)",
                        min_value=10,
                        max_value=90,
                        value=45,
                        step=5,
                        help="이동할 수 있는 최대 시간",
                        key=f"{key}_max_time"
                    )
                    
                    accessibility_needs = st.multiselect(
                        "접근성 요구사항",
                        options=["휠체어 접근", "엘리베이터", "경사로", "점자 안내", "수어 통역"],
                        help="필요한 접근성 지원사항을 선택하세요",
                        key=f"{key}_accessibility"
                    )
        
        # 선택된 위치 정보 재확인
        st.markdown("### 📍 선택된 출발지")
        location_info_col1, location_info_col2 = st.columns([2, 1])
        
        with location_info_col1:
            st.info(f"""
            **주소**: {selected_location.get('address', '주소 정보 없음')}  
            **좌표**: ({selected_location['lat']:.6f}, {selected_location['lng']:.6f})
            """)
        
        with location_info_col2:
            # 위치 변경 버튼
            if st.form_submit_button("📍 위치 변경", type="secondary"):
                if f'{key.replace("_form", "")}_selected_location' in st.session_state:
                    del st.session_state[f'{key.replace("_form", "")}_selected_location']
                st.rerun()
        
        # 폼 제출
        st.markdown("---")
        submitted = st.form_submit_button(
            "✅ 참석 확정하기",
            type="primary",
            use_container_width=True
        )
        
        if submitted:
            # 참석자 데이터 생성
            participant_data = {
                'name': participant_name.strip() if participant_name else '',
                'coordinates': {
                    'lat': selected_location['lat'],
                    'lng': selected_location['lng']
                },
                'address': selected_location.get('address', ''),
                'transport_preference': transport_preference,
                'phone_number': phone_number.strip() if phone_number else '',
                'special_note': special_note.strip() if special_note else ''
            }
            
            # 고급 옵션 추가
            if show_advanced_options:
                participant_data.update({
                    'arrival_time': arrival_time.strftime('%H:%M') if 'arrival_time' in locals() else None,
                    'dietary_restrictions': dietary_restrictions if 'dietary_restrictions' in locals() else [],
                    'max_travel_time': max_travel_time if 'max_travel_time' in locals() else 45,
                    'accessibility_needs': accessibility_needs if 'accessibility_needs' in locals() else []
                })
            
            # 데이터 검증
            is_valid, errors = ParticipantFormValidator.validate_participant_data(participant_data)
            
            if not is_valid:
                for error in errors:
                    st.error(error)
                return None
            
            return participant_data
    
    return None


def render_participant_preview(participant_data: Dict) -> None:
    """참석자 데이터 미리보기"""
    
    st.markdown("### 👤 참석자 정보 미리보기")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("**기본 정보**")
        st.write(f"**이름**: {participant_data.get('name', 'N/A')}")
        st.write(f"**연락처**: {participant_data.get('phone_number', '미입력')}")
        st.write(f"**교통수단**: {participant_data.get('transport_preference', 'N/A')}")
    
    with col2:
        st.markdown("**위치 정보**")
        st.write(f"**주소**: {participant_data.get('address', 'N/A')}")
        coordinates = participant_data.get('coordinates', {})
        st.write(f"**좌표**: ({coordinates.get('lat', 0):.6f}, {coordinates.get('lng', 0):.6f})")
    
    with col3:
        st.markdown("**기타 정보**")
        st.write(f"**특별사항**: {participant_data.get('special_note', '없음')}")
        
        if participant_data.get('dietary_restrictions'):
            st.write(f"**식이제한**: {', '.join(participant_data['dietary_restrictions'])}")
        
        if participant_data.get('accessibility_needs'):
            st.write(f"**접근성**: {', '.join(participant_data['accessibility_needs'])}")


def render_participant_success_actions(session_data: Dict, participant_data: Dict) -> None:
    """참석 완료 후 액션 버튼들"""
    
    st.markdown("### 🎉 참석이 완료되었습니다!")
    
    col_success1, col_success2, col_success3 = st.columns(3)
    
    with col_success1:
        if st.button("📊 모임 현황 보기", use_container_width=True, type="primary"):
            st.session_state.current_page = 'dashboard'
            st.session_state.active_session_id = session_data['session_id']
            st.rerun()
    
    with col_success2:
        if st.button("🔗 다른 사람 초대", use_container_width=True):
            st.session_state.show_invite_options = True
            st.rerun()
    
    with col_success3:
        if st.button("🏠 홈으로 돌아가기", use_container_width=True):
            st.session_state.current_page = 'home'
            st.rerun()
    
    # 초대 옵션 표시
    if st.session_state.get('show_invite_options', False):
        render_invite_options(session_data)
    
    # 진행 상황 표시
    render_participation_progress(session_data, participant_data)


def render_invite_options(session_data: Dict) -> None:
    """초대 옵션 표시"""
    
    st.markdown("### 📱 다른 사람 초대하기")
    
    share_url = f"https://your-app.streamlit.app/join/{session_data['session_id']}"
    
    col_invite1, col_invite2, col_invite3 = st.columns(3)
    
    with col_invite1:
        st.text_input("공유 링크", share_url, key="invite_url")
        if st.button("📋 복사", key="copy_invite"):
            st.success("링크가 복사되었습니다!")
    
    with col_invite2:
        if st.button("💬 카카오톡 공유", key="kakao_invite"):
            st.info("카카오톡 앱이 열립니다.")
    
    with col_invite3:
        if st.button("❌ 닫기", key="close_invite"):
            st.session_state.show_invite_options = False
            st.rerun()


def render_participation_progress(session_data: Dict, participant_data: Dict) -> None:
    """참여 진행 상황 표시"""
    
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


# 유틸리티 함수들
def validate_participant_data(data: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """참석자 데이터 검증 (외부 접근용)"""
    return ParticipantFormValidator.validate_participant_data(data)


def create_participant_id() -> str:
    """고유한 참석자 ID 생성"""
    return str(uuid.uuid4())[:8].upper()


def format_participant_data(raw_data: Dict, session_id: str) -> Dict:
    """참석자 데이터 포맷팅"""
    
    formatted_data = {
        'id': create_participant_id(),
        'session_id': session_id,
        'joined_at': datetime.now(),
        'device_info': 'web'
    }
    
    # 기본 데이터 병합
    formatted_data.update(raw_data)
    
    return formatted_data


def get_transport_icon(transport_mode: str) -> str:
    """교통수단별 아이콘 반환"""
    icons = {
        '대중교통': '🚇',
        '자가용': '🚗',
        '도보': '🚶',
        '택시/카풀': '🚕'
    }
    return icons.get(transport_mode, '📍')


def estimate_travel_time(distance_km: float, transport_mode: str) -> int:
    """교통수단별 예상 이동 시간 계산 (분)"""
    
    # 평균 속도 (km/h)
    speeds = {
        '도보': 4,
        '자가용': 30,
        '택시/카풀': 25,
        '대중교통': 20
    }
    
    speed = speeds.get(transport_mode, 20)
    return int(distance_km / speed * 60)
