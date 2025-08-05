"""
실시간 세션 모니터링 컴포넌트
- 세션 상태 표시
- 참석자 목록 관리  
- 실시간 업데이트 기능
- 진행률 표시
"""

import streamlit as st
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import time
import json


class SessionMonitor:
    """세션 모니터링 클래스"""
    
    def __init__(self, session_data: Dict):
        self.session_data = session_data
        self.participants = session_data.get('participants', [])
        self.expected_count = session_data.get('expected_count', 0)
        self.current_count = len(self.participants)
        self.progress = self.current_count / self.expected_count if self.expected_count > 0 else 0
    
    def get_status_emoji(self, status: str) -> str:
        """상태별 이모지 반환"""
        status_emojis = {
            'collecting': '🔄',
            'ready': '✅',
            'completed': '🎯',
            'expired': '⏰'
        }
        return status_emojis.get(status, '❓')
    
    def get_status_color(self, status: str) -> str:
        """상태별 색상 반환"""
        status_colors = {
            'collecting': '#FFC107',  # 노란색
            'ready': '#4CAF50',       # 초록색
            'completed': '#2196F3',   # 파란색
            'expired': '#F44336'      # 빨간색
        }
        return status_colors.get(status, '#9E9E9E')
    
    def is_session_expired(self) -> bool:
        """세션 만료 여부 확인"""
        expires_at = self.session_data.get('expires_at')
        if isinstance(expires_at, str):
            expires_at = datetime.fromisoformat(expires_at.replace('Z', '+00:00'))
        elif not isinstance(expires_at, datetime):
            return False
        
        return datetime.now() > expires_at
    
    def get_time_remaining(self) -> str:
        """남은 시간 문자열 반환"""
        expires_at = self.session_data.get('expires_at')
        if isinstance(expires_at, str):
            expires_at = datetime.fromisoformat(expires_at.replace('Z', '+00:00'))
        elif not isinstance(expires_at, datetime):
            return "알 수 없음"
        
        remaining = expires_at - datetime.now()
        if remaining.total_seconds() <= 0:
            return "만료됨"
        
        hours = int(remaining.total_seconds() // 3600)
        minutes = int((remaining.total_seconds() % 3600) // 60)
        
        if hours > 0:
            return f"{hours}시간 {minutes}분"
        else:
            return f"{minutes}분"


def render_session_status(session_data: Dict, key: str = "session_status") -> None:
    """세션 상태 정보 표시"""
    
    monitor = SessionMonitor(session_data)
    
    # 상태 헤더
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "참석자 현황",
            f"{monitor.current_count}/{monitor.expected_count}",
            delta=f"{monitor.current_count}명 참여"
        )
    
    with col2:
        st.metric(
            "진행률",
            f"{monitor.progress*100:.0f}%",
            delta="완료" if monitor.progress >= 1.0 else "진행 중"
        )
    
    with col3:
        time_remaining = monitor.get_time_remaining()
        st.metric(
            "남은 시간",
            time_remaining,
            delta="만료" if time_remaining == "만료됨" else None
        )
    
    with col4:
        status = session_data.get('status', 'collecting')
        status_emoji = monitor.get_status_emoji(status)
        st.metric(
            "상태",
            status,
            delta=status_emoji
        )
    
    # 진행률 바
    progress_color = monitor.get_status_color(session_data.get('status', 'collecting'))
    
    # CSS로 진행률 바 색상 변경
    st.markdown(f"""
    <style>
    .stProgress > div > div > div > div {{
        background-color: {progress_color};
    }}
    </style>
    """, unsafe_allow_html=True)
    
    st.progress(monitor.progress)
    
    # 상태 메시지
    if monitor.progress >= 1.0:
        st.success("🎉 모든 참석자가 위치를 선택했습니다! 장소 추천을 시작할 수 있습니다.")
    elif monitor.is_session_expired():
        st.error("⏰ 세션이 만료되었습니다. 새로운 모임을 생성해주세요.")
    else:
        remaining_count = monitor.expected_count - monitor.current_count
        st.info(f"⏳ {remaining_count}명이 더 위치를 선택해야 합니다.")


def render_session_info_card(session_data: Dict) -> None:
    """세션 기본 정보 카드"""
    
    with st.container():
        st.markdown("""
        <div style="
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 1.5rem;
            border-radius: 10px;
            margin: 1rem 0;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        ">
        """, unsafe_allow_html=True)
        
        col_info1, col_info2, col_info3 = st.columns(3)
        
        with col_info1:
            st.markdown(f"**📋 모임 제목**")
            st.markdown(f"# {session_data.get('title', 'N/A')}")
            st.markdown(f"**👤 생성자**: {session_data.get('creator', 'N/A')}")
        
        with col_info2:
            st.markdown(f"**🆔 세션 ID**")
            st.markdown(f"# `{session_data.get('session_id', 'N/A')}`")
            created_at = session_data.get('created_at')
            if isinstance(created_at, datetime):
                st.markdown(f"**📅 생성일**: {created_at.strftime('%Y-%m-%d %H:%M')}")
            elif isinstance(created_at, str):
                st.markdown(f"**📅 생성일**: {created_at}")
        
        with col_info3:
            monitor = SessionMonitor(session_data)
            st.markdown(f"**📊 참여 현황**")
            st.markdown(f"# {monitor.current_count}/{monitor.expected_count}")
            st.markdown(f"**⏰ 남은 시간**: {monitor.get_time_remaining()}")
        
        st.markdown("</div>", unsafe_allow_html=True)


def render_participant_list(
    session_data: Dict, 
    show_details: bool = True,
    allow_actions: bool = False
) -> None:
    """참석자 목록 표시"""
    
    participants = session_data.get('participants', [])
    
    if not participants:
        st.info("아직 참석한 사람이 없습니다.")
        return
    
    st.markdown(f"### 👥 참석자 목록 ({len(participants)}명)")
    
    for i, participant in enumerate(participants, 1):
        transport_icon = get_transport_icon(participant.get('transport_preference', '대중교통'))
        
        # 참석자 카드
        with st.expander(
            f"{i}. {transport_icon} {participant['name']} ({participant.get('transport_preference', '미설정')})", 
            expanded=False
        ):
            if show_details:
                render_participant_detail_card(participant, i, allow_actions)
            else:
                render_participant_summary_card(participant)


def render_participant_detail_card(participant: Dict, index: int, allow_actions: bool = False) -> None:
    """참석자 상세 정보 카드"""
    
    col_detail1, col_detail2 = st.columns(2)
    
    with col_detail1:
        st.markdown("**📍 위치 정보**")
        st.write(f"**주소**: {participant.get('address', '주소 정보 없음')}")
        st.write(f"**교통수단**: {participant.get('transport_preference', '미설정')}")
        
        coordinates = participant.get('coordinates', {})
        if coordinates:
            st.code(f"위도: {coordinates.get('lat', 0):.6f}, 경도: {coordinates.get('lng', 0):.6f}")
    
    with col_detail2:
        st.markdown("**👤 개인 정보**")
        
        joined_at = participant.get('joined_at')
        if isinstance(joined_at, datetime):
            st.write(f"**⏰ 참여 시간**: {joined_at.strftime('%Y-%m-%d %H:%M:%S')}")
        elif isinstance(joined_at, str):
            st.write(f"**⏰ 참여 시간**: {joined_at}")
        
        if participant.get('phone_number'):
            st.write(f"**📞 연락처**: {participant['phone_number']}")
        
        st.write(f"**📱 기기**: {participant.get('device_info', 'unknown')}")
    
    # 특별 정보
    if participant.get('special_note'):
        st.markdown("**📝 특별사항**")
        st.info(participant['special_note'])
    
    # 고급 정보 (있는 경우)
    advanced_info = []
    if participant.get('dietary_restrictions'):
        advanced_info.append(f"🥗 식이제한: {', '.join(participant['dietary_restrictions'])}")
    
    if participant.get('accessibility_needs'):
        advanced_info.append(f"♿ 접근성: {', '.join(participant['accessibility_needs'])}")
    
    if participant.get('max_travel_time'):
        advanced_info.append(f"⏱ 최대 이동시간: {participant['max_travel_time']}분")
    
    if advanced_info:
        with st.expander("🔧 추가 정보", expanded=False):
            for info in advanced_info:
                st.write(f"• {info}")
    
    # 액션 버튼들 (권한이 있는 경우)
    if allow_actions:
        col_action1, col_action2, col_action3 = st.columns(3)
        
        with col_action1:
            if st.button(f"📞 연락", key=f"contact_{index}"):
                phone = participant.get('phone_number')
                if phone:
                    st.success(f"📞 {phone}")
                else:
                    st.warning("연락처 정보가 없습니다.")
        
        with col_action2:
            if st.button(f"📍 위치 보기", key=f"location_{index}"):
                st.session_state[f'show_participant_location_{index}'] = True
        
        with col_action3:
            if st.button(f"❌ 제외", key=f"remove_{index}", type="secondary"):
                st.session_state[f'confirm_remove_{index}'] = True


def render_participant_summary_card(participant: Dict) -> None:
    """참석자 요약 정보 카드"""
    
    col_sum1, col_sum2, col_sum3 = st.columns(3)
    
    with col_sum1:
        st.write(f"**주소**: {participant.get('address', '주소 정보 없음')[:30]}...")
    
    with col_sum2:
        st.write(f"**교통수단**: {participant.get('transport_preference', '미설정')}")
    
    with col_sum3:
        joined_at = participant.get('joined_at')
        if isinstance(joined_at, datetime):
            st.write(f"**참여**: {joined_at.strftime('%H:%M')}")
        else:
            st.write(f"**참여**: 정보 없음")


def render_progress_indicator(
    current: int, 
    total: int, 
    label: str = "진행률",
    show_percentage: bool = True
) -> None:
    """진행률 표시기"""
    
    progress = current / total if total > 0 else 0
    
    col_prog1, col_prog2 = st.columns([3, 1])
    
    with col_prog1:
        st.progress(progress)
    
    with col_prog2:
        if show_percentage:
            st.metric(label, f"{progress*100:.0f}%")
        else:
            st.metric(label, f"{current}/{total}")
    
    # 상태 메시지
    if progress >= 1.0:
        st.success(f"✅ {label} 완료!")
    elif progress >= 0.5:
        st.info(f"🔄 {label} 진행 중... ({current}/{total})")
    else:
        st.warning(f"⏳ {label} 시작 단계 ({current}/{total})")


def render_auto_refresh(
    refresh_interval: int = 30,
    key: str = "auto_refresh"
) -> None:
    """자동 새로고침 기능"""
    
    st.markdown("### 🔄 실시간 업데이트")
    
    col_refresh1, col_refresh2, col_refresh3 = st.columns(3)
    
    with col_refresh1:
        if st.button("🔄 지금 새로고침", use_container_width=True, key=f"{key}_manual"):
            st.rerun()
    
    with col_refresh2:
        auto_refresh = st.checkbox(
            f"자동 새로고침 ({refresh_interval}초)", 
            value=False,
            key=f"{key}_auto"
        )
        
        if auto_refresh:
            # 자동 새로고침 구현
            placeholder = st.empty()
            
            for seconds in range(refresh_interval, 0, -1):
                placeholder.info(f"⏳ {seconds}초 후 자동 새로고침...")
                time.sleep(1)
            
            placeholder.empty()
            st.rerun()
    
    with col_refresh3:
        last_update = datetime.now().strftime("%H:%M:%S")
        st.info(f"마지막 업데이트: {last_update}")


def render_session_timeline(session_data: Dict) -> None:
    """세션 타임라인 표시"""
    
    st.markdown("### 📅 모임 진행 타임라인")
    
    created_at = session_data.get('created_at')
    expires_at = session_data.get('expires_at')
    participants = session_data.get('participants', [])
    
    timeline_events = []
    
    # 모임 생성 이벤트
    if isinstance(created_at, datetime):
        timeline_events.append({
            'time': created_at,
            'event': '🎯 모임 생성',
            'description': f"{session_data.get('creator', 'Unknown')}님이 모임을 생성했습니다."
        })
    
    # 참석자 참여 이벤트들
    for participant in participants:
        joined_at = participant.get('joined_at')
        if isinstance(joined_at, datetime):
            timeline_events.append({
                'time': joined_at,
                'event': '👥 참석자 참여',
                'description': f"{participant['name']}님이 참석했습니다."
            })
    
    # 만료 시간 이벤트
    if isinstance(expires_at, datetime):
        timeline_events.append({
            'time': expires_at,
            'event': '⏰ 세션 만료',
            'description': '세션이 만료됩니다.'
        })
    
    # 시간순 정렬
    timeline_events.sort(key=lambda x: x['time'])
    
    # 타임라인 표시
    for i, event in enumerate(timeline_events):
        is_future = event['time'] > datetime.now()
        
        col_time, col_event = st.columns([1, 3])
        
        with col_time:
            time_str = event['time'].strftime('%m-%d %H:%M')
            if is_future:
                st.markdown(f"**{time_str}** 🔮")
            else:
                st.markdown(f"**{time_str}** ✅")
        
        with col_event:
            if is_future:
                st.info(f"{event['event']}: {event['description']}")
            else:
                st.success(f"{event['event']}: {event['description']}")
        
        # 구분선 (마지막 제외)
        if i < len(timeline_events) - 1:
            st.markdown("---")


def render_session_statistics(session_data: Dict) -> None:
    """세션 통계 정보"""
    
    participants = session_data.get('participants', [])
    
    if not participants:
        st.info("참석자가 없어 통계를 표시할 수 없습니다.")
        return
    
    st.markdown("### 📊 참석자 통계")
    
    # 교통수단 통계
    transport_stats = {}
    for participant in participants:
        transport = participant.get('transport_preference', '미설정')
        transport_stats[transport] = transport_stats.get(transport, 0) + 1
    
    col_stat1, col_stat2 = st.columns(2)
    
    with col_stat1:
        st.markdown("**🚇 교통수단 분포**")
        for transport, count in transport_stats.items():
            icon = get_transport_icon(transport)
            percentage = count / len(participants) * 100
            st.write(f"{icon} {transport}: {count}명 ({percentage:.0f}%)")
    
    with col_stat2:
        st.markdown("**⏰ 참여 시간 분포**")
        
        # 시간대별 참여 분포
        hour_stats = {}
        for participant in participants:
            joined_at = participant.get('joined_at')
            if isinstance(joined_at, datetime):
                hour = joined_at.hour
                if 6 <= hour < 12:
                    period = "오전"
                elif 12 <= hour < 18:
                    period = "오후"
                elif 18 <= hour < 24:
                    period = "저녁"
                else:
                    period = "새벽"
                
                hour_stats[period] = hour_stats.get(period, 0) + 1
        
        for period, count in hour_stats.items():
            percentage = count / len(participants) * 100
            st.write(f"{period}: {count}명 ({percentage:.0f}%)")


def render_session_health_check(session_data: Dict) -> None:
    """세션 건강 상태 체크"""
    
    st.markdown("### 🏥 세션 건강 상태")
    
    health_issues = []
    health_score = 100
    
    # 만료 시간 체크
    monitor = SessionMonitor(session_data)
    if monitor.is_session_expired():
        health_issues.append("⏰ 세션이 만료되었습니다")
        health_score -= 50
    
    # 참석자 수 체크
    if monitor.current_count < 2:
        health_issues.append("👥 최소 참석자 수(2명) 미달")
        health_score -= 30
    
    # 진행률 체크
    if monitor.progress < 0.5:
        health_issues.append("📊 참여 진행률이 50% 미만입니다")
        health_score -= 20
    
    # 건강 상태 표시
    col_health1, col_health2 = st.columns([1, 2])
    
    with col_health1:
        if health_score >= 80:
            st.success(f"💚 건강 점수: {health_score}점")
        elif health_score >= 60:
            st.warning(f"💛 건강 점수: {health_score}점")
        else:
            st.error(f"❤️ 건강 점수: {health_score}점")
    
    with col_health2:
        if health_issues:
            st.markdown("**⚠️ 발견된 문제점:**")
            for issue in health_issues:
                st.write(f"• {issue}")
        else:
            st.success("✅ 모든 상태가 정상입니다!")


# 유틸리티 함수들
def get_transport_icon(transport_mode: str) -> str:
    """교통수단별 아이콘 반환"""
    icons = {
        '대중교통': '🚇',
        '자가용': '🚗',
        '도보': '🚶', 
        '택시/카풀': '🚕'
    }
    return icons.get(transport_mode, '📍')


def format_time_remaining(expires_at) -> str:
    """남은 시간 포맷팅"""
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at.replace('Z', '+00:00'))
    elif not isinstance(expires_at, datetime):
        return "알 수 없음"
    
    remaining = expires_at - datetime.now()
    if remaining.total_seconds() <= 0:
        return "만료됨"
    
    days = remaining.days
    hours = int(remaining.seconds // 3600)
    minutes = int((remaining.seconds % 3600) // 60)
    
    if days > 0:
        return f"{days}일 {hours}시간"
    elif hours > 0:
        return f"{hours}시간 {minutes}분"
    else:
        return f"{minutes}분"


def get_session_status_color(status: str) -> str:
    """세션 상태별 색상 반환"""
    colors = {
        'collecting': '#FFC107',
        'ready': '#4CAF50', 
        'completed': '#2196F3',
        'expired': '#F44336'
    }
    return colors.get(status, '#9E9E9E')


def calculate_completion_rate(current: int, expected: int) -> float:
    """완료율 계산"""
    return current / expected if expected > 0 else 0.0


def is_session_ready_for_recommendation(session_data: Dict) -> bool:
    """추천 시작 가능 여부 확인"""
    participants = session_data.get('participants', [])
    expected_count = session_data.get('expected_count', 0)
    
    # 최소 2명 이상, 전체 참석자의 50% 이상 참여 시 가능
    return len(participants) >= 2 and len(participants) >= expected_count * 0.5
