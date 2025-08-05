"""
회식/모임 장소 추천기 - 테스트 세션 생성 도구
실제 앱에서 바로 사용할 수 있는 테스트 데이터를 생성합니다.
"""

import streamlit as st
import uuid
import json
from datetime import datetime, timedelta
from typing import Dict, List

def create_test_session_id() -> str:
    """8자리 테스트 세션 ID 생성"""
    return str(uuid.uuid4())[:8].upper()

def create_sample_session_data() -> Dict:
    """샘플 모임 세션 데이터 생성"""
    session_id = create_test_session_id()
    
    return {
        "session_id": session_id,
        "title": "회사 회식 (테스트)",
        "creator": "김팀장",
        "expected_count": 4,
        "created_at": datetime.now(),
        "expires_at": datetime.now() + timedelta(hours=24),
        "status": "collecting",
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
        ],
        "conditions": {
            "budget_range": [20000, 50000],
            "food_categories": ["한식", "일식"],
            "meeting_time": "저녁 (17:00-21:00)",
            "transport_mode": "대중교통",
            "special_requirements": ["단체석", "예약 가능"],
            "memo": "회사 회식용 테스트 모임입니다."
        },
        "share_urls": {
            "join": f"/join/{session_id}",
            "dashboard": f"/dashboard/{session_id}"
        }
    }

def create_multiple_test_sessions(count: int = 3) -> List[Dict]:
    """여러 개의 테스트 세션 생성"""
    sessions = []
    
    sample_meetings = [
        {
            "title": "동창 모임",
            "creator": "박민수",
            "expected_count": 5,
            "food_categories": ["한식", "술집"],
            "memo": "대학 동창들과의 즐거운 시간!"
        },
        {
            "title": "생일 파티",
            "creator": "최지영", 
            "expected_count": 6,
            "food_categories": ["양식", "카페"],
            "memo": "생일 축하 모임입니다 🎂"
        },
        {
            "title": "프로젝트 회식",
            "creator": "이개발",
            "expected_count": 3,
            "food_categories": ["중식", "한식"],
            "memo": "프로젝트 완료 기념 회식"
        }
    ]
    
    for i in range(min(count, len(sample_meetings))):
        meeting_info = sample_meetings[i]
        session_id = create_test_session_id()
        
        session_data = {
            "session_id": session_id,
            "title": meeting_info["title"],
            "creator": meeting_info["creator"],
            "expected_count": meeting_info["expected_count"],
            "created_at": datetime.now(),
            "expires_at": datetime.now() + timedelta(hours=24),
            "status": "collecting",
            "participants": [],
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
        
        sessions.append(session_data)
    
    return sessions

def save_test_sessions_to_app():
    """테스트 세션들을 실제 앱의 세션 상태에 저장"""
    
    # 기존 세션이 없으면 초기화
    if 'meeting_sessions' not in st.session_state:
        st.session_state.meeting_sessions = {}
    
    # 테스트 세션들 생성
    test_sessions = create_multiple_test_sessions(3)
    
    # 세션 상태에 저장
    for session in test_sessions:
        st.session_state.meeting_sessions[session['session_id']] = session
    
    return test_sessions

def display_test_session_info(sessions: List[Dict]):
    """생성된 테스트 세션 정보 표시"""
    st.success(f"✅ {len(sessions)}개의 테스트 세션이 생성되었습니다!")
    
    for i, session in enumerate(sessions, 1):
        with st.expander(f"📋 테스트 모임 {i}: {session['title']}", expanded=True):
            col1, col2 = st.columns(2)
            
            with col1:
                st.write(f"**세션 ID**: `{session['session_id']}`")
                st.write(f"**생성자**: {session['creator']}")
                st.write(f"**예상 참석자**: {session['expected_count']}명")
                st.write(f"**현재 참석자**: {len(session['participants'])}명")
            
            with col2:
                st.write(f"**음식 카테고리**: {', '.join(session['conditions']['food_categories'])}")
                st.write(f"**예산**: {session['conditions']['budget_range'][0]:,}원 ~ {session['conditions']['budget_range'][1]:,}원")
                st.write(f"**메모**: {session['conditions']['memo']}")
            
            # 복사 가능한 세션 ID
            st.code(session['session_id'], language=None)

def save_sessions_to_json(sessions: List[Dict]):
    """세션들을 JSON 파일로 저장"""
    import json
    from pathlib import Path
    
    # 데이터 디렉토리 생성
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)
    
    # 기존 파일이 있으면 로드
    json_file = data_dir / "test_sessions.json"
    if json_file.exists():
        with open(json_file, 'r', encoding='utf-8') as f:
            existing_sessions = json.load(f)
    else:
        existing_sessions = {}
    
    # 새 세션들 추가
    for session in sessions:
        # datetime 객체를 문자열로 변환
        session_copy = session.copy()
        session_copy['created_at'] = session['created_at'].isoformat()
        session_copy['expires_at'] = session['expires_at'].isoformat()
        
        for participant in session_copy['participants']:
            participant['joined_at'] = participant['joined_at'].isoformat()
        
        existing_sessions[session['session_id']] = session_copy
    
    # JSON 파일로 저장
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(existing_sessions, f, ensure_ascii=False, indent=2)
    
    return str(json_file)

def main():
    """메인 테스트 도구 실행"""
    st.set_page_config(
        page_title="테스트 세션 생성 도구",
        page_icon="🧪",
        layout="wide"
    )
    
    st.title("🧪 테스트 세션 생성 도구")
    st.markdown("실제 앱에서 바로 사용할 수 있는 테스트 모임들을 생성합니다.")
    
    # 설명
    st.info("""
    **사용 방법**:
    1. 아래 버튼을 클릭해서 테스트 세션들을 생성하세요
    2. 생성된 세션 ID를 복사하세요
    3. 실제 앱의 "🔗 모임 참여" 탭에서 세션 ID를 입력하세요
    4. 정상적으로 모임 정보가 표시되는지 확인하세요
    """)
    
    # 테스트 세션 생성 버튼
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        if st.button("🚀 테스트 세션 생성하기", type="primary", use_container_width=True):
            # 테스트 세션들 생성 및 저장
            test_sessions = save_test_sessions_to_app()
            
            # JSON 파일로도 저장
            json_file_path = save_sessions_to_json(test_sessions)
            
            # 정보 표시
            display_test_session_info(test_sessions)
            
            st.markdown("---")
            st.success("✅ 테스트 데이터가 앱에 저장되었습니다!")
            st.success(f"✅ JSON 파일로도 저장되었습니다: `{json_file_path}`")
            st.info("이제 실제 앱으로 돌아가서 위의 세션 ID 중 하나를 입력해보세요.")
    
    # 현재 저장된 세션 확인
    if st.button("📊 현재 저장된 세션 확인"):
        if 'meeting_sessions' in st.session_state and st.session_state.meeting_sessions:
            st.markdown("### 📚 현재 저장된 모든 세션")
            
            for session_id, session_data in st.session_state.meeting_sessions.items():
                with st.expander(f"ID: {session_id} - {session_data['title']}", expanded=False):
                    st.json(session_data, expanded=False)
        else:
            st.warning("현재 저장된 세션이 없습니다.")
    
    # JSON 파일에서 로드
    if st.button("📂 JSON 파일에서 세션 로드"):
        from pathlib import Path
        import json
        
        json_file = Path("data/test_sessions.json")
        if json_file.exists():
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    loaded_sessions = json.load(f)
                
                st.success(f"✅ {len(loaded_sessions)}개 세션을 JSON 파일에서 로드했습니다!")
                
                # 앱 세션 상태에 저장
                if 'meeting_sessions' not in st.session_state:
                    st.session_state.meeting_sessions = {}
                
                for session_id, session_data in loaded_sessions.items():
                    # 문자열을 datetime으로 변환
                    session_data['created_at'] = datetime.fromisoformat(session_data['created_at'])
                    session_data['expires_at'] = datetime.fromisoformat(session_data['expires_at'])
                    
                    for participant in session_data['participants']:
                        participant['joined_at'] = datetime.fromisoformat(participant['joined_at'])
                    
                    st.session_state.meeting_sessions[session_id] = session_data
                
                # 로드된 세션들 표시
                for session_id, session_data in loaded_sessions.items():
                    with st.expander(f"📋 {session_data['title']} (ID: {session_id})", expanded=False):
                        st.code(session_id)
                        st.write(f"생성자: {session_data['creator']}")
                        st.write(f"예상 참석자: {session_data['expected_count']}명")
                        
            except Exception as e:
                st.error(f"JSON 파일 로드 실패: {e}")
        else:
            st.warning("JSON 파일이 존재하지 않습니다. 먼저 테스트 세션을 생성하세요.")
    
    # 세션 초기화 버튼
    st.markdown("---")
    col_del1, col_del2 = st.columns(2)
    
    with col_del1:
        if st.button("🗑️ 메모리 세션 삭제", type="secondary"):
            if 'meeting_sessions' in st.session_state:
                del st.session_state.meeting_sessions
            st.success("메모리의 모든 세션이 삭제되었습니다.")
            st.rerun()
    
    with col_del2:
        if st.button("🗑️ JSON 파일 삭제", type="secondary"):
            from pathlib import Path
            json_file = Path("data/test_sessions.json")
            if json_file.exists():
                json_file.unlink()
                st.success("JSON 파일이 삭제되었습니다.")
            else:
                st.info("삭제할 JSON 파일이 없습니다.")

if __name__ == "__main__":
    main()
