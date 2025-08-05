"""
홈페이지 - 모임 생성 및 참여
- 새로운 모임 생성 인터페이스
- 기존 모임 참여 기능
- 사용자 친화적 UI/UX
"""

import streamlit as st
import uuid
import secrets
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional

# 컴포넌트 헬퍼 라이브러리
try:
    from app.components.share_buttons import render_share_buttons, quick_share_meeting
    from app.pages.home_component_helpers import show_meeting_created_success_new, render_fallback_share_buttons
except ImportError:
    # 폴백 함수
    def render_share_buttons(*args, **kwargs):
        pass
    def quick_share_meeting(*args, **kwargs):
        pass
    def show_meeting_created_success_new(*args, **kwargs):
        pass
    def render_fallback_share_buttons(*args, **kwargs):
        pass

# 설정 및 서비스 임포트 (try-except로 안전하게)
try:
    from config.settings import settings
except ImportError:
    # 폴백 설정
    class FallbackSettings:
        min_participants = 2
        max_participants = 10
        food_categories = ["한식", "중식", "일식", "양식", "카페", "술집"]
        debug = True
    settings = FallbackSettings()

def create_session_id() -> str:
    """세션 ID 생성 (8자리)"""
    return str(uuid.uuid4())[:8].upper()

def create_test_sessions() -> List[Dict]:
    """테스트용 샘플 세션들 생성"""
    test_sessions = []
    
    sample_meetings = [
        {
            "title": "회사 회식 (테스트)",
            "creator": "김팀장",
            "expected_count": 4,
            "food_categories": ["한식", "일식"],
            "memo": "테스트용 회사 회식 모임입니다.",
            "participants": [
                {
                    "id": "p001",
                    "name": "김철수",
                    "coordinates": {"lat": 37.5665, "lng": 126.9780},
                    "address": "서울특별시 중구 명동",
                    "joined_at": datetime.now()
                },
                {
                    "id": "p002",
                    "name": "이영희",
                    "coordinates": {"lat": 37.5172, "lng": 127.0473},
                    "address": "서울특별시 강남구 역삼동",
                    "joined_at": datetime.now()
                }
            ]
        },
        {
            "title": "동창 모임 (테스트)",
            "creator": "박민수",
            "expected_count": 5,
            "food_categories": ["한식", "술집"],
            "memo": "대학 동창들과의 즐거운 시간!",
            "participants": []
        },
        {
            "title": "생일 파티 (테스트)",
            "creator": "최지영",
            "expected_count": 6,
            "food_categories": ["양식", "카페"],
            "memo": "생일 축하 모임입니다 🎂",
            "participants": []
        }
    ]
    
    for meeting_info in sample_meetings:
        session_id = create_session_id()
        
        session_data = {
            "session_id": session_id,
            "title": meeting_info["title"],
            "creator": meeting_info["creator"],
            "expected_count": meeting_info["expected_count"],
            "created_at": datetime.now(),
            "expires_at": datetime.now() + timedelta(hours=24),
            "status": "collecting",
            "participants": meeting_info.get("participants", []),
            "conditions": {
                "budget_range": [15000, 40000],
                "food_categories": meeting_info["food_categories"],
                "meeting_time": "저녁 (17:00-21:00)",
                "transport_mode": "대중교통",
                "special_requirements": ["단체석"],
                "memo": meeting_info["memo"]
            },
            "share_urls": {
                "join": f"/join/{session_id}",
                "dashboard": f"/dashboard/{session_id}"
            }
        }
        
        test_sessions.append(session_data)
    
    return test_sessions

def save_test_sessions() -> List[str]:
    """테스트 세션들을 앱에 저장하고 세션 ID 목록 반환"""
    # 기존 세션이 없으면 초기화
    if 'meeting_sessions' not in st.session_state:
        st.session_state.meeting_sessions = {}
    
    # 테스트 세션들 생성
    test_sessions = create_test_sessions()
    session_ids = []
    
    # 세션 상태에 저장
    for session in test_sessions:
        st.session_state.meeting_sessions[session['session_id']] = session
        session_ids.append(session['session_id'])
    
    return session_ids

def save_session_data(session_data: Dict) -> bool:
    """세션 데이터 저장 (현재는 st.session_state 사용)"""
    try:
        st.session_state.meeting_sessions = getattr(st.session_state, 'meeting_sessions', {})
        st.session_state.meeting_sessions[session_data['session_id']] = session_data
        return True
    except Exception as e:
        st.error(f"세션 저장 실패: {e}")
        return False

def get_session_data(session_id: str) -> Optional[Dict]:
    """세션 데이터 조회"""
    sessions = getattr(st.session_state, 'meeting_sessions', {})
    return sessions.get(session_id)

def render_meeting_creation_form():
    """모임 생성 폼 렌더링"""
    st.markdown("## 🎯 새로운 모임 만들기")
    
    with st.form("create_meeting_form", clear_on_submit=False):
        # 기본 정보 입력
        st.markdown("### 📝 기본 정보")
        col1, col2 = st.columns(2)
        
        with col1:
            title = st.text_input(
                "모임 제목 *",
                placeholder="예: 회사 회식, 동창 모임, 생일파티",
                help="모임의 목적이나 특성을 잘 표현하는 제목을 입력하세요"
            )
            
            creator = st.text_input(
                "생성자 이름 *",
                placeholder="귀하의 이름",
                help="참석자들에게 표시될 생성자 이름입니다"
            )
            
        with col2:
            expected_count = st.number_input(
                "예상 참석자 수 *",
                min_value=settings.min_participants,
                max_value=settings.max_participants,
                value=4,
                help=f"{settings.min_participants}명부터 {settings.max_participants}명까지 설정 가능합니다"
            )
            
            meeting_date = st.date_input(
                "모임 예정일",
                value=datetime.now().date(),
                min_value=datetime.now().date(),
                help="모임 날짜를 선택하세요 (선택사항)"
            )
        
        # 모임 조건 설정
        st.markdown("### ⚙️ 모임 조건 (선택사항)")
        
        # 예산 설정
        col3, col4 = st.columns(2)
        with col3:
            budget_range = st.slider(
                "1인당 예산 범위 (원)",
                min_value=5000,
                max_value=200000,
                value=(20000, 50000),  # 기본값 직접 설정
                step=5000,
                format="%d원",
                help="모임 장소 추천 시 고려할 예산 범위입니다"
            )
            
            transport_mode = st.selectbox(
                "주요 교통수단",
                ["대중교통", "자가용", "도보", "혼합"],
                help="참석자들이 주로 이용할 교통수단입니다"
            )
            
        with col4:
            food_categories = st.multiselect(
                "선호 음식 카테고리",
                options=settings.food_categories,
                default=["한식"],
                help="선호하는 음식 종류를 선택하세요 (여러 개 선택 가능)"
            )
            
            meeting_time = st.selectbox(
                "모임 시간대",
                ["점심 (11:00-15:00)", "저녁 (17:00-21:00)", "늦은시간 (21:00-24:00)", "시간 미정"],
                index=1,
                help="모임 시간대에 따라 추천 장소가 달라질 수 있습니다"
            )
        
        # 특별 요구사항
        special_requirements = st.multiselect(
            "특별 요구사항",
            ["단체석", "예약 가능", "주차장", "무선 와이파이", "금연석", "애완동물 동반", "장애인 접근", "24시간 운영"],
            help="필요한 특별 조건들을 선택하세요"
        )
        
        # 추가 메모
        memo = st.text_area(
            "추가 메모",
            placeholder="참석자들에게 전달할 메시지나 특별한 요청사항을 입력하세요",
            height=100
        )
        
        # 폼 제출
        st.markdown("---")
        submitted = st.form_submit_button(
            "🚀 모임 생성하기",
            type="primary",
            use_container_width=True
        )
        
        if submitted:
            # 입력 값 검증
            errors = validate_meeting_form(title, creator, expected_count)
            
            if errors:
                for error in errors:
                    st.error(error)
            else:
                # 모임 세션 생성
                session_data = create_meeting_session(
                    title=title,
                    creator=creator,
                    expected_count=expected_count,
                    meeting_date=meeting_date,
                    budget_range=budget_range,
                    food_categories=food_categories,
                    meeting_time=meeting_time,
                    transport_mode=transport_mode,
                    special_requirements=special_requirements,
                    memo=memo
                )
                
                if save_session_data(session_data):
                    # 성공 메시지를 세션 상태에 저장
                    st.session_state.meeting_created = True
                    st.session_state.created_session_data = session_data
                    st.rerun()
                else:
                    st.error("모임 생성 중 오류가 발생했습니다. 다시 시도해주세요.")

def validate_meeting_form(title: str, creator: str, expected_count: int) -> List[str]:
    """폼 입력값 검증"""
    errors = []
    
    if not title or len(title.strip()) < 2:
        errors.append("모임 제목을 2글자 이상 입력해주세요.")
    
    if not creator or len(creator.strip()) < 1:
        errors.append("생성자 이름을 입력해주세요.")
    
    if expected_count < settings.min_participants:
        errors.append(f"참석자 수는 최소 {settings.min_participants}명 이상이어야 합니다.")
    
    if expected_count > settings.max_participants:
        errors.append(f"참석자 수는 최대 {settings.max_participants}명까지 가능합니다.")
    
    return errors

def create_meeting_session(title: str, creator: str, expected_count: int, **kwargs) -> Dict:
    """모임 세션 데이터 생성"""
    session_id = create_session_id()
    
    session_data = {
        "session_id": session_id,
        "title": title,
        "creator": creator,
        "expected_count": expected_count,
        "created_at": datetime.now(),
        "expires_at": datetime.now() + timedelta(hours=24),
        "status": "collecting",  # collecting, ready, completed
        "participants": [],
        "conditions": {
            "meeting_date": kwargs.get('meeting_date'),
            "budget_range": kwargs.get('budget_range'),
            "food_categories": kwargs.get('food_categories', []),
            "meeting_time": kwargs.get('meeting_time'),
            "transport_mode": kwargs.get('transport_mode'),
            "special_requirements": kwargs.get('special_requirements', []),
            "memo": kwargs.get('memo', '')
        },
        "share_urls": {
            "join": f"/join/{session_id}",
            "dashboard": f"/dashboard/{session_id}"
        }
    }
    
    return session_data

def show_meeting_created_success(session_data: Dict):
    """모임 생성 성공 화면"""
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
    st.markdown("### 📱 참석자 초대")
    
    share_url = f"http://localhost:8501/join/{session_data['session_id']}"
    
    # URL 표시
    st.text_input(
        "공유 링크",
        value=share_url,
        help="이 링크를 참석자들에게 공유하세요"
    )
    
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
        
        st.markdown("""
        <div style="background: #FEE500; color: black; padding: 10px; border-radius: 5px; text-align: center; cursor: pointer; user-select: none;">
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
    
    # 공유 버튼들 (두 번째 줄)
    col_share4, col_share5, col_share6 = st.columns(3)
    
    with col_share4:
        # 라인 공유
        line_url = f"https://social-plugins.line.me/lineit/share?url={share_url}&text={session_data['title']} 모임에 참석해주세요!"
        st.markdown(f"""
        <a href="{line_url}" target="_blank" style="text-decoration: none;">
            <div style="background: #00B900; color: white; padding: 10px; border-radius: 5px; text-align: center; cursor: pointer;">
                💬 라인 공유
            </div>
        </a>
        """, unsafe_allow_html=True)
    
    with col_share5:
        # 이메일 공유
        email_subject = f"{session_data['title']} 모임 초대"
        email_body = f"{session_data['creator']}님이 생성한 모임에 참석해주세요!\n\n모임 정보:\n- 제목: {session_data['title']}\n- 예상 참석자: {session_data['expected_count']}명\n\n참석 링크: {share_url}"
        email_url = f"mailto:?subject={email_subject}&body={email_body}"
        st.markdown(f"""
        <a href="{email_url}" style="text-decoration: none;">
            <div style="background: #1DA1F2; color: white; padding: 10px; border-radius: 5px; text-align: center; cursor: pointer;">
                📧 이메일 공유
            </div>
        </a>
        """, unsafe_allow_html=True)
    
    with col_share6:
        # URL 직접 공유 (다른 앱용)
        st.markdown(f"""
        <div onclick="copyToClipboard()" style="background: #6C757D; color: white; padding: 10px; border-radius: 5px; text-align: center; cursor: pointer;">
            📎 URL 복사
        </div>
        """, unsafe_allow_html=True)
    
    # 다음 단계 안내
    st.markdown("### 📋 다음 단계")
    
    st.info("""
    1. **위의 공유 링크를 참석자들에게 전송**하세요
    2. 참석자들이 **지도에서 위치를 선택**할 때까지 기다리세요
    3. **모니터링 대시보드**에서 실시간 참석 현황을 확인하세요
    4. 모든 참석자가 위치를 선택하면 **자동으로 장소 추천**이 시작됩니다
    """)

def render_join_existing_meeting():
    """기존 모임 참여 인터페이스"""
    st.markdown("## 🔗 기존 모임에 참여하기")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        session_id_input = st.text_input(
            "세션 ID 입력",
            placeholder="8자리 세션 ID를 입력하세요 (예: ABC12345)",
            help="모임 생성자가 공유한 세션 ID를 입력하세요",
            max_chars=8
        )
        
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)  # 여백
        join_button = st.button("🚀 참여하기", type="primary", use_container_width=True)
    
    if join_button and session_id_input:
        session_id = session_id_input.strip().upper()
        
        # 세션 존재 확인
        session_data = get_session_data(session_id)
        
        if session_data:
            # 세션 만료 확인
            if datetime.now() > session_data['expires_at']:
                st.error("⏰ 만료된 세션입니다. 모임 생성자에게 새로운 링크를 요청하세요.")
            else:
                st.success(f"✅ '{session_data['title']}' 모임을 찾았습니다!")
                
                # 모임 정보 표시
                with st.expander("📋 모임 정보", expanded=True):
                    col_info1, col_info2 = st.columns(2)
                    
                    with col_info1:
                        st.write(f"**제목**: {session_data['title']}")
                        st.write(f"**생성자**: {session_data['creator']}")
                        st.write(f"**예상 참석자**: {session_data['expected_count']}명")
                    
                    with col_info2:
                        current_participants = len(session_data['participants'])
                        st.write(f"**현재 참석**: {current_participants}명")
                        st.write(f"**상태**: {'수집 중' if session_data['status'] == 'collecting' else '완료'}")
                        
                        # 진행률 표시
                        progress = current_participants / session_data['expected_count']
                        st.progress(progress)
                
                # 참여하기 버튼
                if st.button("📍 위치 선택하러 가기", type="primary"):
                    st.session_state.current_page = 'join'
                    st.session_state.join_session_id = session_id
                    st.rerun()
        else:
            st.error("❌ 존재하지 않는 세션 ID입니다.")
            
            # 개선된 도움말 제공
            with st.expander("💡 문제 해결 도우미", expanded=True):
                col_help1, col_help2 = st.columns(2)
                
                with col_help1:
                    st.markdown("""
                    **확인해보세요:**
                    - 세션 ID 정확성 (8자리)
                    - 대소문자 구분 없음
                    - 모임 만료시간 (24시간)
                    """)
                
                with col_help2:
                    st.markdown("""
                    **해결 방법:**
                    - 생성자에게 새 링크 요청
                    - 아래 테스트 모임 사용
                    - 새 모임 직접 생성
                    """)
            
            # 테스트 세션 생성 섹션
            st.markdown("### 🧪 테스트용 모임 사용하기")
            st.info("앱 기능을 테스트해보고 싶으시다면 아래 버튼을 클릭하세요. 샘플 모임들이 생성됩니다.")
            
            col_test1, col_test2, col_test3 = st.columns([1, 2, 1])
            
            with col_test2:
                if st.button("🚀 테스트 모임 생성하기", type="primary", use_container_width=True):
                    # 테스트 세션들 생성 및 저장
                    with st.spinner("테스트 모임들을 생성하는 중..."):
                        session_ids = save_test_sessions()
                    
                    st.success(f"✅ {len(session_ids)}개의 테스트 모임이 생성되었습니다!")
                    
                    # 생성된 세션 ID들 표시
                    st.markdown("### 📋 생성된 테스트 모임들")
                    
                    for i, session_id in enumerate(session_ids, 1):
                        session_data = get_session_data(session_id)
                        if session_data:
                            with st.expander(f"테스트 모임 {i}: {session_data['title']}", expanded=True):
                                col_info1, col_info2 = st.columns([2, 1])
                                
                                with col_info1:
                                    st.write(f"**세션 ID**: `{session_id}`")
                                    st.write(f"**생성자**: {session_data['creator']}")
                                    st.write(f"**예상 참석자**: {session_data['expected_count']}명")
                                    st.write(f"**현재 참석자**: {len(session_data['participants'])}명")
                                
                                with col_info2:
                                    if st.button(f"🎯 이 모임 사용하기", key=f"use_{session_id}", type="primary"):
                                        st.session_state.current_page = 'join'
                                        st.session_state.join_session_id = session_id
                                        st.rerun()
                                
                                # 복사 가능한 세션 ID
                                st.code(session_id, language=None)
    
    elif join_button and not session_id_input:
        st.error("❌ 세션 ID를 입력해주세요.")
        
        # 빠른 테스트 옵션 제공
        st.info("💡 **빠른 테스트**: 세션 ID가 없다면 아래에서 테스트 모임을 생성해보세요.")
        
        if st.button("🧪 테스트 모임 바로 생성", type="secondary"):
            session_ids = save_test_sessions()
            if session_ids:
                # 첫 번째 테스트 세션으로 바로 이동
                first_session = session_ids[0]
                st.success(f"✅ 테스트 모임이 생성되었습니다! (ID: {first_session})")
                st.info("📍 위치 선택 페이지로 이동합니다...")
                
                # 잠깐 대기 후 페이지 이동
                import time
                time.sleep(1)
                
                st.session_state.current_page = 'join'
                st.session_state.join_session_id = first_session
                st.rerun()

def render_recent_meetings():
    """최근 모임 목록 표시"""
    if not hasattr(st.session_state, 'meeting_sessions'):
        st.info("아직 생성된 모임이 없습니다. 새로운 모임을 만들어보세요!")
        return
    
    sessions = st.session_state.meeting_sessions
    if not sessions:
        st.info("아직 생성된 모임이 없습니다. 새로운 모임을 만들어보세요!")
        return
    
    st.markdown("## 📚 최근 모임")
    
    # 최근 순으로 정렬
    recent_sessions = sorted(
        sessions.values(),
        key=lambda x: x['created_at'],
        reverse=True
    )[:5]  # 최근 5개만
    
    for session in recent_sessions:
        with st.expander(f"📅 {session['title']} (ID: {session['session_id']})", expanded=False):
            col_recent1, col_recent2, col_recent3 = st.columns([2, 1, 1])
            
            with col_recent1:
                st.write(f"**생성자**: {session['creator']}")
                st.write(f"**참석자**: {len(session['participants'])}/{session['expected_count']}명")
                st.write(f"**생성일**: {session['created_at'].strftime('%Y-%m-%d %H:%M')}")
            
            with col_recent2:
                status_map = {
                    'collecting': '🔄 수집 중',
                    'ready': '✅ 준비 완료',
                    'completed': '🎯 완료'
                }
                st.write(f"**상태**: {status_map.get(session['status'], session['status'])}")
                
                # 만료 시간까지 남은 시간
                time_left = session['expires_at'] - datetime.now()
                if time_left.total_seconds() > 0:
                    hours_left = int(time_left.total_seconds() // 3600)
                    st.write(f"**남은 시간**: {hours_left}시간")
                else:
                    st.write("**상태**: 만료됨")
            
            with col_recent3:
                if st.button(f"📊 보기", key=f"view_{session['session_id']}"):
                    st.session_state.current_page = 'dashboard'
                    st.session_state.active_session_id = session['session_id']
                    st.rerun()


def render_test_tools():
    """테스트 도구 탭 렌더링"""
    st.markdown("## 🧪 테스트 도구")
    st.markdown("앱 기능을 테스트하기 위한 샘플 모임들을 생성하고 관리합니다.")
    
    # 설명
    st.info("""
    **사용 방법**:
    1. 테스트 모임들을 생성하세요
    2. 생성된 세션 ID를 복사하세요
    3. "모임 참여" 탭에서 ID를 입력하세요
    4. 모든 기능을 테스트해보세요
    """)
    
    # 테스튴 세션 생성
    col_test1, col_test2, col_test3 = st.columns([1, 2, 1])
    
    with col_test2:
        if st.button("🚀 테스트 모임 생성하기", type="primary", use_container_width=True):
            with st.spinner("테스트 모임들을 생성하는 중..."):
                session_ids = save_test_sessions()
            
            st.success(f"✅ {len(session_ids)}개의 테스트 모임이 생성되었습니다!")
            
            # 생성된 세션 ID들 표시
            for i, session_id in enumerate(session_ids, 1):
                session_data = get_session_data(session_id)
                if session_data:
                    with st.expander(f"📋 테스트 모임 {i}: {session_data['title']}", expanded=True):
                        col_info1, col_info2 = st.columns([2, 1])
                        
                        with col_info1:
                            st.write(f"**세션 ID**: `{session_id}`")
                            st.write(f"**생성자**: {session_data['creator']}")
                            st.write(f"**예상 참석자**: {session_data['expected_count']}명")
                            st.write(f"**현재 참석자**: {len(session_data['participants'])}명")
                            st.write(f"**메모**: {session_data['conditions']['memo']}")
                        
                        with col_info2:
                            # 대시보드로 이동
                            if st.button(f"📊 모이터링", key=f"dashboard_{session_id}"):
                                st.session_state.current_page = 'dashboard'
                                st.session_state.active_session_id = session_id
                                st.rerun()
                                
                            # 참여하기
                            if st.button(f"📍 참여하기", key=f"join_{session_id}", type="primary"):
                                st.session_state.current_page = 'join'
                                st.session_state.join_session_id = session_id
                                st.rerun()
                        
                        # 복사 가능한 세션 ID
                        st.code(session_id, language=None)
    
    # 현재 저장된 세션 확인
    st.markdown("---")
    if st.button("📊 현재 저장된 세션 확인"):
        if hasattr(st.session_state, 'meeting_sessions') and st.session_state.meeting_sessions:
            st.markdown("### 📚 현재 저장된 모든 세션")
            
            for session_id, session_data in st.session_state.meeting_sessions.items():
                with st.expander(f"ID: {session_id} - {session_data['title']}", expanded=False):
                    col_session1, col_session2 = st.columns(2)
                    
                    with col_session1:
                        st.write(f"**생성자**: {session_data['creator']}")
                        st.write(f"**참석자**: {len(session_data['participants'])}/{session_data['expected_count']}명")
                        st.write(f"**상태**: {session_data['status']}")
                    
                    with col_session2: 
                        if st.button(f"📍 사용하기", key=f"use_session_{session_id}"):
                            st.session_state.current_page = 'join'
                            st.session_state.join_session_id = session_id
                            st.rerun()
        else:
            st.warning("현재 저장된 세션이 없습니다.")
    
    # 세션 초기화 버튼
    st.markdown("---")
    col_del1, col_del2 = st.columns(2)
    
    with col_del1:
        if st.button("🗑️ 모든 테스트 세션 삭제", type="secondary"):
            if hasattr(st.session_state, 'meeting_sessions'):
                # 테스트 세션만 삭제 (제목에 (테스트) 포함된 세션만)
                sessions_to_delete = []
                for session_id, session_data in st.session_state.meeting_sessions.items():
                    if '(테스트)' in session_data.get('title', ''):
                        sessions_to_delete.append(session_id)
                
                for session_id in sessions_to_delete:
                    del st.session_state.meeting_sessions[session_id]
                
                st.success(f"✅ {len(sessions_to_delete)}개의 테스트 세션이 삭제되었습니다.")
            else:
                st.info("삭제할 세션이 없습니다.")
    
    with col_del2:
        if st.button("🗑️ 모든 세션 삭제", type="secondary"):
            if hasattr(st.session_state, 'meeting_sessions'):
                session_count = len(st.session_state.meeting_sessions)
                del st.session_state.meeting_sessions
                st.success(f"✅ {session_count}개의 모든 세션이 삭제되었습니다.")
                st.rerun()
            else:
                st.info("삭제할 세션이 없습니다.")

def render_recent_meetings():
    """최근 모임 목록 표시"""
    if not hasattr(st.session_state, 'meeting_sessions'):
        return
    
    sessions = st.session_state.meeting_sessions
    if not sessions:
        return
    
    st.markdown("## 📚 최근 모임")
    
    # 최근 순으로 정렬
    recent_sessions = sorted(
        sessions.values(),
        key=lambda x: x['created_at'],
        reverse=True
    )[:5]  # 최근 5개만
    
    for session in recent_sessions:
        with st.expander(f"📅 {session['title']} (ID: {session['session_id']})", expanded=False):
            col_recent1, col_recent2, col_recent3 = st.columns([2, 1, 1])
            
            with col_recent1:
                st.write(f"**생성자**: {session['creator']}")
                st.write(f"**참석자**: {len(session['participants'])}/{session['expected_count']}명")
                st.write(f"**생성일**: {session['created_at'].strftime('%Y-%m-%d %H:%M')}")
            
            with col_recent2:
                status_map = {
                    'collecting': '🔄 수집 중',
                    'ready': '✅ 준비 완료',
                    'completed': '🎯 완료'
                }
                st.write(f"**상태**: {status_map.get(session['status'], session['status'])}")
                
                # 만료 시간까지 남은 시간
                time_left = session['expires_at'] - datetime.now()
                if time_left.total_seconds() > 0:
                    hours_left = int(time_left.total_seconds() // 3600)
                    st.write(f"**남은 시간**: {hours_left}시간")
                else:
                    st.write("**상태**: 만료됨")
            
            with col_recent3:
                if st.button(f"📊 보기", key=f"view_{session['session_id']}"):
                    st.session_state.current_page = 'dashboard'
                    st.session_state.active_session_id = session['session_id']
                    st.rerun()

def render():
    """홈페이지 메인 렌더링 함수"""
    # 모임 생성 성공 시 성공 메시지 표시
    if getattr(st.session_state, 'meeting_created', False):
        session_data = getattr(st.session_state, 'created_session_data', None)
        if session_data:
            # 컴포넌트 기반 성공 화면 사용
            show_meeting_created_success_new(session_data)
            
            # 상태 초기화 (다시 보여지지 않도록)
            if st.button("🔄 새 모임 만들기", type="secondary"):
                del st.session_state.meeting_created
                del st.session_state.created_session_data
                st.rerun()
            
            st.markdown("---")
    
    # 탭으로 기능 분리
    tab1, tab2, tab3, tab4 = st.tabs(["🎯 모임 생성", "🔗 모임 참여", "📚 최근 모임", "🧪 테스트 도구"])
    
    with tab1:
        render_meeting_creation_form()
    
    with tab2:
        render_join_existing_meeting()
    
    with tab3:
        render_recent_meetings()
    
    with tab4:
        render_test_tools()
    
    # JavaScript 파일 로딩
    st.markdown("""
    <script src="static/js/kakao_share.js"></script>
    <script>
    function copyToClipboard() {
        const copyText = document.querySelector('input[aria-label="공유 링크"]');
        if (copyText) {
            copyText.select();
            copyText.setSelectionRange(0, 99999);
            navigator.clipboard.writeText(copyText.value).then(function() {
                alert('링크가 클립보드에 복사되었습니다!');
            });
        }
    }
    </script>
    """, unsafe_allow_html=True)
    
    # 디버그 정보 (개발 모드에서만)
    if getattr(settings, 'debug', False):
        with st.expander("🔧 디버그 정보", expanded=False):
            debug_info = {
                "session_state_keys": list(st.session_state.keys()),
                "meeting_sessions_count": len(getattr(st.session_state, 'meeting_sessions', {})),
                "current_page": getattr(st.session_state, 'current_page', 'N/A'),
                "active_session_id": getattr(st.session_state, 'active_session_id', 'N/A')
            }
            
            # 세션 리스트 추가
            if hasattr(st.session_state, 'meeting_sessions'):
                debug_info["available_sessions"] = list(st.session_state.meeting_sessions.keys())
            
            st.json(debug_info)
