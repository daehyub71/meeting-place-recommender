"""패키지 초기화 파일
앱 페이지들을 임포트하기 위한 모듈
"""

# 모든 페이지 모듈을 여기서 임포트
try:
    from . import home
    from . import join
    from . import dashboard
    from . import results
except ImportError as e:
    print(f"페이지 모듈 임포트 오류: {e}")
