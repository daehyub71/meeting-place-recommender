"""
세션 매니저 단위 테스트
"""
import pytest

def test_create_session(session_manager, sample_session_data):
    """세션 생성 테스트"""
    session_id = session_manager.create_session(
        sample_session_data["title"],
        sample_session_data["creator"],
        sample_session_data["expected_count"]
    )
    
    assert len(session_id) == 8
    
    session = session_manager.get_session(session_id)
    assert session is not None
    assert session["title"] == sample_session_data["title"]
