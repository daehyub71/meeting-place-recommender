/**
 * 카카오톡 공유 기능
 */

// 카카오 SDK 초기화
function initKakaoSDK() {
    if (typeof Kakao !== 'undefined') {
        Kakao.init('bee1c4ce2fc41371e2af10c50fd5abb1'); // 실제 앱키로 교체 필요
        console.log('카카오 SDK 초기화 완료');
        return true;
    }
    console.error('카카오 SDK를 찾을 수 없습니다');
    return false;
}

// 모임 참여 링크 카카오톡 공유
function shareToKakaoTalk(meetingData) {
    if (!initKakaoSDK()) {
        alert('카카오톡 공유 기능을 사용할 수 없습니다');
        return;
    }

    Kakao.Share.sendDefault({
        objectType: 'feed',
        content: {
            title: `${meetingData.title} 모임에 초대합니다`,
            description: `${meetingData.creator}님이 생성한 모임입니다. 지도에서 출발지를 선택해주세요!`,
            imageUrl: 'https://your-domain.com/static/images/meeting_invitation.jpg',
            link: {
                mobileWebUrl: meetingData.shareUrl,
                webUrl: meetingData.shareUrl
            }
        },
        buttons: [
            {
                title: '참석하기',
                link: {
                    mobileWebUrl: meetingData.shareUrl,
                    webUrl: meetingData.shareUrl
                }
            },
            {
                title: '모임 현황 보기',
                link: {
                    mobileWebUrl: meetingData.dashboardUrl,
                    webUrl: meetingData.dashboardUrl
                }
            }
        ],
        success: function(response) {
            console.log('카카오톡 공유 성공:', response);
            alert('카카오톡으로 초대 메시지가 전송되었습니다!');
        },
        fail: function(error) {
            console.error('카카오톡 공유 실패:', error);
            alert('카카오톡 공유에 실패했습니다. 링크를 직접 복사해서 공유해주세요.');
        }
    });
}

// 클립보드 복사 기능
function copyToClipboard(text) {
    if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(function() {
            alert('링크가 클립보드에 복사되었습니다!');
        }, function(err) {
            console.error('클립보드 복사 실패:', err);
            fallbackCopyTextToClipboard(text);
        });
    } else {
        fallbackCopyTextToClipboard(text);
    }
}

// 폴백 클립보드 복사
function fallbackCopyTextToClipboard(text) {
    const textArea = document.createElement("textarea");
    textArea.value = text;
    textArea.style.top = "0";
    textArea.style.left = "0";
    textArea.style.position = "fixed";
    
    document.body.appendChild(textArea);
    textArea.focus();
    textArea.select();
    
    try {
        const successful = document.execCommand('copy');
        if (successful) {
            alert('링크가 클립보드에 복사되었습니다!');
        } else {
            alert(`수동으로 복사해주세요: ${text}`);
        }
    } catch (err) {
        console.error('폴백 복사 실패:', err);
        alert(`수동으로 복사해주세요: ${text}`);
    }
    
    document.body.removeChild(textArea);
}

// 페이지 로드 시 SDK 초기화
document.addEventListener('DOMContentLoaded', function() {
    // 카카오 SDK 스크립트 동적 로드
    if (!document.querySelector('script[src*="kakao"]')) {
        const script = document.createElement('script');
        script.src = 'https://developers.kakao.com/sdk/js/kakao.js';
        script.onload = function() {
            initKakaoSDK();
        };
        document.head.appendChild(script);
    }
});
