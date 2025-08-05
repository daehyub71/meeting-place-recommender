"""
공유 버튼 컴포넌트
- 다양한 플랫폼 공유 기능
- 카카오톡, 라인, 이메일, URL 복사
- 맞춤형 공유 메시지 생성
- 공유 통계 및 추적
"""

import streamlit as st
from typing import Dict, List, Optional, Any
import json
import urllib.parse
from datetime import datetime


class ShareManager:
    """공유 관리 클래스"""
    
    def __init__(self):
        self.share_platforms = {
            'kakao': {
                'name': '카카오톡',
                'icon': '💬',
                'color': '#FEE500',
                'text_color': 'black'
            },
            'line': {
                'name': '라인',
                'icon': '💬',
                'color': '#00B900',
                'text_color': 'white'
            },
            'band': {
                'name': '네이버 밴드',
                'icon': '🎵',
                'color': '#00C73C',
                'text_color': 'white'
            },
            'email': {
                'name': '이메일',
                'icon': '📧',
                'color': '#1DA1F2',
                'text_color': 'white'
            },
            'sms': {
                'name': '문자메시지',
                'icon': '💬',
                'color': '#4CAF50',
                'text_color': 'white'
            },
            'clipboard': {
                'name': 'URL 복사',
                'icon': '📋',
                'color': '#6C757D',
                'text_color': 'white'
            }
        }
    
    def generate_share_url(self, content_type: str, content_id: str, utm_source: str = None) -> str:
        """공유 URL 생성"""
        base_url = "https://your-app.streamlit.app"
        
        url_mappings = {
            'meeting': f"{base_url}/join/{content_id}",
            'results': f"{base_url}/results/{content_id}",
            'dashboard': f"{base_url}/dashboard/{content_id}"
        }
        
        url = url_mappings.get(content_type, base_url)
        
        if utm_source:
            url += f"?utm_source={utm_source}&utm_medium=social&utm_campaign=share"
        
        return url
    
    def create_share_message(self, message_type: str, data: Dict) -> Dict[str, str]:
        """공유 메시지 생성"""
        
        if message_type == 'meeting_invite':
            return self._create_meeting_invite_message(data)
        elif message_type == 'results_share':
            return self._create_results_share_message(data)
        elif message_type == 'dashboard_share':
            return self._create_dashboard_share_message(data)
        else:
            return self._create_default_message(data)
    
    def _create_meeting_invite_message(self, data: Dict) -> Dict[str, str]:
        """모임 초대 메시지 생성"""
        title = data.get('title', '모임')
        creator = data.get('creator', '누군가')
        expected_count = data.get('expected_count', 0)
        share_url = data.get('share_url', '')
        
        return {
            'title': f"{title} 모임에 초대합니다!",
            'description': f"{creator}님이 생성한 모임입니다. 지도에서 출발지를 선택해주세요!",
            'message': f"""
🎯 {title} 모임 초대

👤 생성자: {creator}
👥 예상 참석자: {expected_count}명

📍 지도에서 출발지를 선택하여 참석해주세요!

{share_url}

#모임 #장소추천 #모임계획
            """.strip(),
            'url': share_url
        }
    
    def _create_results_share_message(self, data: Dict) -> Dict[str, str]:
        """추천 결과 공유 메시지 생성"""
        title = data.get('title', '모임')
        places = data.get('places', [])
        participants_count = data.get('participants_count', 0)
        share_url = data.get('share_url', '')
        
        message = f"""
🏆 {title} 모임 장소 추천 결과

👥 참석자: {participants_count}명
🏅 추천 장소 TOP {len(places)}:

"""
        
        for i, place in enumerate(places[:3], 1):  # 상위 3개만
            message += f"{i}. {place.get('name', 'N/A')} ({place.get('category', 'N/A')})\n"
            message += f"   ⭐ {place.get('rating', 0)}/5.0 | 📍 {place.get('distance', 0)}m\n"
            message += f"   💰 {place.get('price_range', 'N/A')}\n\n"
        
        message += f"자세한 정보: {share_url}\n\n"
        message += "#모임결과 #장소추천 #맛집"
        
        return {
            'title': f"{title} 모임 장소 추천 결과",
            'description': f"상위 {len(places)}개 장소가 추천되었습니다!",
            'message': message,
            'url': share_url
        }
    
    def _create_dashboard_share_message(self, data: Dict) -> Dict[str, str]:
        """대시보드 공유 메시지 생성"""
        title = data.get('title', '모임')
        participants_count = data.get('participants_count', 0)
        expected_count = data.get('expected_count', 0)
        progress = participants_count / expected_count * 100 if expected_count > 0 else 0
        share_url = data.get('share_url', '')
        
        return {
            'title': f"{title} 모임 현황",
            'description': f"현재 {participants_count}/{expected_count}명 참석 ({progress:.0f}%)",
            'message': f"""
📊 {title} 모임 현황

👥 참석 현황: {participants_count}/{expected_count}명 ({progress:.0f}%)
📈 실시간 모니터링 가능

{share_url}

#모임현황 #실시간모니터링
            """.strip(),
            'url': share_url
        }
    
    def _create_default_message(self, data: Dict) -> Dict[str, str]:
        """기본 공유 메시지"""
        return {
            'title': "모임 장소 추천기",
            'description': "참석자들의 위치를 기반으로 최적의 모임 장소를 추천합니다!",
            'message': f"""
📍 모임 장소 추천기

참석자들의 위치를 기반으로 최적의 모임 장소를 추천해드립니다!

{data.get('share_url', 'https://your-app.streamlit.app')}

#모임계획 #장소추천 #편리한모임
            """.strip(),
            'url': data.get('share_url', 'https://your-app.streamlit.app')
        }


def render_share_buttons(
    share_data: Dict,
    message_type: str = 'meeting_invite',
    layout: str = 'horizontal',
    platforms: List[str] = None,
    key_prefix: str = "share"
) -> None:
    """공유 버튼들 렌더링"""
    
    if platforms is None:
        platforms = ['kakao', 'line', 'band', 'email', 'clipboard']
    
    share_manager = ShareManager()
    share_message = share_manager.create_share_message(message_type, share_data)
    
    st.markdown("### 📤 공유하기")
    
    if layout == 'horizontal':
        # 가로 배치
        cols = st.columns(len(platforms))
        for i, platform in enumerate(platforms):
            with cols[i]:
                render_share_button(platform, share_message, share_manager, f"{key_prefix}_{i}")
    
    elif layout == 'vertical':
        # 세로 배치
        for i, platform in enumerate(platforms):
            render_share_button(platform, share_message, share_manager, f"{key_prefix}_{i}")
    
    elif layout == 'grid':
        # 격자 배치 (2x3 등)
        rows = (len(platforms) + 2) // 3  # 3열 기준
        for row in range(rows):
            cols = st.columns(3)
            for col in range(3):
                idx = row * 3 + col
                if idx < len(platforms):
                    with cols[col]:
                        render_share_button(platforms[idx], share_message, share_manager, f"{key_prefix}_{idx}")


def render_share_button(
    platform: str, 
    share_message: Dict, 
    share_manager: ShareManager,
    key: str
) -> None:
    """개별 공유 버튼 렌더링"""
    
    platform_info = share_manager.share_platforms.get(platform, {})
    
    if platform == 'kakao':
        render_kakao_share(share_message, key)
    elif platform == 'line':
        render_line_share(share_message, key)
    elif platform == 'band':
        render_band_share(share_message, key)
    elif platform == 'email':
        render_email_share(share_message, key)
    elif platform == 'sms':
        render_sms_share(share_message, key)
    elif platform == 'clipboard':
        render_clipboard_copy(share_message, key)
    else:
        # 기본 버튼
        st.button(
            f"{platform_info.get('icon', '📤')} {platform_info.get('name', platform)}",
            key=key,
            use_container_width=True
        )


def render_kakao_share(share_message: Dict, key: str) -> None:
    """카카오톡 공유 버튼"""
    
    kakao_data = {
        "title": share_message['title'],
        "description": share_message['description'],
        "shareUrl": share_message['url']
    }
    
    st.markdown(f"""
    <div onclick="shareToKakaoTalk({json.dumps(kakao_data)})" 
         style="
            background: #FEE500; 
            color: black; 
            padding: 10px; 
            border-radius: 5px; 
            text-align: center; 
            cursor: pointer; 
            user-select: none;
            font-weight: bold;
            margin: 5px 0;
            border: none;
            transition: all 0.3s ease;
         "
         onmouseover="this.style.transform='translateY(-2px)'; this.style.boxShadow='0 4px 8px rgba(0,0,0,0.2)';"
         onmouseout="this.style.transform='translateY(0px)'; this.style.boxShadow='none';">
        💬 카카오톡 공유
    </div>
    """, unsafe_allow_html=True)


def render_line_share(share_message: Dict, key: str) -> None:
    """라인 공유 버튼"""
    
    line_url = f"https://social-plugins.line.me/lineit/share"
    params = {
        'url': share_message['url'],
        'text': share_message['title']
    }
    
    full_url = f"{line_url}?{urllib.parse.urlencode(params)}"
    
    st.markdown(f"""
    <a href="{full_url}" target="_blank" style="text-decoration: none;">
        <div style="
            background: #00B900; 
            color: white; 
            padding: 10px; 
            border-radius: 5px; 
            text-align: center; 
            cursor: pointer;
            font-weight: bold;
            margin: 5px 0;
            transition: all 0.3s ease;
        "
        onmouseover="this.style.transform='translateY(-2px)'; this.style.boxShadow='0 4px 8px rgba(0,0,0,0.2)';"
        onmouseout="this.style.transform='translateY(0px)'; this.style.boxShadow='none';">
            💬 라인 공유
        </div>
    </a>
    """, unsafe_allow_html=True)


def render_band_share(share_message: Dict, key: str) -> None:
    """네이버 밴드 공유 버튼"""
    
    band_url = "https://band.us/plugin/share"
    params = {
        'body': share_message['message'][:200] + "...",  # 200자 제한
        'route': share_message['url']
    }
    
    full_url = f"{band_url}?{urllib.parse.urlencode(params)}"
    
    st.markdown(f"""
    <a href="{full_url}" target="_blank" style="text-decoration: none;">
        <div style="
            background: #00C73C; 
            color: white; 
            padding: 10px; 
            border-radius: 5px; 
            text-align: center; 
            cursor: pointer;
            font-weight: bold;
            margin: 5px 0;
            transition: all 0.3s ease;
        "
        onmouseover="this.style.transform='translateY(-2px)'; this.style.boxShadow='0 4px 8px rgba(0,0,0,0.2)';"
        onmouseout="this.style.transform='translateY(0px)'; this.style.boxShadow='none';">
            🎵 네이버 밴드
        </div>
    </a>
    """, unsafe_allow_html=True)


def render_email_share(share_message: Dict, key: str) -> None:
    """이메일 공유 버튼"""
    
    params = {
        'subject': share_message['title'],
        'body': share_message['message']
    }
    
    email_url = f"mailto:?{urllib.parse.urlencode(params)}"
    
    st.markdown(f"""
    <a href="{email_url}" style="text-decoration: none;">
        <div style="
            background: #1DA1F2; 
            color: white; 
            padding: 10px; 
            border-radius: 5px; 
            text-align: center; 
            cursor: pointer;
            font-weight: bold;
            margin: 5px 0;
            transition: all 0.3s ease;
        "
        onmouseover="this.style.transform='translateY(-2px)'; this.style.boxShadow='0 4px 8px rgba(0,0,0,0.2)';"
        onmouseout="this.style.transform='translateY(0px)'; this.style.boxShadow='none';">
            📧 이메일 공유
        </div>
    </a>
    """, unsafe_allow_html=True)


def render_sms_share(share_message: Dict, key: str) -> None:
    """SMS 공유 버튼"""
    
    sms_text = f"{share_message['title']} {share_message['url']}"
    sms_url = f"sms:?body={urllib.parse.quote(sms_text)}"
    
    st.markdown(f"""
    <a href="{sms_url}" style="text-decoration: none;">
        <div style="
            background: #4CAF50; 
            color: white; 
            padding: 10px; 
            border-radius: 5px; 
            text-align: center; 
            cursor: pointer;
            font-weight: bold;
            margin: 5px 0;
            transition: all 0.3s ease;
        "
        onmouseover="this.style.transform='translateY(-2px)'; this.style.boxShadow='0 4px 8px rgba(0,0,0,0.2)';"
        onmouseout="this.style.transform='translateY(0px)'; this.style.boxShadow='none';">
            💬 문자메시지
        </div>
    </a>
    """, unsafe_allow_html=True)


def render_clipboard_copy(share_message: Dict, key: str) -> None:
    """클립보드 복사 버튼"""
    
    if st.button("📋 URL 복사", key=key, use_container_width=True):
        # JavaScript로 클립보드에 복사
        st.markdown(f"""
        <script>
        navigator.clipboard.writeText('{share_message["url"]}').then(function() {{
            alert('URL이 클립보드에 복사되었습니다!');
        }}, function(err) {{
            console.error('복사 실패: ', err);
            alert('복사에 실패했습니다. 수동으로 복사해주세요: {share_message["url"]}');
        }});
        </script>
        """, unsafe_allow_html=True)
        
        st.success("📋 URL이 클립보드에 복사되었습니다!")
        
        # 폴백으로 URL 표시
        st.code(share_message['url'])


def render_social_share(
    title: str,
    description: str,
    url: str,
    platforms: List[str] = None,
    key_prefix: str = "social"
) -> None:
    """소셜 미디어 공유 (간편 버전)"""
    
    if platforms is None:
        platforms = ['kakao', 'line', 'band']
    
    share_data = {
        'title': title,
        'description': description,
        'share_url': url
    }
    
    render_share_buttons(
        share_data=share_data,
        message_type='default',
        platforms=platforms,
        key_prefix=key_prefix
    )


def render_share_preview(share_message: Dict) -> None:
    """공유 메시지 미리보기"""
    
    st.markdown("### 📋 공유 메시지 미리보기")
    
    with st.expander("미리보기", expanded=True):
        col_preview1, col_preview2 = st.columns([2, 1])
        
        with col_preview1:
            st.markdown(f"**제목**: {share_message['title']}")
            st.markdown(f"**설명**: {share_message['description']}")
            
            st.markdown("**메시지 내용**:")
            st.text_area(
                "공유될 메시지",
                share_message['message'],
                height=200,
                disabled=True
            )
        
        with col_preview2:
            st.markdown("**공유 링크**")
            st.code(share_message['url'])
            
            # QR 코드 생성 (선택사항)
            if st.button("📱 QR 코드 생성"):
                try:
                    import qrcode
                    from io import BytesIO
                    import base64
                    
                    qr = qrcode.QRCode(version=1, box_size=10, border=5)
                    qr.add_data(share_message['url'])
                    qr.make(fit=True)
                    
                    img = qr.make_image(fill_color="black", back_color="white")
                    
                    buffer = BytesIO()
                    img.save(buffer, format='PNG')
                    buffer.seek(0)
                    
                    st.image(buffer, caption="QR 코드로 공유하기", width=200)
                
                except ImportError:
                    st.info("QR 코드 생성을 위해 qrcode 패키지가 필요합니다.")


def render_share_statistics() -> None:
    """공유 통계 표시"""
    
    # 세션에서 공유 통계 가져오기
    share_stats = st.session_state.get('share_statistics', {})
    
    if not share_stats:
        st.info("아직 공유 통계가 없습니다.")
        return
    
    st.markdown("### 📊 공유 통계")
    
    col_stat1, col_stat2, col_stat3 = st.columns(3)
    
    with col_stat1:
        total_shares = sum(share_stats.values())
        st.metric("총 공유 수", total_shares)
    
    with col_stat2:
        most_used_platform = max(share_stats.items(), key=lambda x: x[1]) if share_stats else ("없음", 0)
        st.metric("가장 많이 사용된 플랫폼", most_used_platform[0])
    
    with col_stat3:
        platforms_used = len([k for k, v in share_stats.items() if v > 0])
        st.metric("사용된 플랫폼 수", platforms_used)
    
    # 플랫폼별 상세 통계
    st.markdown("**플랫폼별 공유 수**")
    for platform, count in share_stats.items():
        if count > 0:
            percentage = count / total_shares * 100 if total_shares > 0 else 0
            st.write(f"• {platform}: {count}회 ({percentage:.1f}%)")


def copy_to_clipboard(text: str, success_message: str = "클립보드에 복사되었습니다!") -> None:
    """클립보드 복사 함수"""
    
    # JavaScript를 사용한 클립보드 복사
    st.markdown(f"""
    <script>
    function copyToClipboard(text) {{
        if (navigator.clipboard && window.isSecureContext) {{
            navigator.clipboard.writeText(text).then(function() {{
                alert('{success_message}');
            }}, function(err) {{
                console.error('복사 실패: ', err);
                fallbackCopyTextToClipboard(text);
            }});
        }} else {{
            fallbackCopyTextToClipboard(text);
        }}
    }}
    
    function fallbackCopyTextToClipboard(text) {{
        const textArea = document.createElement("textarea");
        textArea.value = text;
        textArea.style.top = "0";
        textArea.style.left = "0";
        textArea.style.position = "fixed";
        
        document.body.appendChild(textArea);
        textArea.focus();
        textArea.select();
        
        try {{
            const successful = document.execCommand('copy');
            if (successful) {{
                alert('{success_message}');
            }} else {{
                alert('수동으로 복사해주세요: ' + text);
            }}
        }} catch (err) {{
            console.error('폴백 복사 실패:', err);
            alert('수동으로 복사해주세요: ' + text);
        }}
        
        document.body.removeChild(textArea);
    }}
    
    copyToClipboard('{text}');
    </script>
    """, unsafe_allow_html=True)


def track_share_event(platform: str) -> None:
    """공유 이벤트 추적"""
    
    if 'share_statistics' not in st.session_state:
        st.session_state.share_statistics = {}
    
    current_count = st.session_state.share_statistics.get(platform, 0)
    st.session_state.share_statistics[platform] = current_count + 1
    
    # 공유 이력도 저장
    if 'share_history' not in st.session_state:
        st.session_state.share_history = []
    
    st.session_state.share_history.append({
        'platform': platform,
        'timestamp': datetime.now(),
        'session_id': st.session_state.get('active_session_id', 'unknown')
    })


# 편의 함수들
def quick_share_meeting(session_data: Dict) -> None:
    """모임 빠른 공유"""
    share_data = {
        'title': session_data.get('title', '모임'),
        'creator': session_data.get('creator', '누군가'),
        'expected_count': session_data.get('expected_count', 0),
        'share_url': f"https://your-app.streamlit.app/join/{session_data.get('session_id', '')}"
    }
    
    render_share_buttons(share_data, 'meeting_invite', platforms=['kakao', 'line', 'clipboard'])


def quick_share_results(session_data: Dict, places: List[Dict]) -> None:
    """결과 빠른 공유"""
    share_data = {
        'title': session_data.get('title', '모임'),
        'places': places,
        'participants_count': len(session_data.get('participants', [])),
        'share_url': f"https://your-app.streamlit.app/results/{session_data.get('session_id', '')}"
    }
    
    render_share_buttons(share_data, 'results_share', platforms=['kakao', 'email', 'clipboard'])


def create_shareable_link(content_type: str, content_id: str, utm_source: str = None) -> str:
    """공유 가능한 링크 생성"""
    share_manager = ShareManager()
    return share_manager.generate_share_url(content_type, content_id, utm_source)


def generate_share_image(title: str, description: str) -> None:
    """공유용 이미지 생성 (미구현 - 향후 확장)"""
    st.info("공유용 이미지 생성 기능은 향후 추가될 예정입니다.")
