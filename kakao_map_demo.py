"""
카카오맵 데모 페이지 - 중간지점 계산 및 맛집 추천 테스트
"""

import streamlit as st
import sys
from pathlib import Path

# 프로젝트 루트를 sys.path에 추가
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from app.components.map.kakao_map_component import kakao_map_component

def render_demo():
    """카카오맵 데모 렌더링"""
    
    st.markdown("# 🗺️ 카카오맵 모임 장소 추천 데모")
    st.markdown("참석자들의 위치를 입력하고 중간지점 맛집을 추천받아보세요!")
    
    # 사이드바에서 참석자 관리
    st.sidebar.markdown("## 👥 참석자 관리")
    
    # 세션 상태 초기화
    if 'demo_participants' not in st.session_state:
        st.session_state.demo_participants = []
    
    # 샘플 데이터 추가 버튼
    with st.sidebar:
        if st.button("📝 샘플 데이터 추가"):
            st.session_state.demo_participants = [
                {
                    'name': '김철수',
                    'address': '서울특별시 강남구 역삼동',
                    'coordinates': {'lat': 37.4979, 'lng': 127.0276}
                },
                {
                    'name': '이영희', 
                    'address': '서울특별시 마포구 홍대입구',
                    'coordinates': {'lat': 37.5558, 'lng': 126.9226}
                },
                {
                    'name': '박민수',
                    'address': '서울특별시 송파구 잠실동',
                    'coordinates': {'lat': 37.5133, 'lng': 127.1006}
                },
                {
                    'name': '최지은',
                    'address': '서울특별시 종로구 인사동',
                    'coordinates': {'lat': 37.5717, 'lng': 126.9857}
                }
            ]
            st.success("✅ 샘플 데이터가 추가되었습니다!")
            st.rerun()
        
        # 참석자 추가
        st.markdown("### ➕ 새 참석자 추가")
        new_name = st.text_input("이름", key="new_participant_name")
        
        if new_name:
            location_result = kakao_map_component.render_location_selector(new_name)
            
            if location_result and st.button("✅ 참석자 추가"):
                new_participant = {
                    'name': new_name,
                    'address': location_result['address'],
                    'coordinates': location_result['coordinates']
                }
                st.session_state.demo_participants.append(new_participant)
                st.success(f"✅ {new_name}님이 추가되었습니다!")
                st.rerun()
        
        # 현재 참석자 목록
        st.markdown("### 👥 현재 참석자")
        if st.session_state.demo_participants:
            for i, participant in enumerate(st.session_state.demo_participants):
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.write(f"**{participant['name']}**")
                    st.caption(participant['address'])
                with col2:
                    if st.button("❌", key=f"remove_{i}"):
                        st.session_state.demo_participants.pop(i)
                        st.rerun()
        else:
            st.info("아직 참석자가 없습니다.")
        
        # 전체 삭제
        if st.session_state.demo_participants and st.button("🗑️ 전체 삭제"):
            st.session_state.demo_participants = []
            st.rerun()
    
    # 메인 영역
    st.markdown("---")
    
    # 검색 옵션
    col1, col2 = st.columns([1, 1])
    with col1:
        search_query = st.selectbox(
            "🔍 검색할 음식 종류",
            ["맛집", "한식", "중식", "일식", "양식", "카페", "치킨", "피자", "술집", "고기집"],
            index=0
        )
    
    with col2:
        if st.button("🔄 새로고침"):
            st.rerun()
    
    # 지도 및 추천 결과 표시
    if len(st.session_state.demo_participants) >= 2:
        try:
            kakao_map_component.render_map_with_recommendations(
                st.session_state.demo_participants,
                search_query=search_query
            )
        except Exception as e:
            st.error(f"지도 렌더링 중 오류가 발생했습니다: {e}")
            
            # 디버그 정보 표시
            with st.expander("🔧 디버그 정보"):
                st.json({
                    "participants": st.session_state.demo_participants,
                    "search_query": search_query,
                    "error": str(e)
                })
    
    elif len(st.session_state.demo_participants) == 1:
        st.warning("⚠️ 중간지점 계산을 위해 최소 2명의 참석자가 필요합니다.")
        
        # 단일 참석자 위치 표시
        participant = st.session_state.demo_participants[0]
        st.markdown(f"### 📍 {participant['name']}님의 위치")
        
        single_map_html = f"""
        <div id="single-map" style="width:100%;height:400px;border-radius:8px;"></div>
        <script type="text/javascript" src="//dapi.kakao.com/v2/maps/sdk.js?appkey={kakao_map_component.kakao_app_key}"></script>
        <script>
            var container = document.getElementById('single-map');
            var options = {{
                center: new kakao.maps.LatLng({participant['coordinates']['lat']}, {participant['coordinates']['lng']}),
                level: 4
            }};
            var map = new kakao.maps.Map(container, options);
            
            var markerPosition = new kakao.maps.LatLng({participant['coordinates']['lat']}, {participant['coordinates']['lng']});
            var marker = new kakao.maps.Marker({{
                position: markerPosition
            }});
            marker.setMap(map);
            
            var infowindow = new kakao.maps.InfoWindow({{
                content: '<div style="padding:5px;">{participant['name']}<br>{participant['address']}</div>'
            }});
            infowindow.open(map, marker);
        </script>
        """
        
        import streamlit.components.v1 as components
        components.html(single_map_html, height=420)
        
    else:
        st.info("👆 사이드바에서 참석자를 추가하시거나 '샘플 데이터 추가' 버튼을 클릭해보세요!")
        
        # 사용법 안내
        st.markdown("### 📖 사용법")
        st.markdown("""
        1. **사이드바**에서 **'샘플 데이터 추가'** 버튼 클릭 (빠른 테스트)
        2. 또는 **직접 참석자 추가**:
           - 이름 입력 → 주소 입력 → 주소 검색 → 참석자 추가
        3. **최소 2명** 이상 등록하면 **중간지점 계산** 및 **맛집 추천**
        4. 지도에서 **마커 클릭**으로 상세 정보 확인
        """)
        
        # 기능 소개
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("""
            #### 🎯 중간지점 계산
            - 모든 참석자의 기하학적 중심점
            - 개별 이동거리 및 시간 계산
            - 최적화된 만남 위치 제안
            """)
        
        with col2:
            st.markdown("""
            #### 🍽️ 맛집 추천
            - 카카오 API 기반 실시간 검색
            - 거리별 정렬 및 필터링
            - 도보 이동시간 계산
            """)
        
        with col3:
            st.markdown("""
            #### 🗺️ 인터랙티브 지도
            - 카카오맵 기반 시각화
            - 클릭으로 상세정보 표시
            - 반응형 디자인
            """)

def main():
    """메인 함수"""
    try:
        # 페이지 설정
        st.set_page_config(
            page_title="카카오맵 데모",
            page_icon="🗺️",
            layout="wide"
        )
        
        # 데모 렌더링
        render_demo()
        
    except Exception as e:
        st.error(f"데모 실행 중 오류가 발생했습니다: {e}")
        
        # 에러 정보 표시
        with st.expander("🔧 에러 상세정보"):
            st.exception(e)

if __name__ == "__main__":
    main()
