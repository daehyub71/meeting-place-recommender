"""
추천 결과 페이지 - 카카오맵 통합 버전
"""

import streamlit as st
from typing import Dict, List, Optional
from datetime import datetime

# 카카오맵 컴포넌트 임포트
try:
    from app.components.map.kakao_map_component import kakao_map_component
except ImportError as e:
    st.error(f"카카오맵 컴포넌트 임포트 실패: {e}")
    kakao_map_component = None

# 기존 서비스 임포트
try:
    from config.settings import settings
    from app.services.session_manager import get_session_manager
    from app.services.api_manager import APIManager
except ImportError as e:
    st.warning(f"서비스 모듈 임포트 실패: {e}")
    settings = None

def get_session_data(session_id: str) -> Optional[Dict]:
    """세션 데이터 조회 - 다중 저장소 지원"""
    try:
        # 1순위: SessionManager에서 조회
        manager = get_session_manager()
        session_data = manager.get_session(session_id)
        if session_data:
            return session_data
    except Exception as e:
        st.warning(f"SessionManager 조회 실패: {e}")
    
    try:
        # 2순위: st.session_state.meeting_sessions에서 조회
        sessions = getattr(st.session_state, 'meeting_sessions', {})
        if session_id in sessions:
            return sessions[session_id]
    except Exception as e:
        st.warning(f"세션 상태 조회 실패: {e}")
    
    return None

def render_session_selector():
    """세션 선택 인터페이스"""
    st.warning("⚠️ 추천을 진행할 세션이 선택되지 않았습니다.")
    
    # 사용 가능한 세션 목록 표시
    available_sessions = getattr(st.session_state, 'meeting_sessions', {})
    
    if available_sessions:
        st.markdown("### 📋 사용 가능한 세션 목록")
        
        for sid, session in available_sessions.items():
            with st.container():
                col1, col2, col3 = st.columns([3, 1, 1])
                
                with col1:
                    st.write(f"**{session['title']}** (ID: {sid})")
                    st.write(f"참석자: {len(session['participants'])}/{session['expected_count']}")
                    
                    # 참석자 목록 미리보기
                    if session['participants']:
                        participant_names = [p['name'] for p in session['participants']]
                        st.caption(f"참석자: {', '.join(participant_names[:3])}{'...' if len(participant_names) > 3 else ''}")
                
                with col2:
                    if len(session['participants']) >= 2:
                        if st.button(f"🏆 추천 시작", key=f"start_{sid}", type="primary"):
                            st.session_state.active_session_id = sid
                            st.rerun()
                    else:
                        st.info("참석자 부족")
                
                with col3:
                    if st.button(f"📊 대시보드", key=f"dash_{sid}"):
                        st.session_state.active_session_id = sid
                        st.session_state.current_page = 'dashboard'
                        st.rerun()
                
                st.markdown("---")
    else:
        st.info("💡 생성된 모임이 없습니다.")
        
        # 안내 메시지
        st.markdown("""
        ### 🚀 시작하는 방법
        1. **홈**에서 새 모임 생성
        2. **참석하기**에서 참석자 추가 (최소 2명)
        3. **결과**에서 장소 추천 받기
        """)
    
    if st.button("🏠 홈으로 돌아가기", type="secondary"):
        st.session_state.current_page = 'home'
        st.rerun()

def render_session_info(session_data: Dict, session_id: str):
    """세션 기본 정보 표시"""
    st.markdown("## 📋 모임 정보")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("모임 제목", session_data['title'])
    
    with col2:
        st.metric("참석자 수", f"{len(session_data['participants'])}/{session_data['expected_count']}")
    
    with col3:
        created_time = session_data.get('created_at', '정보 없음')
        if isinstance(created_time, datetime):
            created_time = created_time.strftime('%m/%d %H:%M')
        st.metric("생성 시간", created_time)
    
    with col4:
        st.metric("세션 ID", session_id)

def render_participants_summary(participants: List[Dict]):
    """참석자 요약 정보"""
    with st.expander("👥 참석자 정보", expanded=False):
        for i, participant in enumerate(participants, 1):
            col1, col2 = st.columns([1, 3])
            
            with col1:
                st.write(f"**{i}. {participant['name']}**")
            
            with col2:
                address = participant.get('address', '주소 정보 없음')
                st.write(f"📍 {address}")

def render_kakao_map_results(participants: List[Dict], session_data: Dict):
    """카카오맵 기반 추천 결과"""
    
    # 검색 조건 설정
    conditions = session_data.get('conditions', {})
    
    st.markdown("## 🗺️ 카카오맵 기반 장소 추천")
    
    # 검색 옵션 컨트롤
    col_control1, col_control2, col_control3 = st.columns([2, 2, 1])
    
    with col_control1:
        search_categories = st.multiselect(
            "🍽️ 검색할 음식 종류",
            ["맛집", "한식", "중식", "일식", "양식", "카페", "치킨", "피자", "술집", "고기집", "해산물"],
            default=conditions.get('food_categories', ['맛집']),
            help="여러 종류를 선택하면 더 다양한 추천을 받을 수 있습니다."
        )
    
    with col_control2:
        search_radius = st.selectbox(
            "🎯 검색 반경",
            [500, 1000, 1500, 2000],
            index=1,
            format_func=lambda x: f"{x}m",
            help="중간지점에서 얼마나 멀리까지 검색할지 설정합니다."
        )
    
    with col_control3:
        if st.button("🔄 재검색", type="primary"):
            # 검색 조건 업데이트
            if 'conditions' not in session_data:
                session_data['conditions'] = {}
            session_data['conditions']['food_categories'] = search_categories
            session_data['conditions']['search_radius'] = search_radius
            st.rerun()
    
    # 카카오맵 컴포넌트가 있는 경우
    if kakao_map_component is not None:
        try:
            # 검색 카테고리가 선택된 경우
            if search_categories:
                # 각 카테고리별로 검색 결과 표시
                for category in search_categories:
                    st.markdown(f"### 🔍 {category} 검색 결과")
                    
                    with st.spinner(f"{category} 검색 중..."):
                        kakao_map_component.render_map_with_recommendations(
                            participants=participants,
                            search_query=category
                        )
                    
                    st.markdown("---")
            else:
                # 기본 맛집 검색
                st.markdown("### 🔍 맛집 검색 결과")
                kakao_map_component.render_map_with_recommendations(
                    participants=participants,
                    search_query="맛집"
                )
        
        except Exception as e:
            st.error(f"카카오맵 렌더링 중 오류가 발생했습니다: {e}")
            
            # 디버그 정보 표시
            if getattr(st.session_state, 'debug_mode', False):
                with st.expander("🔧 오류 상세정보"):
                    st.exception(e)
                    st.json({
                        "participants_count": len(participants),
                        "search_categories": search_categories,
                        "error": str(e)
                    })
            
            # 대체 방안 제시
            st.info("""
            💡 **문제 해결 방법:**
            1. 카카오 REST API 키가 설정되어 있는지 확인
            2. 네트워크 연결 상태 확인
            3. 페이지 새로고침 후 다시 시도
            """)
    
    else:
        st.error("❌ 카카오맵 컴포넌트를 로드할 수 없습니다.")
        st.info("관리자에게 문의하거나 설정을 확인해주세요.")

def render_additional_options(session_data: Dict):
    """추가 옵션 및 액션 버튼들"""
    st.markdown("## 🎯 다음 단계")
    
    col_action1, col_action2, col_action3, col_action4 = st.columns(4)
    
    with col_action1:
        if st.button("📤 결과 공유하기", type="primary", use_container_width=True):
            st.session_state.show_share_modal = True
            st.balloons()
            st.success("🎉 공유 기능은 아직 개발 중입니다!")
    
    with col_action2:
        if st.button("⚙️ 조건 변경", use_container_width=True):
            st.session_state.show_condition_editor = True
            st.info("💡 위의 검색 옵션을 변경하고 '재검색' 버튼을 클릭하세요!")
    
    with col_action3:
        if st.button("📊 대시보드", use_container_width=True):
            st.session_state.current_page = 'dashboard'
            st.rerun()
    
    with col_action4:
        if st.button("🏠 홈으로", use_container_width=True):
            st.session_state.current_page = 'home'
            st.rerun()

def render_usage_tips():
    """사용법 및 팁"""
    with st.expander("💡 사용법 및 팁", expanded=False):
        col_tip1, col_tip2 = st.columns(2)
        
        with col_tip1:
            st.markdown("""
            ### 🗺️ 지도 사용법
            - **마커 클릭**: 장소 상세 정보 확인
            - **번호**: 추천 순위 (1번이 최고 추천)
            - **색상**:
              - 🔴 빨간색: 중간지점
              - 🔵 파란색: 참석자 위치
              - 🟢 초록색: 추천 맛집
            """)
        
        with col_tip2:
            st.markdown("""
            ### 🔍 검색 팁
            - **다양한 카테고리**: 여러 종류 선택으로 더 많은 옵션
            - **검색 반경**: 거리를 늘리면 더 많은 결과
            - **재검색**: 조건 변경 후 새로운 결과 확인
            - **평점 확인**: 별점과 리뷰 수 참고
            """)

def render():
    """추천 결과 페이지 메인 렌더링"""
    st.markdown("# 🏆 모임 장소 추천 결과")
    
    # 활성 세션 확인
    session_id = getattr(st.session_state, 'active_session_id', None)
    
    # 디버그 정보 (디버그 모드일 때만)
    if getattr(st.session_state, 'debug_mode', False):
        st.info(f"🔍 디버그: 활성 세션 ID = {session_id}")
        available_sessions = getattr(st.session_state, 'meeting_sessions', {})
        st.info(f"🔍 디버그: 사용 가능한 세션들 = {list(available_sessions.keys())}")
    
    # 세션이 선택되지 않은 경우
    if not session_id:
        render_session_selector()
        return
    
    # 세션 데이터 조회
    session_data = get_session_data(session_id)
    
    if not session_data:
        st.error(f"❌ 세션 '{session_id}'를 찾을 수 없습니다.")
        
        # 추가 디버그 정보
        with st.expander("🔍 디버그 정보"):
            st.write(f"- 검색한 세션 ID: {session_id}")
            available_sessions = getattr(st.session_state, 'meeting_sessions', {})
            st.write(f"- 사용 가능한 세션: {list(available_sessions.keys())}")
        
        if st.button("🔄 세션 목록으로 돌아가기"):
            if 'active_session_id' in st.session_state:
                del st.session_state.active_session_id
            st.rerun()
        return
    
    participants = session_data.get('participants', [])
    
    # 참석자 수 확인
    if len(participants) < 2:
        st.warning("⚠️ 장소 추천을 위해 최소 2명의 참석자가 필요합니다.")
        
        st.info(f"현재 참석자: {len(participants)}명 (필요: 최소 2명)")
        
        # 현재 참석자 표시
        if participants:
            st.markdown("### 👥 현재 참석자")
            for participant in participants:
                st.write(f"• {participant['name']} - {participant.get('address', '위치 정보 없음')}")
        
        col_action1, col_action2 = st.columns(2)
        
        with col_action1:
            if st.button("📊 대시보드로 (참석자 추가)", type="primary"):
                st.session_state.current_page = 'dashboard'
                st.rerun()
        
        with col_action2:
            if st.button("👥 참석하기 페이지로"):
                st.session_state.current_page = 'join'
                st.rerun()
        
        return
    
    # 세션 정보 표시
    render_session_info(session_data, session_id)
    
    # 참석자 요약
    render_participants_summary(participants)
    
    st.markdown("---")
    
    # 카카오맵 기반 추천 결과
    render_kakao_map_results(participants, session_data)
    
    st.markdown("---")
    
    # 추가 옵션
    render_additional_options(session_data)
    
    # 사용법 팁
    render_usage_tips()
    
    # 디버그 정보 (디버그 모드)
    if getattr(st.session_state, 'debug_mode', False):
        with st.expander("🔧 디버그 정보", expanded=False):
            st.json({
                "session_id": session_id,
                "session_data_keys": list(session_data.keys()) if session_data else None,
                "participants_count": len(participants),
                "conditions": session_data.get('conditions', {}),
                "kakao_component_available": kakao_map_component is not None,
                "session_state_keys": list(st.session_state.keys())
            })

if __name__ == "__main__":
    # 테스트용 실행
    render()
