"""
로깅 설정 (개선된 버전)
"""
import logging
import sys
import os
from pathlib import Path
from datetime import datetime

# 로그 레벨 매핑
LOG_LEVELS = {
    'DEBUG': logging.DEBUG,
    'INFO': logging.INFO,
    'WARNING': logging.WARNING,
    'ERROR': logging.ERROR,
    'CRITICAL': logging.CRITICAL
}

def setup_logger(name: str = None, level: str = None):
    """향상된 로거 설정"""
    # 환경변수에서 로그 레벨 읽기
    log_level = level or os.getenv('LOG_LEVEL', 'INFO')
    development_mode = os.getenv('DEVELOPMENT_MODE', 'False').lower() == 'true'
    
    # 로그 디렉토리 생성
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # 로거 생성
    logger_name = name or 'meeting_place_recommender'
    logger = logging.getLogger(logger_name)
    
    # 기존 핸들러 제거 (중복 방지)
    logger.handlers.clear()
    
    # 로그 레벨 설정
    logger.setLevel(LOG_LEVELS.get(log_level.upper(), logging.INFO))
    
    # 콘솔 핸들러 (개발 모드에서만 자세한 로그)
    console_handler = logging.StreamHandler(sys.stdout)
    if development_mode:
        console_format = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
    else:
        # 운영 모드에서는 간단한 로그
        console_format = logging.Formatter('%(levelname)s: %(message)s')
    
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)
    
    # 파일 핸들러 (항상 자세한 로그)
    today = datetime.now().strftime('%Y%m%d')
    file_handler = logging.FileHandler(
        log_dir / f"app_{today}.log", 
        encoding='utf-8'
    )
    file_format = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
    )
    file_handler.setFormatter(file_format)
    logger.addHandler(file_handler)
    
    # 루트 로거 전파 방지
    logger.propagate = False
    
    return logger

def get_logger(name: str = None):
    """로거 인스턴스 반환 (캐시된 로거 사용)"""
    logger_name = name or 'meeting_place_recommender'
    
    # 이미 설정된 로거가 있으면 반환
    logger = logging.getLogger(logger_name)
    if logger.handlers:
        return logger
    
    # 없으면 새로 설정
    return setup_logger(logger_name)

def log_api_call(logger, api_name: str, success: bool, response_time: float = None, error: str = None):
    """API 호출 로그 전용 함수"""
    status = "SUCCESS" if success else "FAILED"
    
    if success:
        msg = f"API {api_name} {status}"
        if response_time:
            msg += f" ({response_time:.2f}s)"
        logger.info(msg)
    else:
        msg = f"API {api_name} {status}"
        if error:
            msg += f" - {error}"
        logger.warning(msg)

def log_user_action(logger, action: str, session_id: str = None, user_id: str = None, details: str = None):
    """사용자 행동 로그 전용 함수"""
    msg = f"USER_ACTION: {action}"
    
    if session_id:
        msg += f" [Session: {session_id}]"
    if user_id:
        msg += f" [User: {user_id}]"
    if details:
        msg += f" - {details}"
    
    logger.info(msg)
