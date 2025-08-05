# app/services/calculation_engine.py
"""
중간점 계산 엔진
- 참석자 위치 기반 최적 중간점 계산
- 교통 접근성 고려한 가중치 적용
- 대중교통 근접도 보정
- 개별 이동 시간 및 비용 계산
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional
from geopy.distance import geodesic
from datetime import datetime
import streamlit as st
import math

class CalculationEngine:
    def __init__(self):
        # 서울 지하철역 샘플 데이터 (실제로는 전체 역 데이터 필요)
        self.subway_stations = self._load_subway_stations()
        
        # 계산 파라미터
        self.max_iterations = 100  # 최적화 반복 횟수
        self.convergence_threshold = 0.001  # 수렴 기준
        
        # 가중치 설정
        self.weights = {
            'distance': 0.4,      # 거리 가중치
            'subway_access': 0.3,  # 지하철 접근성
            'bus_access': 0.2,     # 버스 접근성
            'walk_access': 0.1     # 도보 접근성
        }
    
    def calculate_optimal_center(self, participants: List[Dict], 
                               transport_mode: str = "대중교통") -> Dict:
        """최적 중간점 계산 메인 함수"""
        if len(participants) < 2:
            raise ValueError("최소 2명의 참석자가 필요합니다")
        
        # 1단계: 기하학적 중심점 계산
        geometric_center = self._calculate_geometric_center(participants)
        
        # 2단계: 교통 접근성 가중치 적용
        if transport_mode == "대중교통":
            weighted_center = self._optimize_for_public_transport(geometric_center, participants)
        elif transport_mode == "자가용":
            weighted_center = self._optimize_for_driving(geometric_center, participants)
        else:
            weighted_center = geometric_center
        
        # 3단계: 지하철역 근접도 보정
        final_center = self._adjust_for_subway_proximity(weighted_center)
        
        # 4단계: 개별 이동 정보 계산
        travel_analysis = self._analyze_travel_patterns(final_center, participants, transport_mode)
        
        # 5단계: 결과 종합
        result = {
            "center_point": final_center,
            "geometric_center": geometric_center,
            "travel_analysis": travel_analysis,
            "optimization_summary": {
                "transport_mode": transport_mode,
                "total_participants": len(participants),
                "max_travel_time": travel_analysis["max_travel_time"],
                "avg_travel_time": travel_analysis["avg_travel_time"],
                "total_travel_distance": travel_analysis["total_distance"],
                "fairness_score": self._calculate_fairness_score(travel_analysis["individual_analysis"])
            }
        }
        
        return result
    
    def _calculate_geometric_center(self, participants: List[Dict]) -> Dict:
        """기하학적 중심점 계산"""
        lats = [p['coordinates']['lat'] for p in participants]
        lngs = [p['coordinates']['lng'] for p in participants]
        
        return {
            "lat": sum(lats) / len(lats),
            "lng": sum(lngs) / len(lngs),
            "calculation_method": "geometric_centroid"
        }
    
    def _optimize_for_public_transport(self, initial_center: Dict, participants: List[Dict]) -> Dict:
        """대중교통 최적화를 위한 중심점 조정"""
        best_center = initial_center.copy()
        best_score = float('inf')
        
        # 주변 지하철역들을 후보점으로 고려
        nearby_stations = self._find_nearby_stations(
            initial_center['lat'], 
            initial_center['lng'], 
            radius_km=2.0
        )
        
        # 각 지하철역에 대해 접근성 점수 계산
        for station in nearby_stations:
            score = self._calculate_public_transport_score(station, participants)
            if score < best_score:
                best_score = score
                best_center = {
                    "lat": station['lat'],
                    "lng": station['lng'],
                    "calculation_method": "public_transport_optimized",
                    "reference_station": station['name'],
                    "optimization_score": score
                }
        
        # 지하철역이 없으면 원래 중심점 반환
        if not nearby_stations:
            best_center["calculation_method"] = "geometric_fallback"
        
        return best_center
    
    def _optimize_for_driving(self, initial_center: Dict, participants: List[Dict]) -> Dict:
        """자가용 최적화를 위한 중심점 조정"""
        # 자가용의 경우 주차 가능한 상업지역 중심으로 조정
        # 현재는 기하학적 중심점에서 소폭 조정만 수행
        
        # 상업지역 밀도가 높은 방향으로 조정 (간단한 휴리스틱)
        adjusted_center = initial_center.copy()
        
        # 서울 중심부 방향으로 약간 조정 (상업시설 밀도 고려)
        seoul_center = {"lat": 37.5665, "lng": 126.9780}
        
        # 원래 중심점에서 서울 중심부 방향으로 10% 이동
        lat_diff = seoul_center["lat"] - initial_center["lat"]
        lng_diff = seoul_center["lng"] - initial_center["lng"]
        
        adjusted_center.update({
            "lat": initial_center["lat"] + lat_diff * 0.1,
            "lng": initial_center["lng"] + lng_diff * 0.1,
            "calculation_method": "driving_optimized"
        })
        
        return adjusted_center
    
    def _adjust_for_subway_proximity(self, center: Dict) -> Dict:
        """지하철역 근접도 기반 미세 조정"""
        # 가장 가까운 지하철역 찾기
        nearest_station = self._find_nearest_station(center['lat'], center['lng'])
        
        if nearest_station:
            # 지하철역에서 500m 이내면 역 위치로 조정
            distance_to_station = geodesic(
                (center['lat'], center['lng']),
                (nearest_station['lat'], nearest_station['lng'])
            ).meters
            
            if distance_to_station <= 500:
                adjusted_center = {
                    "lat": nearest_station['lat'],
                    "lng": nearest_station['lng'],
                    "calculation_method": center.get('calculation_method', 'geometric') + "_subway_adjusted",
                    "nearest_station": nearest_station['name'],
                    "station_distance": distance_to_station
                }
                return adjusted_center
        
        # 조정이 불필요하거나 불가능한 경우 원래 중심점 반환
        return center
    
    def _analyze_travel_patterns(self, center: Dict, participants: List[Dict], 
                               transport_mode: str) -> Dict:
        """개별 참석자 이동 패턴 분석"""
        individual_analysis = []
        total_distance = 0
        travel_times = []
        
        for participant in participants:
            analysis = self._calculate_individual_travel(
                participant, center, transport_mode
            )
            individual_analysis.append(analysis)
            total_distance += analysis['distance_km']
            travel_times.append(analysis['travel_time_minutes'])
        
        return {
            "individual_analysis": individual_analysis,
            "total_distance": round(total_distance, 2),
            "avg_travel_time": round(sum(travel_times) / len(travel_times), 1),
            "max_travel_time": max(travel_times),
            "min_travel_time": min(travel_times),
            "travel_time_std": round(np.std(travel_times), 1),
            "transport_mode": transport_mode
        }
    
    def _calculate_individual_travel(self, participant: Dict, center: Dict, 
                                   transport_mode: str) -> Dict:
        """개별 참석자의 이동 정보 계산"""
        start_coords = (participant['coordinates']['lat'], participant['coordinates']['lng'])
        end_coords = (center['lat'], center['lng'])
        
        # 직선 거리 계산
        distance = geodesic(start_coords, end_coords)
        
        # 교통수단별 예상 이동 시간 및 비용 계산
        if transport_mode == "대중교통":
            travel_time = self._estimate_public_transport_time(distance.kilometers)
            cost = self._estimate_public_transport_cost()
            route_info = "지하철/버스 이용"
        elif transport_mode == "자가용":
            travel_time = self._estimate_driving_time(distance.kilometers)
            cost = self._estimate_driving_cost(distance.kilometers)
            route_info = "자가용 이용"
        elif transport_mode == "도보":
            travel_time = self._estimate_walking_time(distance.kilometers)
            cost = 0
            route_info = "도보"
        else:
            travel_time = self._estimate_mixed_transport_time(distance.kilometers)
            cost = self._estimate_mixed_transport_cost(distance.kilometers)
            route_info = "혼합 교통수단"
        
        return {
            "participant_name": participant['name'],
            "start_address": participant.get('address', '주소 정보 없음'),
            "distance_km": round(distance.kilometers, 2),
            "distance_m": round(distance.meters),
            "travel_time_minutes": travel_time,
            "estimated_cost": cost,
            "route_info": route_info,
            "coordinates": {
                "start": start_coords,
                "end": end_coords
            }
        }
    
    def _calculate_fairness_score(self, individual_analyses: List[Dict]) -> float:
        """이동의 공정성 점수 계산 (0-100, 높을수록 공정)"""
        travel_times = [analysis['travel_time_minutes'] for analysis in individual_analyses]
        
        if len(travel_times) < 2:
            return 100.0
        
        # 표준편차가 작을수록 공정함
        mean_time = np.mean(travel_times)
        std_time = np.std(travel_times)
        
        # 변동계수 기반 공정성 점수 (CV = std/mean)
        if mean_time > 0:
            cv = std_time / mean_time
            fairness_score = max(0, 100 - (cv * 100))
        else:
            fairness_score = 100.0
        
        return round(fairness_score, 1)
    
    def _calculate_public_transport_score(self, station: Dict, participants: List[Dict]) -> float:
        """대중교통 접근성 점수 계산"""
        total_score = 0
        
        for participant in participants:
            distance = geodesic(
                (participant['coordinates']['lat'], participant['coordinates']['lng']),
                (station['lat'], station['lng'])
            ).kilometers
            
            # 거리 기반 점수 (가까울수록 낮은 점수)
            distance_score = distance * 2  # 2분/km 가중치
            
            # 환승 횟수 고려 (간단화된 버전)
            transfer_penalty = station.get('transfer_lines', 1) * 5  # 환승당 5분 페널티
            
            total_score += distance_score + transfer_penalty
        
        return total_score
    
    def _estimate_public_transport_time(self, distance_km: float) -> int:
        """대중교통 이동 시간 추정"""
        # 기본 시간: 도보 + 대기 + 이동
        base_time = 10  # 도보 및 대기 시간
        travel_time = distance_km * 3.5  # 평균 속도 17km/h
        
        return int(base_time + travel_time)
    
    def _estimate_driving_time(self, distance_km: float) -> int:
        """자가용 이동 시간 추정"""
        # 도심 평균 속도 20km/h 고려
        return int(distance_km * 3)
    
    def _estimate_walking_time(self, distance_km: float) -> int:
        """도보 이동 시간 추정"""
        # 평균 보행 속도 4km/h
        return int(distance_km * 15)
    
    def _estimate_mixed_transport_time(self, distance_km: float) -> int:
        """혼합 교통수단 이동 시간 추정"""
        # 대중교통과 자가용의 평균
        public_time = self._estimate_public_transport_time(distance_km)
        driving_time = self._estimate_driving_time(distance_km)
        return int((public_time + driving_time) / 2)
    
    def _estimate_public_transport_cost(self) -> int:
        """대중교통 비용 추정"""
        return 2500  # 서울 지하철/버스 기본요금 (환승 고려)
    
    def _estimate_driving_cost(self, distance_km: float) -> int:
        """자가용 비용 추정"""
        fuel_cost = distance_km * 150  # km당 연료비
        parking_cost = 3000  # 평균 주차비
        return int(fuel_cost + parking_cost)
    
    def _estimate_mixed_transport_cost(self, distance_km: float) -> int:
        """혼합 교통수단 비용 추정"""
        public_cost = self._estimate_public_transport_cost()
        driving_cost = self._estimate_driving_cost(distance_km)
        return int((public_cost + driving_cost) / 2)
    
    def _load_subway_stations(self) -> List[Dict]:
        """서울 지하철역 데이터 로드 (샘플)"""
        # 실제로는 전체 지하철역 데이터베이스에서 로드해야 함
        sample_stations = [
            {"name": "강남역", "lat": 37.4979, "lng": 127.0276, "lines": ["2호선", "신분당선"]},
            {"name": "홍대입구역", "lat": 37.5565, "lng": 126.9249, "lines": ["2호선", "6호선", "공항철도"]},
            {"name": "명동역", "lat": 37.5636, "lng": 126.9854, "lines": ["4호선"]},
            {"name": "잠실역", "lat": 37.5133, "lng": 127.1000, "lines": ["2호선", "8호선"]},
            {"name": "신촌역", "lat": 37.5550, "lng": 126.9364, "lines": ["2호선"]},
            {"name": "이태원역", "lat": 37.5347, "lng": 126.9947, "lines": ["6호선"]},
            {"name": "건대입구역", "lat": 37.5401, "lng": 127.0695, "lines": ["2호선", "7호선"]},
            {"name": "여의도역", "lat": 37.5215, "lng": 126.9244, "lines": ["5호선", "9호선"]},
            {"name": "삼성역", "lat": 37.5087, "lng": 127.0633, "lines": ["2호선"]},
            {"name": "역삼역", "lat": 37.5000, "lng": 127.0364, "lines": ["2호선"]},
        ]
        
        # 환승역 정보 추가
        for station in sample_stations:
            station['transfer_lines'] = len(station['lines'])
        
        return sample_stations
    
    def _find_nearby_stations(self, lat: float, lng: float, radius_km: float = 2.0) -> List[Dict]:
        """주변 지하철역 검색"""
        nearby_stations = []
        center = (lat, lng)
        
        for station in self.subway_stations:
            distance = geodesic(center, (station['lat'], station['lng'])).kilometers
            if distance <= radius_km:
                station_copy = station.copy()
                station_copy['distance_km'] = round(distance, 2)
                nearby_stations.append(station_copy)
        
        # 거리순 정렬
        return sorted(nearby_stations, key=lambda x: x['distance_km'])
    
    def _find_nearest_station(self, lat: float, lng: float) -> Optional[Dict]:
        """가장 가까운 지하철역 찾기"""
        nearby = self._find_nearby_stations(lat, lng, radius_km=5.0)
        return nearby[0] if nearby else None
    
    def get_calculation_summary(self, result: Dict) -> str:
        """계산 결과 요약 텍스트 생성"""
        summary = result['optimization_summary']
        
        summary_text = f"""
        **🎯 중간점 계산 결과**
        
        📍 **최적 위치**: {result['center_point']['lat']:.6f}, {result['center_point']['lng']:.6f}
        🚌 **교통수단**: {summary['transport_mode']}
        👥 **참석자 수**: {summary['total_participants']}명
        
        ⏱️ **이동 시간 분석**
        - 평균 이동시간: {summary['avg_travel_time']}분
        - 최대 이동시간: {summary['max_travel_time']}분
        - 총 이동거리: {summary['total_travel_distance']}km
        
        ⚖️ **공정성 점수**: {summary['fairness_score']}/100
        (점수가 높을수록 모든 참석자에게 공정한 위치)
        """
        
        return summary_text

# 전역 인스턴스
calculation_engine = CalculationEngine()

# 편의 함수
def calculate_meeting_center(participants: List[Dict], transport_mode: str = "대중교통") -> Dict:
    """모임 중간점 계산 (편의 함수)"""
    return calculation_engine.calculate_optimal_center(participants, transport_mode)

def analyze_location_fairness(participants: List[Dict], center_point: Dict) -> Dict:
    """위치 공정성 분석 (편의 함수)"""
    result = calculation_engine._analyze_travel_patterns(center_point, participants, "대중교통")
    return {
        "fairness_score": calculation_engine._calculate_fairness_score(result["individual_analysis"]),
        "travel_summary": result
    }

# 테스트 함수
def test_calculation_engine():
    """계산 엔진 테스트"""
    st.markdown("### 🧪 중간점 계산 엔진 테스트")
    
    # 샘플 참석자 데이터
    sample_participants = [
        {
            "name": "김철수",
            "coordinates": {"lat": 37.5665, "lng": 126.9780},  # 명동
            "address": "서울시 중구 명동"
        },
        {
            "name": "이영희", 
            "coordinates": {"lat": 37.4979, "lng": 127.0276},  # 강남
            "address": "서울시 강남구 강남역"
        },
        {
            "name": "박민수",
            "coordinates": {"lat": 37.5565, "lng": 126.9249},  # 홍대
            "address": "서울시 마포구 홍대입구역"
        },
        {
            "name": "최지영",
            "coordinates": {"lat": 37.5133, "lng": 127.1000},  # 잠실
            "address": "서울시 송파구 잠실역"
        }
    ]
    
    # 교통수단 선택
    transport_mode = st.selectbox(
        "교통수단 선택",
        ["대중교통", "자가용", "도보", "혼합"]
    )
    
    if st.button("🎯 중간점 계산 테스트"):
        with st.spinner("최적 중간점을 계산하는 중..."):
            try:
                result = calculate_meeting_center(sample_participants, transport_mode)
                
                st.success("✅ 계산 완료!")
                
                # 결과 요약 표시
                summary_text = calculation_engine.get_calculation_summary(result)
                st.markdown(summary_text)
                
                # 상세 결과 표시
                with st.expander("📊 상세 계산 결과", expanded=False):
                    st.json(result)
                
                # 개별 참석자 분석
                st.markdown("#### 👥 개별 참석자 분석")
                
                for analysis in result['travel_analysis']['individual_analysis']:
                    with st.expander(f"📍 {analysis['participant_name']}님의 이동 정보"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.write(f"**출발지**: {analysis['start_address']}")
                            st.write(f"**거리**: {analysis['distance_km']}km")
                            st.write(f"**예상 이동시간**: {analysis['travel_time_minutes']}분")
                        
                        with col2:
                            st.write(f"**예상 비용**: {analysis['estimated_cost']:,}원")
                            st.write(f"**교통수단**: {analysis['route_info']}")
                
            except Exception as e:
                st.error(f"❌ 계산 실패: {e}")
                if st.checkbox("디버그 정보 표시"):
                    st.exception(e)

if __name__ == "__main__":
    test_calculation_engine()