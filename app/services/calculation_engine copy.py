# app/services/calculation_engine.py

"""
중간점 계산 엔진
- 참석자 위치 기반 최적 중간점 계산
- 교통 접근성 고려한 가중치 적용
- 대중교통 근접도 보정
- 개별 이동 시간 계산
"""

import math
import numpy as np
from typing import List, Dict, Tuple, Optional
from geopy.distance import geodesic

from app.models.participant import Participant
from app.utils.logger import setup_logger

logger = setup_logger()

class CalculationEngine:
    """중간점 계산 엔진"""
    
    def __init__(self):
        self.subway_stations = self._load_subway_stations()
        
        # 계산 가중치 설정
        self.weights = {
            'distance': 0.4,        # 거리 가중치
            'transport': 0.3,       # 교통 접근성 가중치
            'equity': 0.3          # 형평성 가중치 (최대 이동시간 최소화)
        }
    
    def calculate_optimal_center(self, participants: List[Participant]) -> Dict:
        """
        최적 중간점 계산
        
        Args:
            participants: 참석자 목록
            
        Returns:
            중간점 계산 결과
            
        Raises:
            ValueError: 참석자 수 부족
        """
        if len(participants) < 2:
            raise ValueError("최소 2명의 참석자가 필요합니다")
        
        logger.info(f"중간점 계산 시작: 참석자 {len(participants)}명")
        
        # 1단계: 기하학적 중심점 계산
        geometric_center = self._calculate_geometric_center(participants)
        logger.debug(f"기하학적 중심점: {geometric_center}")
        
        # 2단계: 교통 접근성 가중 중심점 계산
        weighted_center = self._calculate_weighted_center(participants)
        logger.debug(f"가중 중심점: {weighted_center}")
        
        # 3단계: 지하철역 근접도 보정
        transport_adjusted_center = self._adjust_for_transport_access(weighted_center)
        logger.debug(f"교통 보정 중심점: {transport_adjusted_center}")
        
        # 4단계: 최종 최적화
        final_center = self._optimize_center_point(participants, transport_adjusted_center)
        logger.debug(f"최종 중심점: {final_center}")
        
        # 5단계: 이동 시간 및 통계 계산
        travel_analysis = self._analyze_travel_times(final_center, participants)
        
        # 6단계: 추천 반경 계산
        recommended_radius = self._calculate_recommended_radius(travel_analysis['travel_times'])
        
        result = {
            'center_point': final_center,
            'geometric_center': geometric_center,
            'weighted_center': weighted_center,
            'transport_adjusted_center': transport_adjusted_center,
            'travel_analysis': travel_analysis,
            'recommended_radius': recommended_radius,
            'calculation_metadata': {
                'participant_count': len(participants),
                'weights_used': self.weights,
                'subway_stations_considered': len(self.subway_stations)
            }
        }
        
        logger.info(f"중간점 계산 완료: 평균 이동시간 {travel_analysis['avg_travel_time']:.1f}분")
        return result
    
    def _calculate_geometric_center(self, participants: List[Participant]) -> Dict[str, float]:
        """기하학적 중심점 계산"""
        lats = [p.coordinates["lat"] for p in participants]
        lngs = [p.coordinates["lng"] for p in participants]
        
        return {
            "lat": sum(lats) / len(lats),
            "lng": sum(lngs) / len(lngs)
        }
    
    def _calculate_weighted_center(self, participants: List[Participant]) -> Dict[str, float]:
        """
        가중 중심점 계산
        - 참석자 간 거리 분포를 고려한 가중치 적용
        """
        coords = np.array([[p.coordinates["lat"], p.coordinates["lng"]] for p in participants])
        
        # 참석자 간 거리 행렬 계산
        n = len(coords)
        distance_matrix = np.zeros((n, n))
        
        for i in range(n):
            for j in range(n):
                if i != j:
                    distance_matrix[i][j] = geodesic(
                        (coords[i][0], coords[i][1]),
                        (coords[j][0], coords[j][1])
                    ).kilometers
        
        # 각 참석자의 중심성 계산 (다른 참석자들과의 평균 거리의 역수)
        centrality = 1.0 / (np.mean(distance_matrix, axis=1) + 1e-10)
        weights = centrality / np.sum(centrality)
        
        # 가중 평균 계산
        weighted_lat = np.sum(coords[:, 0] * weights)
        weighted_lng = np.sum(coords[:, 1] * weights)
        
        return {
            "lat": float(weighted_lat),
            "lng": float(weighted_lng)
        }
    
    def _adjust_for_transport_access(self, center: Dict[str, float]) -> Dict[str, float]:
        """
        대중교통 접근성을 고려한 중심점 보정
        """
        if not self.subway_stations:
            return center
        
        center_coords = (center["lat"], center["lng"])
        
        # 중심점에서 가장 가까운 지하철역들 찾기
        nearby_stations = []
        for station in self.subway_stations:
            station_coords = (station["lat"], station["lng"])
            distance = geodesic(center_coords, station_coords).meters
            
            if distance <= 1000:  # 1km 이내 역만 고려
                nearby_stations.append({
                    'station': station,
                    'distance': distance
                })
        
        if not nearby_stations:
            # 가장 가까운 역으로 이동
            closest_station = min(
                self.subway_stations,
                key=lambda s: geodesic(center_coords, (s["lat"], s["lng"])).meters
            )
            return {
                "lat": closest_station["lat"],
                "lng": closest_station["lng"]
            }
        
        # 접근성이 좋은 역들의 가중 평균 위치로 조정
        nearby_stations.sort(key=lambda x: x['distance'])
        top_stations = nearby_stations[:3]  # 상위 3개 역만 고려
        
        if len(top_stations) == 1:
            station = top_stations[0]['station']
            return {"lat": station["lat"], "lng": station["lng"]}
        
        # 거리 기반 가중치 계산
        total_weight = sum(1.0 / (s['distance'] + 1) for s in top_stations)
        
        weighted_lat = sum(
            s['station']['lat'] * (1.0 / (s['distance'] + 1)) / total_weight
            for s in top_stations
        )
        weighted_lng = sum(
            s['station']['lng'] * (1.0 / (s['distance'] + 1)) / total_weight
            for s in top_stations
        )
        
        return {
            "lat": float(weighted_lat),
            "lng": float(weighted_lng)
        }
    
    def _optimize_center_point(
        self, 
        participants: List[Participant], 
        initial_center: Dict[str, float]
    ) -> Dict[str, float]:
        """
        최종 중심점 최적화
        - 최대 이동시간 최소화를 목표로 미세 조정
        """
        best_center = initial_center.copy()
        best_score = self._evaluate_center_point(participants, best_center)
        
        # 초기 중심점 주변 탐색 (반경 500m)
        search_radius = 0.005  # 약 500m (위도/경도 기준)
        step_size = 0.001      # 약 100m
        
        for lat_offset in np.arange(-search_radius, search_radius + step_size, step_size):
            for lng_offset in np.arange(-search_radius, search_radius + step_size, step_size):
                candidate_center = {
                    "lat": initial_center["lat"] + lat_offset,
                    "lng": initial_center["lng"] + lng_offset
                }
                
                score = self._evaluate_center_point(participants, candidate_center)
                
                if score < best_score:
                    best_score = score
                    best_center = candidate_center
        
        return best_center
    
    def _evaluate_center_point(self, participants: List[Participant], center: Dict[str, float]) -> float:
        """
        중심점 평가 함수
        - 낮을수록 좋은 점수
        """
        center_coords = (center["lat"], center["lng"])
        travel_times = []
        
        for participant in participants:
            participant_coords = (participant.coordinates["lat"], participant.coordinates["lng"])
            distance_km = geodesic(participant_coords, center_coords).kilometers
            
            # 거리 기반 대략적 이동시간 계산 (분)
            travel_time = self._estimate_travel_time(distance_km)
            travel_times.append(travel_time)
        
        # 평가 점수 계산
        avg_time = np.mean(travel_times)
        max_time = np.max(travel_times)
        std_time = np.std(travel_times)
        
        # 평균 시간 + 최대 시간 + 편차 고려
        score = (
            avg_time * self.weights['distance'] +
            max_time * self.weights['equity'] +
            std_time * 0.3
        )
        
        return score
    
    def _analyze_travel_times(self, center: Dict[str, float], participants: List[Participant]) -> Dict:
        """이동 시간 분석"""
        center_coords = (center["lat"], center["lng"])
        travel_times = {}
        distances = {}
        
        for participant in participants:
            participant_coords = (participant.coordinates["lat"], participant.coordinates["lng"])
            distance_km = geodesic(participant_coords, center_coords).kilometers
            travel_time = self._estimate_travel_time(distance_km)
            
            travel_times[participant.name] = travel_time
            distances[participant.name] = distance_km
        
        times_list = list(travel_times.values())
        
        return {
            'travel_times': travel_times,
            'distances': distances,
            'avg_travel_time': np.mean(times_list),
            'max_travel_time': np.max(times_list),
            'min_travel_time': np.min(times_list),
            'std_travel_time': np.std(times_list),
            'total_travel_distance': sum(distances.values())
        }
    
    def _estimate_travel_time(self, distance_km: float) -> float:
        """
        거리 기반 이동시간 추정
        - 대중교통 이용 기준 (평균 속도 20km/h)
        """
        # 기본 이동속도 (km/h)
        base_speed = 20.0
        
        # 환승 및 대기시간 고려
        transfer_time = min(distance_km * 2, 10)  # 최대 10분
        
        travel_time = (distance_km / base_speed) * 60 + transfer_time
        return max(travel_time, 5.0)  # 최소 5분
    
    def _calculate_recommended_radius(self, travel_times: Dict[str, float]) -> Dict:
        """추천 검색 반경 계산"""
        max_time = max(travel_times.values())
        avg_time = np.mean(list(travel_times.values()))
        
        # 이동시간 기반 반경 계산
        if max_time <= 20:
            radius = 500   # 20분 이내: 500m
        elif max_time <= 30:
            radius = 750   # 30분 이내: 750m  
        elif max_time <= 45:
            radius = 1000  # 45분 이내: 1km
        else:
            radius = 1500  # 45분 초과: 1.5km
        
        return {
            'recommended_radius': radius,
            'min_radius': 300,
            'max_radius': min(radius * 1.5, 2000),
            'reason': f"최대 이동시간 {max_time:.1f}분 기준"
        }
    
    def _load_subway_stations(self) -> List[Dict]:
        """
        지하철역 데이터 로드
        실제 구현에서는 데이터베이스나 파일에서 로드
        """
        # 서울 주요 지하철역 샘플 데이터
        stations = [
            {"name": "강남역", "lat": 37.4979, "lng": 127.0276, "lines": ["2호선", "신분당선"]},
            {"name": "홍대입구역", "lat": 37.5568, "lng": 126.9244, "lines": ["2호선", "6호선", "공항철도"]},
            {"name": "잠실역", "lat": 37.5133, "lng": 127.1000, "lines": ["2호선", "8호선"]},
            {"name": "신촌역", "lat": 37.5545, "lng": 126.9369, "lines": ["2호선"]},
            {"name": "서울역", "lat": 37.5547, "lng": 126.9706, "lines": ["1호선", "4호선", "경의중앙선"]},
            {"name": "종로3가역", "lat": 37.5703, "lng": 126.9925, "lines": ["1호선", "3호선", "5호선"]},
            {"name": "명동역", "lat": 37.5615, "lng": 126.9864, "lines": ["4호선"]},
            {"name": "이태원역", "lat": 37.5346, "lng": 126.9947, "lines": ["6호선"]},
            {"name": "건대입구역", "lat": 37.5401, "lng": 127.0695, "lines": ["2호선", "7호선"]},
            {"name": "사당역", "lat": 37.4767, "lng": 126.9812, "lines": ["2호선", "4호선"]}
        ]
        
        return stations


# 전역 계산 엔진 인스턴스
calculation_engine = CalculationEngine()
