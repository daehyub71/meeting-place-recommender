"""
카카오맵 모임 장소 추천기 실행 스크립트
중간지점 계산 및 맛집 검색 기능 테스트
"""

import streamlit as st
import sys
import os
from pathlib import Path

# 프로젝트 루트를 sys.path에 추가
project_root = Path(__file__).parent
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

def check_api_status():
    """API 상태 체크 및 표시"""
    st.sidebar.markdown("## 🔧 API 설정 상태")
    
    kakao_app_key = get_kakao_api_key()
    kakao_rest_key = get_kakao_rest_api_key()
    
    # 디버그 정보 표시
    if st.sidebar.checkbox("🔍 디버그 모드"):
        st.sidebar.write(f"**JavaScript Key**: {kakao_app_key[:10]}...")
        st.sidebar.write(f"**REST API Key**: {kakao_rest_key[:10] if kakao_rest_key else '비어있음'}...")
        st.sidebar.write(f"**REST Key Length**: {len(kakao_rest_key)}")
        st.sidebar.write(f"**Env File Path**: {Path(__file__).parent / '.env'}")
    
    # JavaScript 키 상태
    if kakao_app_key and len(kakao_app_key) > 10:
        st.sidebar.success("✅ 카카오 JavaScript 키 설정됨")
    else:
        st.sidebar.error("❌ 카카오 JavaScript 키 미설정")
    
    # REST API 키 상태
    if kakao_rest_key and len(kakao_rest_key) > 10 and kakao_rest_key != 'your_kakao_rest_api_key_here':
        st.sidebar.success("✅ 카카오 REST API 키 설정됨")
        st.sidebar.info("🎆 실제 카카오 API 사용 가능!")
    else:
        st.sidebar.warning("⚠️ 카카오 REST API 키 미설정")
        st.sidebar.info("💡 Mock 데이터로 동작합니다")
        
        # 설정 방법 안내
        with st.sidebar.expander("🔧 설정 방법"):
            st.markdown("""
            1. 카카오 개발자센터에서 REST API 키 복사
            2. .env 파일에 추가:
            ```
            KAKAO_REST_API_KEY=여기에_키_입력
            ```
            3. Streamlit 재시작
            """)
    
    return {
        'kakao_app_key': kakao_app_key,
        'kakao_rest_key': kakao_rest_key,
        'has_rest_api': bool(kakao_rest_key and len(kakao_rest_key) > 10)
    }

def main():
    """메인 실행 함수"""
    
    # 페이지 설정
    st.set_page_config(
        page_title="카카오맵 모임 장소 추천기",
        page_icon="🗺️",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # API 상태 확인
    api_status = check_api_status()
    
    # 실행 모드 선택
    st.sidebar.markdown("## 🚀 실행 모드")
    
    mode = st.sidebar.selectbox(
        "모드 선택",
        ["🗺️ 단순 카카오맵 데모", "📱 고급 카카오맵 데모", "🏠 메인 앱"],
        index=0,
        help="단순 데모는 안정적이고, 고급 데모는 더 많은 기능을 제공합니다."
    )
    
    if mode == "🗺️ 단순 카카오맵 데모":
        # 안정적인 단순 데모
        try:
            from simple_kakao_demo import render_demo
            render_demo()
        except Exception as e:
            st.error(f"단순 카카오맵 데모 로드 실패: {e}")
            st.exception(e)
    
    elif mode == "📱 고급 카카오맵 데모":
        # 고급 기능 데모 (임포트 문제가 있을 수 있음)
        try:
            from kakao_map_demo import render_demo
            render_demo()
        except Exception as e:
            st.error(f"고급 카카오맵 데모 로드 실패: {e}")
            st.info("👉 대신 '단순 카카오맵 데모'를 사용해보세요!")
            
            # 대체 방안 제시
            if st.button("🔄 단순 데모로 전환"):
                st.session_state.demo_mode = "🗺️ 단순 카카오맵 데모"
                st.rerun()
    
    else:  # 메인 앱
        # 메인 앱 실행
        try:
            from app.main import main as app_main
            app_main()
        except Exception as e:
            st.error(f"메인 앱 로드 실패: {e}")
            st.info("👉 대신 '단순 카카오맵 데모'를 사용해보세요!")
            
            # 에러 상세 정보
            with st.expander("🔧 에러 상세정보"):
                st.exception(e)
                st.markdown("""
                **해결 방법:**
                1. 먼저 '단순 카카오맵 데모'로 기능 테스트
                2. 필요한 패키지 설치: `pip install -r requirements.txt`
                3. 프로젝트 구조 확인
                """)
    
    # 푸터 정보
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 💡 팁")
    st.sidebar.info("""
    **추천 사용법:**
    1. 먼저 '단순 데모'로 테스트
    2. API 키가 정상이면 '고급 데모' 시도
    3. 모든 기능이 필요하면 '메인 앱' 사용
    """)

if __name__ == "__main__":
    main()
