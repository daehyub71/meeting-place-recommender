"""
pytest 테스트 설정
"""
import pytest
from app.services.session_manager import SessionManager

@pytest.fixture
def session_manager():
    """테스트용 세션 매니저"""
    return SessionManager()

@pytest.fixture
def sample_session_data():
    """샘플 세션 데이터"""
    return {
        "title": "테스트 모임",
        "creator": "테스터",
        "expected_count": 4
    }
