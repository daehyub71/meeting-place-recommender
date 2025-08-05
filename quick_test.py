#!/usr/bin/env python3
"""
간단한 테스트 실행 스크립트
"""

import sys
import os
import subprocess
from pathlib import Path

def run_basic_import_test():
    """기본 임포트 테스트"""
    print("🧪 기본 임포트 테스트 시작...")
    
    try:
        # 프로젝트 루트를 Python path에 추가
        project_root = Path(__file__).parent
        sys.path.insert(0, str(project_root))
        
        # 기본 모듈 임포트 테스트
        print("  - config.settings 임포트 중...")
        import config.settings
        print("  ✅ config.settings 성공")
        
        print("  - app.utils 임포트 중...")
        import app.utils
        print("  ✅ app.utils 성공")
        
        print("  - app.models 임포트 중...")
        import app.models
        print("  ✅ app.models 성공")
        
        print("  - app.services 임포트 중...")
        import app.services
        print("  ✅ app.services 성공")
        
        print("✅ 모든 기본 모듈 임포트 성공!")
        return True
        
    except Exception as e:
        print(f"❌ 임포트 실패: {e}")
        import traceback
        traceback.print_exc()
        return False

def run_model_test():
    """모델 기본 테스트"""
    print("\n🧪 모델 기본 테스트...")
    
    try:
        from app.models.participant import Participant
        from app.models.place import Place
        from datetime import datetime
        
        # 참석자 모델 테스트
        participant = Participant(
            id="test1",
            name="테스트 참석자",
            coordinates={"lat": 37.5665, "lng": 126.9780},
            address="서울역",
            joined_at=datetime.now()
        )
        print(f"  ✅ 참석자 모델: {participant.name}")
        
        # 장소 모델 테스트
        place = Place(
            name="테스트 식당",
            category="한식",
            address="서울시 중구",
            coordinates={"lat": 37.5665, "lng": 126.9780}
        )
        print(f"  ✅ 장소 모델: {place.name}")
        
        print("✅ 모델 테스트 완료!")
        return True
        
    except Exception as e:
        print(f"❌ 모델 테스트 실패: {e}")
        return False

def run_cache_test():
    """캐시 매니저 테스트"""
    print("\n🧪 캐시 매니저 테스트...")
    
    try:
        from app.utils.cache_manager import CacheManager
        
        cache = CacheManager()
        
        # 캐시 저장/조회 테스트
        test_key = "test_key"
        test_value = {"message": "Hello, Cache!"}
        
        success = cache.set(test_key, test_value)
        print(f"  ✅ 캐시 저장: {success}")
        
        retrieved = cache.get(test_key)
        if retrieved and retrieved.get('message') == 'Hello, Cache!':
            print(f"  ✅ 캐시 조회 성공")
        else:
            print(f"  ❌ 캐시 조회 실패")
            return False
        
        print("✅ 캐시 매니저 테스트 완료!")
        return True
        
    except Exception as e:
        print(f"❌ 캐시 매니저 테스트 실패: {e}")
        return False

def check_file_structure():
    """파일 구조 확인"""
    print("\n📁 파일 구조 확인...")
    
    project_root = Path(__file__).parent
    
    required_files = [
        "app/services/__init__.py",
        "app/services/session_manager.py",
        "app/services/api_manager.py", 
        "app/services/calculation_engine.py",
        "app/services/recommendation_engine.py",
        "app/services/share_service.py",
        "app/models/__init__.py",
        "app/models/participant.py",
        "app/models/place.py",
        "app/utils/__init__.py",
        "app/utils/cache_manager.py",
        "app/utils/geo_utils.py",
        "app/utils/validators.py",
        "config/settings.py",
        "config/api_config.py",
        "requirements.txt",
        ".env.example"
    ]
    
    missing_files = []
    existing_files = []
    
    for file_path in required_files:
        full_path = project_root / file_path
        if full_path.exists():
            existing_files.append(file_path)
            print(f"  ✅ {file_path}")
        else:
            missing_files.append(file_path)
            print(f"  ❌ {file_path} (누락)")
    
    print(f"\n📊 파일 구조 요약:")
    print(f"  ✅ 존재: {len(existing_files)}개")
    print(f"  ❌ 누락: {len(missing_files)}개")
    
    return len(missing_files) == 0

def main():
    print("🚀 모임 장소 추천기 - 빠른 테스트 실행")
    print("=" * 50)
    
    tests = [
        ("파일 구조 확인", check_file_structure),
        ("기본 임포트 테스트", run_basic_import_test),
        ("모델 테스트", run_model_test),
        ("캐시 매니저 테스트", run_cache_test),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n🧪 {test_name} 실행 중...")
        try:
            if test_func():
                passed += 1
                print(f"✅ {test_name} 통과")
            else:
                print(f"❌ {test_name} 실패")
        except Exception as e:
            print(f"❌ {test_name} 예외 발생: {e}")
    
    print("\n" + "=" * 50)
    print("📊 테스트 결과:")
    print(f"  ✅ 통과: {passed}/{total}")
    print(f"  ❌ 실패: {total - passed}/{total}")
    
    if passed == total:
        print("\n🎉 모든 기본 테스트 통과!")
        print("💡 다음 단계:")
        print("  1. .env 파일에서 API 키 설정")
        print("  2. requirements.txt 패키지 설치")
        print("  3. streamlit run app/main.py 실행")
    else:
        print(f"\n⚠️ {total - passed}개 테스트 실패. 문제를 해결해주세요.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
