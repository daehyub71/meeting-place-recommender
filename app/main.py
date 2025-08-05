"""
회식/모임 장소 추천기 메인 애플리케이션 - 카카오맵 통합 버전  
- Streamlit 앱의 진입점
- 페이지 라우팅 및 전역 설정
- 개선된 카카오 API 연동
"""

import streamlit as st
import sys
import os
from pathlib import Path

# 프로젝트 루트를 sys.path에 추가
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

def get_kakao_api_key():
    """카카오 JavaScript API 키 가져오기"""
    return os.getenv('KAKAO_APP_KEY', 'bee1c4ce2fc41371e2af10c50fd5abb1')

def get_kakao_rest_api_key():
    """카카오 REST API 키 가져오기 - 개선된 버전"""
    # 여러 방법으로 환경변수 읽기 시도
    import os
    from pathlib import Path
    
    # 1. 직접 os.getenv
    rest_key = os.getenv('KAKAO_REST_API_KEY', '')
    
    # 2. .env 파일에서 직접 읽기
    if not rest_key or rest_key == 'your_kakao_rest_api_key_here':
        try:
            # 프로젝트 루트에서 .env 찾기
            current_dir = Path(__file__).parent.parent  # app/main.py에서 project root로
            env_file_path = current_dir / '.env'
            
            if env_file_path.exists():
                with open(env_file_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    for line in lines:
                        if 'KAKAO_REST_API_KEY=' in line and not line.strip().startswith('#'):
                            rest_key = line.split('=', 1)[1].strip()
                            break
        except Exception as e:
            pass  # 조용히 실패
    
    return rest_key

def check_api_status():
    """카카오 API 연결 상태 확인 - 개선된 버전"""
    kakao_rest_api_key = get_kakao_rest_api_key()
    kakao_app_key = get_kakao_api_key()
    
    # API 키 상태 확인
    kakao_map_configured = bool(
        kakao_rest_api_key and 
        len(kakao_rest_api_key) > 20 and
        kakao_rest_api_key not in ['your_kakao_rest_api_key', 'your_kakao_rest_api_key_here', '']
    )
    
    # 카카오 공유 API 키 확인 (선택사항)
    kakao_share_configured = bool(
        kakao_app_key and 
        len(kakao_app_key) > 10 and
        kakao_app_key not in ['your_kakao_app_key', 'your_kakao_app_key_here_from_developers_kakao_com', '']
    )
    
    return {
        'kakao_map': kakao_map_configured,
        'kakao_share': kakao_share_configured,
        'kakao_rest_key_length': len(kakao_rest_api_key),
        'kakao_app_key_length': len(kakao_app_key)
    }

# 설정 및 페이지 임포트 (선택적)
try:
    from config.settings import settings
    from app.pages import home, join, dashboard, results
    ADVANCED_MODE = True
except ImportError as e:
    # 고급 기능을 사용할 수 없을 때 기본 설정 사용
    ADVANCED_MODE = False
    class FallbackSettings:
        app_name = "모임 장소 추천기"
        app_version = "1.0.0"
        debug = True
        max_participants = 10
    
    settings = FallbackSettings()

def setup_page_config():
    """페이지 기본 설정"""
    st.set_page_config(
        page_title="모임 장소 추천기",
        page_icon="📍",
        layout="wide",
        initial_sidebar_state="expanded",
        menu_items={
            'Get Help': 'https://github.com/your-repo/meeting-place-recommender',
            'Report a bug': "https://github.com/your-repo/meeting-place-recommender/issues",
            'About': "# 모임 장소 추천기\n참석자들의 위치를 기반으로 최적의 모임 장소를 추천합니다!"
        }
    )

def setup_custom_css():
    """커스텀 CSS 스타일 적용"""
    st.markdown("""
    <style>
    /* 메인 헤더 스타일 */
    .main-header {
        text-align: center;
        color: #FF6B6B;
        font-size: 3em;
        font-weight: bold;
        margin-bottom: 0.5em;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
    }
    
    .sub-header {
        text-align: center;
        color: #666;
        font-size: 1.2em;
        margin-bottom: 2em;
    }
    
    /* 카드 스타일 */
    .feature-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 10px;
        margin: 1rem 0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    
    /* 버튼 스타일 */
    .stButton > button {
        background: linear-gradient(90deg, #FF6B6B, #4ECDC4);
        color: white;
        border: none;
        border-radius: 25px;
        padding: 0.5rem 2rem;
        font-weight: bold;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.2);
    }
    
    /* API 상태 카드 */
    .api-status-card {
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        text-align: center;
    }
    
    .api-status-success {
        background: linear-gradient(135deg, #56ab2f 0%, #a8e6cf 100%);
        color: white;
    }
    
    .api-status-warning {
        background: linear-gradient(135deg, #f7971e 0%, #ffd200 100%);
        color: #333;
    }
    
    .api-status-error {
        background: linear-gradient(135deg, #ff416c 0%, #ff4b2b 100%);
        color: white;
    }
    
    /* 반응형 디자인 */
    @media (max-width: 768px) {
        .main-header {
            font-size: 2em;
        }
        .sub-header {
            font-size: 1em;
        }
    }
    </style>
    """, unsafe_allow_html=True)

def setup_sidebar():
    """사이드바 설정 - 개선된 버전"""
    with st.sidebar:
        st.markdown("## 🎯 네비게이션")
        
        # 현재 페이지 상태 표시
        if 'current_page' not in st.session_state:
            st.session_state.current_page = 'home'
        
        # 모드별 페이지 선택
        if ADVANCED_MODE:
            # 고급 모드: 모든 페이지 사용 가능
            pages = {
                'home': '🏠 홈',
                'join': '👥 참석하기',
                'dashboard': '📊 현황',
                'results': '🎯 결과'
            }
        else:
            # 기본 모드: 단순화된 페이지
            pages = {
                'home': '🏠 홈',
                'demo': '🗺️ 카카오맵 데모'
            }
        
        selected_page = st.selectbox(
            "페이지 선택",
            options=list(pages.keys()),
            format_func=lambda x: pages[x],
            index=list(pages.keys()).index(st.session_state.current_page) if st.session_state.current_page in pages else 0
        )
        
        if selected_page != st.session_state.current_page:
            st.session_state.current_page = selected_page
            st.rerun()
        
        st.markdown("---")
        
        # 앱 정보
        st.markdown("### ℹ️ 앱 정보")
        st.info(f"""
        **버전**: {getattr(settings, 'app_version', '1.0.0')}  
        **모드**: {'고급' if ADVANCED_MODE else '기본'}  
        **최대 참석자**: {getattr(settings, 'max_participants', 10)}명
        """)
        
        # API 상태 체크 - 개선된 버전
        st.markdown("### 🗺️ API 상태")
        api_status = check_api_status()
        
        # 디버그 정보 표시 (디버그 모드일 때)
        if st.session_state.get('debug_mode', False):
            with st.expander("🔍 API 디버그 정보"):
                st.write(f"**REST API Key Length**: {api_status['kakao_rest_key_length']}")
                st.write(f"**App Key Length**: {api_status['kakao_app_key_length']}")
                
                # API 키 일부 표시
                rest_key = get_kakao_rest_api_key()
                app_key = get_kakao_api_key()
                if rest_key:
                    st.write(f"**REST Key**: {rest_key[:10]}...")
                if app_key:
                    st.write(f"**App Key**: {app_key[:10]}...")
        
        # API 상태 카드
        col1, col2 = st.columns(2)
        with col1:
            if api_status['kakao_map']:
                st.markdown("""
                <div class="api-status-card api-status-success">
                    <div>🗺️ 지도 API</div>
                    <div>✅ 활성화</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown("""
                <div class="api-status-card api-status-error">
                    <div>🗺️ 지도 API</div>
                    <div>❌ Mock 데이터</div>
                </div>
                """, unsafe_allow_html=True)
        
        with col2:
            if api_status['kakao_share']:
                st.markdown("""
                <div class="api-status-card api-status-success">
                    <div>📤 공유 API</div>
                    <div>✅ 설정됨</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown("""
                <div class="api-status-card api-status-warning">
                    <div>📤 공유 API</div>
                    <div>⚠️ 미설정</div>
                </div>
                """, unsafe_allow_html=True)
        
        # API 설정 안내
        if not api_status['kakao_map']:
            st.warning("⚠️ 카카오 지도 API 키가 필요합니다")
            if st.button("📝 API 설정 가이드"):
                st.session_state.show_api_guide = True
        else:
            st.success("🎆 실제 카카오 API 사용 중!")
        
        # 도움말
        st.markdown("---")
        with st.expander("💡 사용법"):
            if ADVANCED_MODE:
                st.markdown("""
                1. **모임 생성**: 제목과 참석자 수 입력
                2. **링크 공유**: 카카오톡으로 참석자들에게 전송
                3. **위치 선택**: 각자 지도에서 출발지 선택
                4. **장소 추천**: 최적의 모임 장소 확인
                """)
            else:
                st.markdown("""
                1. **카카오맵 데모** 페이지로 이동
                2. **샘플 데이터 추가** 또는 직접 참석자 추가
                3. **지도에서 마커 클릭**으로 상세 정보 확인
                4. **음식 종류 변경**으로 다양한 추천 확인
                """)

def show_api_guide():
    """API 설정 가이드 표시"""
    st.markdown("## 🗺️ Kakao API 설정 가이드")
    
    st.markdown("""
    ### 📋 필요한 작업
    1. **카카오 개발자센터** 접속: https://developers.kakao.com
    2. **애플리케이션 등록** 및 **REST API 키** 발급
    3. **Local API 서비스 활성화** (주소검색, 키워드검색 등)
    4. **.env 파일**에 API 키 설정
    
    ### 🔧 설정 방법
    """)
    
    st.code("""
    # .env 파일에 추가
    KAKAO_REST_API_KEY=여기에_발급받은_REST_API_키_입력
    
    # 현재 설정된 키:
    KAKAO_APP_KEY=bee1c4ce2fc41371e2af10c50fd5abb1
    KAKAO_REST_API_KEY=96c4a85d8d3dd88ea54a44e9175e166c  # 이미 설정됨!
    """)
    
    st.info("💡 **JavaScript 키**가 아닌 **REST API 키**를 사용해야 합니다!")
    
    # 현재 상태 확인
    api_status = check_api_status()
    if api_status['kakao_map']:
        st.success("✅ REST API 키가 이미 올바르게 설정되어 있습니다!")
    else:
        st.error("❌ REST API 키 설정에 문제가 있습니다.")
    
    if st.button("📚 자세한 가이드 보기"):
        st.balloons()
        st.success("Streamlit을 재시작하면 변경사항이 적용됩니다!")

def render_main_header():
    """메인 헤더 렌더링"""
    st.markdown(
        '<h1 class="main-header">📍 모임 장소 추천기</h1>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<p class="sub-header">참석자들의 위치를 기반으로 최적의 모임 장소를 찾아드립니다</p>',
        unsafe_allow_html=True
    )

def show_feature_overview():
    """주요 기능 소개"""
    st.markdown("### ✨ 주요 기능")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div class="feature-card">
            <h4>📱 간편한 위치 수집</h4>
            <p>카카오톡 공유 + 지도 클릭으로 쉽게 참석자 위치 수집</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="feature-card">
            <h4>🎯 중간 지점 계산</h4>
            <p>모든 참석자가 만족할 수 있는 최적의 중간 지점 자동 계산</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="feature-card">
            <h4>🍽️ 맞춤형 추천</h4>
            <p>예산, 음식 종류, 평점을 고려한 실제 맛집 추천</p>
        </div>
        """, unsafe_allow_html=True)

def render_kakao_demo_page():
    """카카오맵 데모 페이지 렌더링"""
    try:
        from simple_kakao_demo import render_demo
        render_demo()
    except Exception as e:
        st.error(f"카카오맵 데모 로드 실패: {e}")
        
        # 대체 콘텐츠
        st.markdown("## 🗺️ 카카오맵 데모 (대체 버전)")
        st.info("데모를 로드할 수 없습니다. 직접 실행해보세요:")
        
        st.code("""
        # 터미널에서 실행:
        streamlit run simple_kakao_demo.py
        """)
        
        # 기능 소개
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            ### 🎯 데모 기능
            - 참석자 위치 수집 (주소 입력)
            - 중간지점 자동 계산
            - 맛집 검색 및 추천
            - 인터랙티브 지도 표시
            """)
        
        with col2:
            st.markdown("""
            ### 🚀 사용법
            1. 사이드바에서 "샘플 데이터 추가"
            2. 또는 직접 참석자 추가
            3. 지도에서 마커 클릭
            4. 음식 종류 변경 테스트
            """)

def init_session_state():
    """세션 상태 초기화"""
    default_values = {
        'current_page': 'home',
        'user_session_id': None,
        'meeting_title': '',
        'creator_name': '',
        'expected_count': 4,
        'meeting_conditions': {},
        'participants': [],
        'center_point': None,
        'recommended_places': [],
        'show_api_guide': False,
        'debug_mode': False
    }
    
    for key, value in default_values.items():
        if key not in st.session_state:
            st.session_state[key] = value

def main():
    """메인 애플리케이션 함수"""
    try:
        # 페이지 설정
        setup_page_config()
        
        # CSS 스타일 적용
        setup_custom_css()
        
        # 세션 상태 초기화
        init_session_state()
        
        # 사이드바 설정
        setup_sidebar()
        
        # API 가이드 표시 (요청된 경우)
        if st.session_state.get('show_api_guide', False):
            show_api_guide()
            if st.button("❌ 가이드 닫기"):
                st.session_state.show_api_guide = False
                st.rerun()
            return
        
        # 메인 콘텐츠 영역
        main_container = st.container()
        
        with main_container:
            # 메인 헤더
            render_main_header()
            
            # 디버그 모드 토글
            st.session_state.debug_mode = st.sidebar.checkbox("🔧 디버그 모드", value=st.session_state.debug_mode)
            
            # 디버그 모드일 때 추가 정보 표시
            if st.session_state.debug_mode:
                with st.expander("🔧 디버그 정보", expanded=False):
                    # API 상태 확인
                    api_status = check_api_status()
                    st.json({
                        "session_state_keys": list(st.session_state.keys()),
                        "advanced_mode": ADVANCED_MODE,
                        "api_status": api_status,
                        "env_vars": {
                            "kakao_rest_api_key_exists": bool(get_kakao_rest_api_key()),
                            "kakao_app_key_exists": bool(get_kakao_api_key())
                        }
                    })
            
            # 페이지 라우팅
            current_page = st.session_state.current_page
            
            if current_page == 'home':
                # 주요 기능 소개
                show_feature_overview()
                st.markdown("---")
                
                # 고급 모드일 때만 홈페이지 렌더링
                if ADVANCED_MODE:
                    try:
                        home.render()
                    except Exception as e:
                        st.error(f"홈페이지 로드 실패: {e}")
                        st.info("👉 대신 '카카오맵 데모'를 사용해보세요!")
                else:
                    # 기본 모드: 카카오맵 데모로 안내
                    st.info("💡 **카카오맵 데모**를 사용해보세요! 사이드바에서 페이지를 변경하거나 아래 버튼을 클릭하세요.")
                    
                    if st.button("🗺️ 카카오맵 데모 시작하기", type="primary"):
                        st.session_state.current_page = 'demo'
                        st.rerun()
            
            elif current_page == 'demo':
                # 카카오맵 데모 페이지
                render_kakao_demo_page()
            
            elif ADVANCED_MODE and current_page == 'join':
                # 참석자 위치 선택 페이지 (고급 모드만)
                try:
                    join.render()
                except Exception as e:
                    st.error(f"참석하기 페이지 로드 실패: {e}")
                    
            elif ADVANCED_MODE and current_page == 'dashboard':
                # 실시간 모니터링 대시보드 (고급 모드만)
                try:
                    dashboard.render()
                except Exception as e:
                    st.error(f"대시보드 페이지 로드 실패: {e}")
                    
            elif ADVANCED_MODE and current_page == 'results':
                # 추천 결과 페이지 (고급 모드만)
                try:
                    results.render()
                except Exception as e:
                    st.error(f"결과 페이지 로드 실패: {e}")
        
        # 푸터
        st.markdown("---")
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.markdown(f"""
            <div style='text-align: center; color: #888; margin-top: 2rem;'>
                <p>Made with ❤️ using Streamlit + Kakao API</p>
                <p>© 2025 Meeting Place Recommender v{getattr(settings, 'app_version', '1.0.0')} ({'고급' if ADVANCED_MODE else '기본'} 모드)</p>
            </div>
            """, unsafe_allow_html=True)
    
    except Exception as e:
        st.error(f"애플리케이션 실행 중 오류가 발생했습니다: {e}")
        
        if getattr(settings, 'debug', True):
            st.exception(e)
        
        # 오류 복구 버튼
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 페이지 새로고침"):
                st.rerun()
        with col2:
            if st.button("🗺️ 단순 데모로 이동"):
                st.session_state.current_page = 'demo'
                st.rerun()

if __name__ == "__main__":
    main()
