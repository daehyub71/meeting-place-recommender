# test_services.py
"""
Services 모듈 테스트 스크립트
- 모든 서비스가 정상적으로 임포트되는지 확인
- 기본 기능 테스트
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """서비스 임포트 테스트"""
    print("🧪 서비스 임포트 테스트 시작...")
    
    try:
        from app.services import (
            SessionManager, 
            APIManager,
            CalculationEngine,
            RecommendationEngine,
            ShareService
        )
        print("✅ 모든 서비스 임포트 성공!")
        return True
        
    except Exception as e:
        print(f"❌ 임포트 실패: {e}")
        return False

def test_session_manager():
    """세션 매니저 기본 테스트"""
    print("\n🧪 세션 매니저 테스트...")
    
    try:
        from app.services.session_manager import SessionManager
        from app.models.session import MeetingConditions
        
        # 세션 매니저 초기화
        session_mgr = SessionManager()
        
        # 세션 생성 테스트
        session_id = session_mgr.create_session(
            title="테스트 모임",
            creator="테스터",
            expected_count=3
        )
        print(f"✅ 세션 생성 성공: {session_id}")
        
        # 참석자 추가 테스트
        success, message = session_mgr.add_participant(
            session_id=session_id,
            name="참석자1",
            coordinates={"lat": 37.5665, "lng": 126.9780},
            address="서울역"
        )
        print(f"✅ 참석자 추가: {success} - {message}")
        
        # 세션 상태 확인
        status = session_mgr.get_session_status(session_id)
        print(f"✅ 세션 상태: {status['current_count']}/{status['total_expected']}명")
        
        return True
        
    except Exception as e:
        print(f"❌ 세션 매니저 테스트 실패: {e}")
        return False

def test_calculation_engine():
    """계산 엔진 기본 테스트"""
    print("\n🧪 계산 엔진 테스트...")
    
    try:
        from app.services.calculation_engine import CalculationEngine
        from app.models.participant import Participant
        from datetime import datetime
        
        # 계산 엔진 초기화
        calc_engine = CalculationEngine()
        
        # 테스트 참석자 생성
        participants = [
            Participant(
                id="1", name="참석자1",
                coordinates={"lat": 37.5665, "lng": 126.9780},
                address="서울역", joined_at=datetime.now()
            ),
            Participant(
                id="2", name="참석자2", 
                coordinates={"lat": 37.5172, "lng": 127.0473},
                address="강남역", joined_at=datetime.now()
            )
        ]
        
        # 중간점 계산 테스트
        result = calc_engine.calculate_optimal_center(participants)
        center = result['center_point']
        print(f"✅ 중간점 계산 성공: ({center['lat']:.4f}, {center['lng']:.4f})")
        print(f"✅ 평균 이동시간: {result['travel_analysis']['avg_travel_time']:.1f}분")
        
        return True
        
    except Exception as e:
        print(f"❌ 계산 엔진 테스트 실패: {e}")
        return False

def test_cache_manager():
    """캐시 매니저 테스트"""
    print("\n🧪 캐시 매니저 테스트...")
    
    try:
        from app.utils.cache_manager import CacheManager
        
        # 캐시 매니저 초기화
        cache = CacheManager()
        
        # 캐시 저장/조회 테스트
        test_key = "test_key"
        test_value = {"message": "Hello, Cache!"}
        
        success = cache.set(test_key, test_value, ttl=300)
        print(f"✅ 캐시 저장: {success}")
        
        retrieved = cache.get(test_key)
        print(f"✅ 캐시 조회: {retrieved['message']}")
        
        # 캐시 통계
        stats = cache.get_stats()
        print(f"✅ 캐시 통계: {stats}")
        
        return True
        
    except Exception as e:
        print(f"❌ 캐시 매니저 테스트 실패: {e}")
        return False

def test_models():
    """모델 테스트"""
    print("\n🧪 모델 테스트...")
    
    try:
        from app.models.participant import Participant
        from app.models.place import Place, PlaceRecommendation
        from app.models.session import MeetingSession, MeetingConditions
        from datetime import datetime
        
        # 참석자 모델 테스트
        participant = Participant(
            id="test1",
            name="테스트 참석자",
            coordinates={"lat": 37.5665, "lng": 126.9780},
            address="서울역",
            joined_at=datetime.now()
        )
        print(f"✅ 참석자 모델: {participant.name} - {participant.address}")
        
        # 장소 모델 테스트
        place = Place(
            name="테스트 식당",
            category="한식",
            address="서울시 중구 명동",
            coordinates={"lat": 37.5615, "lng": 126.9864},
            rating=4.5,
            review_count=127
        )
        print(f"✅ 장소 모델: {place.name} - 평점 {place.rating}")
        
        # 추천 모델 테스트
        recommendation = PlaceRecommendation(
            place=place,
            recommendation_score=0.85,
            distance_score=0.9,
            rating_score=0.8,
            price_score=0.7,
            convenience_score=0.9,
            reasons=["중간 지점에서 가까움", "높은 평점"]
        )
        print(f"✅ 추천 모델: {recommendation.place.name} - 점수 {recommendation.score_display}")
        
        return True
        
    except Exception as e:
        print(f"❌ 모델 테스트 실패: {e}")
        return False

def main():
    """메인 테스트 함수"""
    print("🚀 Services 모듈 테스트 시작!")
    print("=" * 50)
    
    test_results = [
        test_imports(),
        test_cache_manager(),
        test_models(),
        test_session_manager(),
        test_calculation_engine(),
    ]
    
    print("\n" + "=" * 50)
    print("📊 테스트 결과 요약:")
    
    passed = sum(test_results)
    total = len(test_results)
    
    print(f"✅ 통과: {passed}/{total}")
    print(f"❌ 실패: {total - passed}/{total}")
    
    if passed == total:
        print("\n🎉 모든 테스트 통과! Services 모듈이 정상적으로 작동합니다.")
    else:
        print(f"\n⚠️ 일부 테스트 실패. {total - passed}개 문제를 해결해야 합니다.")
    
    print("\n💡 API 연동 테스트는 .env 파일 설정 후 별도로 진행하세요.")

if __name__ == "__main__":
    main()
