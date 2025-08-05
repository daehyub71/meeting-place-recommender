# app/services/session_manager.py

"""
세션 관리 서비스 (간소화 버전)
- 모임 세션 생성, 조회, 수정, 삭제
- 참석자 관리
- 실시간 상태 업데이트
"""

import uuid
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import streamlit as st

class SimpleSessionManager:
    """간단한 세션 관리자 (Streamlit 세션 기반)"""
    
    def __init__(self):
        # Streamlit 세션 상태를 사용하여 데이터 저장
        if 'meeting_sessions' not in st.session_state:
            st.session_state.meeting_sessions = {}
        
        if 'session_counter' not in st.session_state:
            st.session_state.session_counter = 0
    
    def create_session(self, title: str, creator: str, expected_count: int) -> str:
        """새로운 모임 세션 생성"""
        # 세션 ID 생성 (8자리)
        session_id = self._generate_session_id()
        
        # 세션 데이터 생성
        session_data = {
            'session_id': session_id,
            'title': title.strip(),
            'creator': creator.strip(),
            'expected_count': expected_count,
            'created_at': datetime.now(),
            'expires_at': datetime.now() + timedelta(hours=24),
            'status': 'collecting',  # collecting, ready, completed, expired
            'participants': [],
            'conditions': {},
            'share_urls': {
                'direct': f'/join?session={session_id}',
                'kakao': f'/join?session={session_id}&source=kakao'
            }
        }
        
        # 세션 저장
        st.session_state.meeting_sessions[session_id] = session_data
        
        print(f"✅ 새 세션 생성: {session_id} - {title} (생성자: {creator})")
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """세션 조회"""
        if not session_id:
            return None
            
        # 대소문자 구분하지 않고 세션 찾기
        session_id = session_id.upper().strip()
        
        # 정확한 매치 먼저 시도
        if session_id in st.session_state.meeting_sessions:
            session = st.session_state.meeting_sessions[session_id]
        else:
            # 부분 매치 시도 (세션 ID가 포함된 경우)
            found_session = None
            for key, session in st.session_state.meeting_sessions.items():
                if session_id in key.upper() or key.upper() in session_id:
                    found_session = session
                    break
            
            if not found_session:
                print(f"❌ 세션을 찾을 수 없음: {session_id}")
                print(f"   현재 존재하는 세션들: {list(st.session_state.meeting_sessions.keys())}")
                return None
                
            session = found_session
        
        # 만료 확인
        if session['expires_at'] < datetime.now():
            session['status'] = 'expired'
            print(f"⏰ 세션 만료: {session_id}")
        
        return session
    
    def add_participant(self, session_id: str, participant_data: Dict) -> Tuple[bool, str]:
        """참석자 추가"""
        session = self.get_session(session_id)
        if not session:
            return False, "세션을 찾을 수 없습니다"
        
        if session['status'] == 'expired':
            return False, "만료된 세션입니다"
        
        # 참석자 수 확인
        if len(session['participants']) >= session['expected_count']:
            return False, "참석자 수가 초과되었습니다"
        
        # 중복 이름 확인
        existing_names = [p['name'].lower() for p in session['participants']]
        if participant_data['name'].lower() in existing_names:
            return False, f"이미 '{participant_data['name']}' 이름의 참석자가 있습니다"
        
        # 참석자 ID 생성
        participant_id = str(uuid.uuid4())[:8].upper()
        
        # 참석자 데이터 구성
        participant = {
            'id': participant_id,
            'session_id': session_id,
            'name': participant_data['name'],
            'coordinates': participant_data['coordinates'],
            'address': participant_data.get('address', ''),
            'transport_preference': participant_data.get('transport_preference', '대중교통'),
            'phone_number': participant_data.get('phone_number', ''),
            'special_note': participant_data.get('special_note', ''),
            'joined_at': datetime.now(),
            'device_info': participant_data.get('device_info', 'web')
        }
        
        # 참석자 추가
        session['participants'].append(participant)
        
        # 상태 업데이트
        if len(session['participants']) >= session['expected_count']:
            session['status'] = 'ready'
            print(f"🎯 세션 준비 완료: {session_id}")
        
        print(f"👤 참석자 추가: {participant['name']} -> {session_id}")
        return True, "참석자가 성공적으로 추가되었습니다"
    
    def remove_participant(self, session_id: str, participant_id: str) -> Tuple[bool, str]:
        """참석자 제거"""
        session = self.get_session(session_id)
        if not session:
            return False, "세션을 찾을 수 없습니다"
        
        # 참석자 찾기 및 제거
        participant_to_remove = None
        for i, participant in enumerate(session['participants']):
            if participant['id'] == participant_id:
                participant_to_remove = session['participants'].pop(i)
                break
        
        if not participant_to_remove:
            return False, "참석자를 찾을 수 없습니다"
        
        # 상태 업데이트
        if session['status'] == 'ready' and len(session['participants']) < session['expected_count']:
            session['status'] = 'collecting'
        
        print(f"❌ 참석자 제거: {participant_to_remove['name']} <- {session_id}")
        return True, "참석자가 제거되었습니다"
    
    def get_session_status(self, session_id: str) -> Dict:
        """세션 상태 정보 반환"""
        session = self.get_session(session_id)
        if not session:
            return {"error": "세션을 찾을 수 없습니다"}
        
        current_count = len(session['participants'])
        completion_rate = current_count / session['expected_count'] if session['expected_count'] > 0 else 0
        
        return {
            "session_id": session['session_id'],
            "title": session['title'],
            "creator": session['creator'],
            "status": session['status'],
            "total_expected": session['expected_count'],
            "current_count": current_count,
            "completion_rate": completion_rate,
            "is_ready": session['status'] == 'ready',
            "is_expired": session['status'] == 'expired',
            "created_at": session['created_at'].isoformat() if isinstance(session['created_at'], datetime) else str(session['created_at']),
            "expires_at": session['expires_at'].isoformat() if isinstance(session['expires_at'], datetime) else str(session['expires_at']),
            "participants": [
                {
                    "id": p['id'],
                    "name": p['name'],
                    "address": p['address'],
                    "joined_at": p['joined_at'].isoformat() if isinstance(p['joined_at'], datetime) else str(p['joined_at'])
                } for p in session['participants']
            ]
        }
    
    def get_participant_locations(self, session_id: str) -> List[Dict]:
        """참석자 위치 목록 반환"""
        session = self.get_session(session_id)
        if not session:
            return []
        
        return [
            {
                "id": p['id'],
                "name": p['name'],
                "coordinates": p['coordinates'],
                "address": p['address']
            } for p in session['participants']
        ]
    
    def update_session_status(self, session_id: str, status: str) -> bool:
        """세션 상태 업데이트"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        session['status'] = status
        print(f"📊 세션 상태 업데이트: {session_id} -> {status}")
        return True
    
    def delete_session(self, session_id: str) -> bool:
        """세션 삭제"""
        if session_id in st.session_state.meeting_sessions:
            del st.session_state.meeting_sessions[session_id]
            print(f"🗑️ 세션 삭제: {session_id}")
            return True
        return False
    
    def list_all_sessions(self) -> List[Dict]:
        """모든 세션 목록 반환 (디버깅용)"""
        return [
            {
                "session_id": session_id,
                "title": session['title'],
                "status": session['status'],
                "participants": len(session['participants']),
                "expected": session['expected_count']
            }
            for session_id, session in st.session_state.meeting_sessions.items()
        ]
    
    # Private Methods
    
    def _generate_session_id(self) -> str:
        """고유 세션 ID 생성"""
        st.session_state.session_counter += 1
        # 현재 시간 기반 + 카운터를 사용한 8자리 ID
        base = str(uuid.uuid4()).replace('-', '').upper()
        return base[:8]

# 전역 세션 매니저 인스턴스
session_manager = SimpleSessionManager()

def get_session_manager() -> SimpleSessionManager:
    """전역 세션 매니저 인스턴스 반환"""
    return session_manager

# 편의 함수들
def create_session(title: str, creator: str, expected_count: int) -> str:
    """세션 생성 편의 함수"""
    return session_manager.create_session(title, creator, expected_count)

def get_session(session_id: str) -> Optional[Dict]:
    """세션 조회 편의 함수"""
    return session_manager.get_session(session_id)

def add_participant(session_id: str, participant_data: Dict) -> Tuple[bool, str]:
    """참석자 추가 편의 함수"""
    return session_manager.add_participant(session_id, participant_data)
