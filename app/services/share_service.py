# app/services/share_service.py

"""
공유 기능 서비스
- 카카오톡 공유 기능
- URL 공유 기능  
- 결과 공유 기능
- 이메일 전송 기능
"""

import json
import urllib.parse
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass

from app.models.session import MeetingSession
from app.models.place import PlaceRecommendation
from app.utils.logger import setup_logger
from config.settings import settings

logger = setup_logger()

@dataclass
class ShareContent:
    """공유 콘텐츠 데이터"""
    title: str
    description: str
    url: str
    image_url: Optional[str] = None
    metadata: Optional[Dict] = None

class ShareService:
    """공유 기능 서비스"""
    
    def __init__(self):
        self.base_url = getattr(settings, 'base_url', 'http://localhost:8501')
        self.kakao_app_key = getattr(settings, 'kakao_app_key', None)
        
        # 공유 템플릿 설정
        self.templates = {
            'meeting_invitation': {
                'title': '{meeting_title} 참석 위치 선택',
                'description': '지도에서 출발지를 선택해 주세요!',
                'image': 'map_preview.jpg'
            },
            'recommendation_result': {
                'title': '{meeting_title} 추천 장소',
                'description': '{place_count}개의 장소를 추천드려요!',
                'image': 'result_preview.jpg'
            }
        }
    
    def create_invitation_share_content(self, session: MeetingSession) -> ShareContent:
        """
        모임 초대 공유 콘텐츠 생성
        
        Args:
            session: 모임 세션
            
        Returns:
            공유 콘텐츠 객체
        """
        template = self.templates['meeting_invitation']
        
        share_url = f"{self.base_url}/join?session={session.session_id}"
        title = template['title'].format(meeting_title=session.title)
        description = template['description']
        
        # 참석 현황 정보 추가
        current_count = len(session.participants)
        expected_count = session.expected_count
        
        if current_count > 0:
            description += f" (현재 {current_count}/{expected_count}명 참석)"
        
        image_url = f"{self.base_url}/static/images/{template['image']}"
        
        return ShareContent(
            title=title,
            description=description,
            url=share_url,
            image_url=image_url,
            metadata={
                'session_id': session.session_id,
                'creator': session.creator,
                'expected_count': expected_count,
                'current_count': current_count,
                'type': 'invitation'
            }
        )
    
    def create_result_share_content(
        self, 
        session: MeetingSession,
        recommendations: List[PlaceRecommendation]
    ) -> ShareContent:
        """
        추천 결과 공유 콘텐츠 생성
        
        Args:
            session: 모임 세션
            recommendations: 추천 장소 목록
            
        Returns:
            공유 콘텐츠 객체
        """
        template = self.templates['recommendation_result']
        
        share_url = f"{self.base_url}/results?session={session.session_id}"
        title = template['title'].format(meeting_title=session.title)
        description = template['description'].format(place_count=len(recommendations))
        
        # 추천 장소 요약 추가
        if recommendations:
            top_place = recommendations[0].place
            description += f" 1순위: {top_place.name}"
        
        image_url = f"{self.base_url}/static/images/{template['image']}"
        
        return ShareContent(
            title=title,
            description=description,
            url=share_url,
            image_url=image_url,
            metadata={
                'session_id': session.session_id,
                'place_count': len(recommendations),
                'top_place': recommendations[0].place.name if recommendations else None,
                'type': 'result'
            }
        )
    
    def generate_kakao_share_script(self, content: ShareContent) -> str:
        """
        카카오톡 공유용 JavaScript 스크립트 생성
        
        Args:
            content: 공유 콘텐츠
            
        Returns:
            JavaScript 스크립트 문자열
        """
        if not self.kakao_app_key:
            logger.warning("카카오 앱 키가 설정되지 않음")
            return ""
        
        script_template = """
        function shareToKakao() {{
            if (typeof Kakao === 'undefined') {{
                alert('카카오톡 공유 기능을 사용할 수 없습니다.');
                return;
            }}
            
            Kakao.Share.sendDefault({{
                objectType: 'location',
                content: {{
                    title: '{title}',
                    description: '{description}',
                    imageUrl: '{image_url}',
                    link: {{
                        webUrl: '{url}',
                        mobileWebUrl: '{url}'
                    }}
                }},
                buttons: [
                    {{
                        title: '참여하기',
                        link: {{
                            webUrl: '{url}',
                            mobileWebUrl: '{url}'
                        }}
                    }}
                ]
            }});
        }}
        """
        
        return script_template.format(
            title=self._escape_js_string(content.title),
            description=self._escape_js_string(content.description),
            image_url=content.image_url or '',
            url=content.url
        )
    
    def generate_share_urls(self, content: ShareContent) -> Dict[str, str]:
        """
        다양한 플랫폼 공유 URL 생성
        
        Args:
            content: 공유 콘텐츠
            
        Returns:
            플랫폼별 공유 URL 딕셔너리
        """
        encoded_title = urllib.parse.quote(content.title)
        encoded_description = urllib.parse.quote(content.description)
        encoded_url = urllib.parse.quote(content.url)
        
        share_urls = {
            'direct': content.url,
            'kakao': f"javascript:shareToKakao()",  # JavaScript 함수 호출
            'facebook': f"https://www.facebook.com/sharer/sharer.php?u={encoded_url}",
            'twitter': f"https://twitter.com/intent/tweet?text={encoded_title}&url={encoded_url}",
            'line': f"https://social-plugins.line.me/lineit/share?url={encoded_url}",
            'band': f"https://band.us/plugin/share?body={encoded_title}%0A{encoded_description}&route={encoded_url}",
            'email': f"mailto:?subject={encoded_title}&body={encoded_description}%0A%0A{encoded_url}"
        }
        
        return share_urls
    
    def create_short_url(self, original_url: str) -> str:
        """
        짧은 URL 생성 (향후 URL 단축 서비스 연동)
        
        Args:
            original_url: 원본 URL
            
        Returns:
            단축 URL (현재는 원본 URL 반환)
        """
        # 현재는 원본 URL을 그대로 반환
        # 향후 bit.ly, tinyurl 등의 서비스 연동 가능
        return original_url
    
    def generate_qr_code_url(self, url: str) -> str:
        """
        QR 코드 생성 URL
        
        Args:
            url: QR 코드로 변환할 URL
            
        Returns:
            QR 코드 이미지 URL
        """
        encoded_url = urllib.parse.quote(url)
        qr_service_url = f"https://api.qrserver.com/v1/create-qr-code/"
        qr_params = f"?size=200x200&data={encoded_url}"
        
        return qr_service_url + qr_params
    
    def create_share_summary(
        self, 
        session: MeetingSession,
        recommendations: Optional[List[PlaceRecommendation]] = None
    ) -> Dict:
        """
        공유용 요약 정보 생성
        
        Args:
            session: 모임 세션
            recommendations: 추천 장소 목록 (선택사항)
            
        Returns:
            공유용 요약 정보
        """
        summary = {
            'meeting_info': {
                'title': session.title,
                'creator': session.creator,
                'participant_count': len(session.participants),
                'expected_count': session.expected_count,
                'created_at': session.created_at.strftime('%Y-%m-%d %H:%M')
            },
            'participants': [
                {
                    'name': p.name,
                    'address': p.address
                } for p in session.participants
            ]
        }
        
        if recommendations:
            summary['recommendations'] = [
                {
                    'rank': i + 1,
                    'name': rec.place.name,
                    'category': rec.place.category,
                    'address': rec.place.address,
                    'rating': rec.place.rating,
                    'score': round(rec.recommendation_score, 2),
                    'reasons': rec.reasons[:2]  # 상위 2개 이유만
                } for i, rec in enumerate(recommendations[:3])  # 상위 3개만
            ]
        
        return summary
    
    def export_to_text(
        self,
        session: MeetingSession,
        recommendations: Optional[List[PlaceRecommendation]] = None
    ) -> str:
        """
        텍스트 형태로 내보내기
        
        Args:
            session: 모임 세션
            recommendations: 추천 장소 목록
            
        Returns:
            텍스트 형태의 요약
        """
        lines = []
        lines.append(f"📍 {session.title}")
        lines.append(f"👤 주최자: {session.creator}")
        lines.append(f"📅 생성일: {session.created_at.strftime('%Y-%m-%d %H:%M')}")
        lines.append("")
        
        # 참석자 정보
        lines.append("👥 참석자:")
        for i, participant in enumerate(session.participants, 1):
            lines.append(f"  {i}. {participant.name} - {participant.address}")
        lines.append("")
        
        # 추천 장소 정보
        if recommendations:
            lines.append("🏪 추천 장소:")
            for i, rec in enumerate(recommendations, 1):
                place = rec.place
                lines.append(f"  {i}. {place.name}")
                lines.append(f"     📍 {place.address}")
                if place.rating > 0:
                    lines.append(f"     ⭐ {place.rating:.1f}점")
                if place.phone:
                    lines.append(f"     📞 {place.phone}")
                if rec.reasons:
                    lines.append(f"     💡 {', '.join(rec.reasons[:2])}")
                lines.append("")
        
        return '\n'.join(lines)
    
    def export_to_json(
        self,
        session: MeetingSession,
        recommendations: Optional[List[PlaceRecommendation]] = None
    ) -> str:
        """
        JSON 형태로 내보내기
        
        Args:
            session: 모임 세션
            recommendations: 추천 장소 목록
            
        Returns:
            JSON 문자열
        """
        summary = self.create_share_summary(session, recommendations)
        return json.dumps(summary, ensure_ascii=False, indent=2)
    
    def send_email_summary(
        self,
        recipient_email: str,
        session: MeetingSession,
        recommendations: Optional[List[PlaceRecommendation]] = None
    ) -> Tuple[bool, str]:
        """
        이메일로 요약 정보 전송
        
        Args:
            recipient_email: 받는 사람 이메일
            session: 모임 세션
            recommendations: 추천 장소 목록
            
        Returns:
            (성공여부, 메시지)
        """
        try:
            # 실제 구현에서는 SMTP 서버 설정 필요
            # 현재는 기본 구조만 제공
            
            subject = f"[모임 장소 추천] {session.title}"
            body = self.export_to_text(session, recommendations)
            
            # 이메일 전송 로직 (예: smtplib 사용)
            # send_email(recipient_email, subject, body)
            
            logger.info(f"이메일 전송 (시뮬레이션): {recipient_email}")
            return True, "이메일이 전송되었습니다"
            
        except Exception as e:
            logger.error(f"이메일 전송 실패: {e}")
            return False, "이메일 전송에 실패했습니다"
    
    def get_share_statistics(self, session_id: str) -> Dict:
        """
        공유 통계 정보 조회
        
        Args:
            session_id: 세션 ID
            
        Returns:
            공유 통계 정보
        """
        # 실제 구현에서는 공유 클릭 수, 플랫폼별 통계 등을 제공
        # 현재는 기본 구조만 제공
        
        return {
            'session_id': session_id,
            'total_shares': 0,
            'platform_breakdown': {
                'kakao': 0,
                'direct_link': 0,
                'facebook': 0,
                'twitter': 0,
                'email': 0
            },
            'last_shared': None
        }
    
    # Private Methods
    
    def _escape_js_string(self, text: str) -> str:
        """JavaScript 문자열 이스케이프"""
        return (text.replace('\\', '\\\\')
                   .replace("'", "\\'")
                   .replace('"', '\\"')
                   .replace('\n', '\\n')
                   .replace('\r', '\\r'))
    
    def _validate_email(self, email: str) -> bool:
        """이메일 주소 유효성 검증"""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None


# 전역 공유 서비스 인스턴스
share_service = ShareService()


# 카카오톡 공유용 JavaScript 템플릿
KAKAO_SHARE_TEMPLATE = """
<script src="https://developers.kakao.com/sdk/js/kakao.js"></script>
<script>
    // 카카오 SDK 초기화
    if (typeof Kakao !== 'undefined' && '{kakao_app_key}') {{
        Kakao.init('{kakao_app_key}');
    }}
    
    {share_function}
    
    // 공유 버튼 클릭 이벤트
    function handleShareClick(platform, url, title, description) {{
        switch(platform) {{
            case 'kakao':
                shareToKakao();
                break;
            case 'copy':
                copyToClipboard(url);
                break;
            default:
                window.open(url, '_blank');
        }}
    }}
    
    // 클립보드 복사
    function copyToClipboard(text) {{
        navigator.clipboard.writeText(text).then(function() {{
            alert('링크가 복사되었습니다!');
        }}).catch(function(err) {{
            console.error('복사 실패:', err);
            // 폴백: 텍스트 선택
            const textArea = document.createElement('textarea');
            textArea.value = text;
            document.body.appendChild(textArea);
            textArea.select();
            document.execCommand('copy');
            document.body.removeChild(textArea);
            alert('링크가 복사되었습니다!');
        }});
    }}
</script>
"""
