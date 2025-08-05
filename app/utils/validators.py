# app/utils/validators.py

"""
데이터 검증 함수들
- 입력값 유효성 검증
- 비즈니스 규칙 검증
"""

import re
from typing import Dict, List, Optional, Tuple
from datetime import datetime

def validate_session_title(title: str) -> Tuple[bool, str]:
    """
    세션 제목 유효성 검증
    
    Args:
        title: 세션 제목
        
    Returns:
        (유효성, 메시지)
    """
    if not title or not title.strip():
        return False, "제목은 필수입니다"
    
    title = title.strip()
    
    if len(title) < 2:
        return False, "제목은 2글자 이상이어야 합니다"
    
    if len(title) > 50:
        return False, "제목은 50글자 이하여야 합니다"
    
    # 특수문자 제한
    if re.search(r'[<>"\'\\/]', title):
        return False, "제목에 특수문자(<, >, \", ', /, \\)를 사용할 수 없습니다"
    
    return True, "유효한 제목입니다"

def validate_participant_name(name: str) -> Tuple[bool, str]:
    """
    참석자 이름 유효성 검증
    
    Args:
        name: 참석자 이름
        
    Returns:
        (유효성, 메시지)
    """
    if not name or not name.strip():
        return False, "이름은 필수입니다"
    
    name = name.strip()
    
    if len(name) < 1:
        return False, "이름을 입력해주세요"
    
    if len(name) > 20:
        return False, "이름은 20글자 이하여야 합니다"
    
    # 특수문자 제한
    if re.search(r'[<>"\'\\/]', name):
        return False, "이름에 특수문자를 사용할 수 없습니다"
    
    return True, "유효한 이름입니다"

def validate_coordinates(coordinates: Dict[str, float]) -> Tuple[bool, str]:
    """
    좌표 유효성 검증
    
    Args:
        coordinates: {"lat": float, "lng": float} 형태의 좌표
        
    Returns:
        (유효성, 메시지)
    """
    if not isinstance(coordinates, dict):
        return False, "좌표는 딕셔너리 형태여야 합니다"
    
    if "lat" not in coordinates or "lng" not in coordinates:
        return False, "lat, lng 키가 필요합니다"
    
    try:
        lat = float(coordinates["lat"])
        lng = float(coordinates["lng"])
    except (ValueError, TypeError):
        return False, "위도와 경도는 숫자여야 합니다"
    
    # 일반적인 좌표 범위 확인
    if not (-90 <= lat <= 90):
        return False, "위도는 -90도에서 90도 사이여야 합니다"
    
    if not (-180 <= lng <= 180):
        return False, "경도는 -180도에서 180도 사이여야 합니다"
    
    # 한국 영역 확인
    if not (33.0 <= lat <= 38.5 and 124.0 <= lng <= 132.0):
        return False, "한국 영역 내의 좌표만 사용할 수 있습니다"
    
    return True, "유효한 좌표입니다"

def validate_budget_range(budget_min: int, budget_max: int) -> Tuple[bool, str]:
    """
    예산 범위 유효성 검증
    
    Args:
        budget_min: 최소 예산
        budget_max: 최대 예산
        
    Returns:
        (유효성, 메시지)
    """
    if not isinstance(budget_min, (int, float)) or not isinstance(budget_max, (int, float)):
        return False, "예산은 숫자여야 합니다"
    
    budget_min = int(budget_min)
    budget_max = int(budget_max)
    
    if budget_min < 5000:
        return False, "최소 예산은 5,000원 이상이어야 합니다"
    
    if budget_max > 200000:
        return False, "최대 예산은 200,000원 이하여야 합니다"
    
    if budget_min > budget_max:
        return False, "최소 예산이 최대 예산보다 클 수 없습니다"
    
    if budget_max - budget_min < 5000:
        return False, "예산 범위는 최소 5,000원 이상이어야 합니다"
    
    return True, "유효한 예산 범위입니다"

def validate_expected_count(count: int) -> Tuple[bool, str]:
    """
    예상 참석자 수 유효성 검증
    
    Args:
        count: 예상 참석자 수
        
    Returns:
        (유효성, 메시지)
    """
    if not isinstance(count, int):
        return False, "참석자 수는 정수여야 합니다"
    
    if count < 2:
        return False, "최소 2명 이상이어야 합니다"
    
    if count > 20:
        return False, "최대 20명까지 가능합니다"
    
    return True, "유효한 참석자 수입니다"

def validate_food_categories(categories: List[str]) -> Tuple[bool, str]:
    """
    음식 카테고리 유효성 검증
    
    Args:
        categories: 음식 카테고리 리스트
        
    Returns:
        (유효성, 메시지)
    """
    if not isinstance(categories, list):
        return False, "카테고리는 리스트여야 합니다"
    
    if not categories:
        return False, "최소 1개 이상의 카테고리를 선택해주세요"
    
    if len(categories) > 5:
        return False, "최대 5개까지 선택 가능합니다"
    
    valid_categories = {
        "한식", "중식", "일식", "양식", "카페", "술집", 
        "패스트푸드", "뷔페", "고기집", "해산물"
    }
    
    for category in categories:
        if category not in valid_categories:
            return False, f"'{category}'는 유효하지 않은 카테고리입니다"
    
    return True, "유효한 카테고리 선택입니다"

def validate_meeting_time(meeting_time: str) -> Tuple[bool, str]:
    """
    모임 시간대 유효성 검증
    
    Args:
        meeting_time: 모임 시간대
        
    Returns:
        (유효성, 메시지)
    """
    if not isinstance(meeting_time, str):
        return False, "시간대는 문자열이어야 합니다"
    
    valid_times = {"아침", "점심", "오후", "저녁", "늦은시간"}
    
    if meeting_time not in valid_times:
        return False, f"유효한 시간대: {', '.join(valid_times)}"
    
    return True, "유효한 시간대입니다"

def validate_email(email: str) -> Tuple[bool, str]:
    """
    이메일 주소 유효성 검증
    
    Args:
        email: 이메일 주소
        
    Returns:
        (유효성, 메시지)
    """
    if not email or not email.strip():
        return False, "이메일 주소는 필수입니다"
    
    email = email.strip()
    
    # 기본적인 이메일 패턴 검증
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    
    if not re.match(pattern, email):
        return False, "올바른 이메일 형식이 아닙니다"
    
    if len(email) > 100:
        return False, "이메일 주소는 100글자 이하여야 합니다"
    
    return True, "유효한 이메일 주소입니다"

def validate_phone_number(phone: str) -> Tuple[bool, str]:
    """
    전화번호 유효성 검증
    
    Args:
        phone: 전화번호
        
    Returns:
        (유효성, 메시지)
    """
    if not phone or not phone.strip():
        return True, "전화번호는 선택사항입니다"  # 선택사항이므로 빈 값도 허용
    
    phone = phone.strip()
    
    # 숫자, 하이픈, 괄호, 공백만 허용
    if not re.match(r'^[0-9\-\(\)\s]+$', phone):
        return False, "전화번호는 숫자, 하이픈, 괄호만 사용할 수 있습니다"
    
    # 숫자만 추출
    digits_only = re.sub(r'[^0-9]', '', phone)
    
    if len(digits_only) < 8:
        return False, "전화번호가 너무 짧습니다"
    
    if len(digits_only) > 11:
        return False, "전화번호가 너무 깁니다"
    
    return True, "유효한 전화번호입니다"

def validate_session_id(session_id: str) -> Tuple[bool, str]:
    """
    세션 ID 유효성 검증
    
    Args:
        session_id: 세션 ID
        
    Returns:
        (유효성, 메시지)
    """
    if not session_id or not session_id.strip():
        return False, "세션 ID는 필수입니다"
    
    session_id = session_id.strip()
    
    # 8자리 영숫자 조합 확인
    if not re.match(r'^[a-zA-Z0-9]{8}$', session_id):
        return False, "세션 ID는 8자리 영숫자 조합이어야 합니다"
    
    return True, "유효한 세션 ID입니다"

def sanitize_input(text: str) -> str:
    """
    입력값 정제
    
    Args:
        text: 정제할 텍스트
        
    Returns:
        정제된 텍스트
    """
    if not isinstance(text, str):
        return str(text)
    
    # 앞뒤 공백 제거
    text = text.strip()
    
    # 연속된 공백을 하나로 변경
    text = re.sub(r'\s+', ' ', text)
    
    # 위험한 HTML 태그 제거
    text = re.sub(r'<[^>]*>', '', text)
    
    # 특수문자 이스케이프 (기본적인 보안)
    dangerous_chars = {
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#x27;',
        '/': '&#x2F;',
        '\\': '&#x5C;'
    }
    
    for char, escaped in dangerous_chars.items():
        text = text.replace(char, escaped)
    
    return text

def validate_address(address: str) -> Tuple[bool, str]:
    """
    주소 유효성 검증
    
    Args:
        address: 주소
        
    Returns:
        (유효성, 메시지)
    """
    if not address or not address.strip():
        return False, "주소는 필수입니다"
    
    address = address.strip()
    
    if len(address) < 5:
        return False, "주소가 너무 짧습니다"
    
    if len(address) > 200:
        return False, "주소가 너무 깁니다"
    
    # 한국 주소 패턴 기본 검증
    korean_regions = [
        "서울", "부산", "대구", "인천", "광주", "대전", "울산",
        "세종", "경기", "강원", "충북", "충남", "전북", "전남",
        "경북", "경남", "제주"
    ]
    
    has_korean_region = any(region in address for region in korean_regions)
    
    if not has_korean_region:
        return False, "한국 내 주소를 입력해주세요"
    
    return True, "유효한 주소입니다"

# 종합 검증 함수들

def validate_meeting_conditions(conditions: Dict) -> Tuple[bool, List[str]]:
    """
    모임 조건 종합 검증
    
    Args:
        conditions: 모임 조건 딕셔너리
        
    Returns:
        (유효성, 오류 메시지 리스트)
    """
    errors = []
    
    # 예산 범위 검증
    if "budget_min" in conditions and "budget_max" in conditions:
        valid, msg = validate_budget_range(conditions["budget_min"], conditions["budget_max"])
        if not valid:
            errors.append(msg)
    
    # 음식 카테고리 검증
    if "food_categories" in conditions:
        valid, msg = validate_food_categories(conditions["food_categories"])
        if not valid:
            errors.append(msg)
    
    # 모임 시간 검증
    if "meeting_time" in conditions:
        valid, msg = validate_meeting_time(conditions["meeting_time"])
        if not valid:
            errors.append(msg)
    
    return len(errors) == 0, errors

def validate_participant_data(participant_data: Dict) -> Tuple[bool, List[str]]:
    """
    참석자 데이터 종합 검증
    
    Args:
        participant_data: 참석자 데이터 딕셔너리
        
    Returns:
        (유효성, 오류 메시지 리스트)
    """
    errors = []
    
    # 이름 검증
    if "name" in participant_data:
        valid, msg = validate_participant_name(participant_data["name"])
        if not valid:
            errors.append(msg)
    else:
        errors.append("이름은 필수입니다")
    
    # 좌표 검증
    if "coordinates" in participant_data:
        valid, msg = validate_coordinates(participant_data["coordinates"])
        if not valid:
            errors.append(msg)
    else:
        errors.append("위치 좌표는 필수입니다")
    
    # 주소 검증
    if "address" in participant_data:
        valid, msg = validate_address(participant_data["address"])
        if not valid:
            errors.append(msg)
    else:
        errors.append("주소는 필수입니다")
    
    return len(errors) == 0, errors
