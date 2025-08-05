import streamlit as st
import json
from typing import Dict

def render_share_buttons(share_data: Dict, message_type: str, platforms: list, layout: str, key_prefix: str):
    """공유 버튼 컴포넌트 (임시 구현)"""
    # 현재는 폴백 버튼으로 대체
    render_fallback_share_buttons(share_data, share_data['share_url'])

def render_fallback_share_buttons(session_data: Dict, share_url: str):
    """폴백 공유 버튼들 (컴포넌트 로딩 실패 시)"""
    
    # 공유 버튼들 (첫 번째 줄)
    col_share1, col_share2, col_share3 = st.columns(3)
    
    with col_share1:
        st.markdown("""
        <a href="javascript:void(0)" onclick="copyToClipboard()" style="text-decoration: none;">
            <div style="background: #4CAF50; color: white; padding: 10px; border-radius: 5px; text-align: center;">
                📋 링크 복사
            </div>
        </a>
        """, unsafe_allow_html=True)
    
    with col_share2:
        # 카카오톡 공유 버튼
        kakao_data = {
            "title": session_data['title'],
            "creator": session_data['creator'],
            "shareUrl": share_url,
            "dashboardUrl": f"https://your-app.streamlit.app/dashboard/{session_data['session_id']}"
        }
        
        st.markdown(f"""
        <div onclick="shareToKakaoTalk({json.dumps(kakao_data)})" 
             style="background: #FEE500; color: black; padding: 10px; border-radius: 5px; text-align: center; cursor: pointer; user-select: none;">
            💬 카카오톡 공유
        </div>
        """, unsafe_allow_html=True)
    
    with col_share3:
        # 네이버 밴드 공유
        band_url = f"https://band.us/plugin/share?body={session_data['title']} 모임에 참석해주세요!&route={share_url}"
        st.markdown(f"""
        <a href="{band_url}" target="_blank" style="text-decoration: none;">
            <div style="background: #00C73C; color: white; padding: 10px; border-radius: 5px; text-align: center; cursor: pointer;">
                🎵 네이버 밴드
            </div>
        </a>
        """, unsafe_allow_html=True)


def show_meeting_created_success_new(session_data: Dict):
    """모임 생성 성공 화면 (컴포넌트 적용 버전)"""
    st.success("✅ 모임이 성공적으로 생성되었습니다!")
    
    # 세션 정보 표시
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### 📋 모임 정보")
        
        info_container = st.container()
        with info_container:
            st.markdown(f"""
            **모임 제목**: {session_data['title']}  
            **생성자**: {session_data['creator']}  
            **예상 참석자**: {session_data['expected_count']}명  
            **세션 ID**: `{session_data['session_id']}`  
            **만료 시간**: {session_data['expires_at'].strftime('%Y-%m-%d %H:%M')}
            """)
    
    with col2:
        st.markdown("### 🔗 빠른 액션")
        
        # 대시보드로 이동
        if st.button("📊 모니터링 대시보드", use_container_width=True):
            st.session_state.current_page = 'dashboard'
            st.session_state.active_session_id = session_data['session_id']
            st.rerun()
        
        # 세션 상태 저장
        st.session_state.active_session_id = session_data['session_id']
    
    # 공유 링크 생성  
    st.markdown("""
    ### 📱 참석자 초대
    
    새로운 컴포넌트 기반 공유 시스템을 사용합니다:
    """)
    
    share_url = f"https://your-app.streamlit.app/join/{session_data['session_id']}"
    
    # URL 표시
    st.text_input(
        "공유 링크",
        value=share_url,
        help="이 링크를 참석자들에게 공유하세요"
    )
    
    # 컴포넌트를 사용한 공유 버튼
    share_data = {
        'title': session_data['title'],
        'creator': session_data['creator'], 
        'expected_count': session_data['expected_count'],
        'share_url': share_url
    }
    
    # 컴포넌트 사용
    try:
        render_share_buttons(
            share_data=share_data,
            message_type='meeting_invite',
            platforms=['kakao', 'line', 'band', 'email', 'clipboard'],
            layout='grid',
            key_prefix='meeting_share'
        )
    except Exception as e:
        # 폴백: 기존 방식 사용
        st.warning("컴포넌트 로딩 실패, 기본 버튼을 사용합니다.")
        render_fallback_share_buttons(session_data, share_url)
    
    # 다음 단계 안내
    st.markdown("### 📋 다음 단계")
    
    st.info("""
    1. **위의 공유 링크를 참석자들에게 전송**하세요
    2. 참석자들이 **지도에서 위치를 선택**할 때까지 기다리세요
    3. **모니터링 대시보드**에서 실시간 참석 현황을 확인하세요
    4. 모든 참석자가 위치를 선택하면 **자동으로 장소 추천**이 시작됩니다
    """)

