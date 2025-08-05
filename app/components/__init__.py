"""
재사용 가능한 UI 컴포넌트 패키지
- 각 페이지에서 공통으로 사용되는 UI 요소들을 모듈화
- 코드 재사용성과 유지보수성 향상
"""

# 모든 컴포넌트 모듈 임포트
try:
    from . import map_interface
    from . import participant_form  
    from . import session_monitor
    from . import place_cards
    from . import share_buttons
    
    # 주요 함수들을 패키지 레벨에서 접근 가능하게 함
    from .map_interface import (
        create_interactive_map,
        create_participant_map,
        create_results_map,
        MapMarkerType
    )
    
    from .participant_form import (
        render_participant_input_form,
        render_location_selector,
        validate_participant_data
    )
    
    from .session_monitor import (
        render_session_status,
        render_participant_list,
        render_progress_indicator,
        render_auto_refresh
    )
    
    from .place_cards import (
        render_place_card,
        render_place_summary,
        calculate_recommendation_score,
        render_place_actions
    )
    
    from .share_buttons import (
        render_share_buttons,
        render_kakao_share,
        render_social_share,
        copy_to_clipboard
    )
    
except ImportError as e:
    print(f"컴포넌트 모듈 임포트 오류: {e}")

# 패키지 메타데이터
__version__ = "1.0.0"
__author__ = "Meeting Place Recommender Team"
__description__ = "재사용 가능한 UI 컴포넌트 라이브러리"

# 공통 상수들
COLORS = {
    'primary': '#FF6B6B',
    'secondary': '#4ECDC4', 
    'success': '#4CAF50',
    'warning': '#FFC107',
    'danger': '#F44336',
    'info': '#2196F3'
}

MARKER_COLORS = {
    'participant': 'blue',
    'center': 'red',
    'recommended': 'green',
    'transport': 'orange'
}

# 기본 설정값들
DEFAULT_MAP_CONFIG = {
    'center': [37.5665, 126.9780],  # 서울 시청
    'zoom': 12,
    'tiles': 'OpenStreetMap'
}

DEFAULT_FORM_CONFIG = {
    'max_name_length': 20,
    'required_fields': ['name', 'coordinates'],
    'transport_options': ['대중교통', '자가용', '도보', '택시/카풀']
}
