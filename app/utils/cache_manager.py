# app/utils/cache_manager.py

import json
import time
from typing import Any, Optional, Dict
from abc import ABC, abstractmethod

class BaseCacheManager(ABC):
    """캐시 매니저 기본 클래스"""
    
    @abstractmethod
    def get(self, key: str) -> Optional[Any]:
        pass
    
    @abstractmethod
    def set(self, key: str, value: Any, ttl: int = 3600) -> bool:
        pass
    
    @abstractmethod
    def delete(self, key: str) -> bool:
        pass
    
    @abstractmethod
    def clear(self) -> bool:
        pass

class MemoryCacheManager(BaseCacheManager):
    """메모리 기반 캐시 매니저"""
    
    def __init__(self):
        self._cache: Dict[str, Dict] = {}
        self._max_size = 1000  # 최대 캐시 아이템 수
    
    def get(self, key: str) -> Optional[Any]:
        """캐시에서 값 조회"""
        if key not in self._cache:
            return None
            
        item = self._cache[key]
        
        # TTL 확인
        if item['expires_at'] < time.time():
            del self._cache[key]
            return None
            
        # 접근 시간 업데이트 (LRU)
        item['accessed_at'] = time.time()
        return item['value']
    
    def set(self, key: str, value: Any, ttl: int = 3600) -> bool:
        """캐시에 값 저장"""
        try:
            # 캐시 크기 제한 확인
            if len(self._cache) >= self._max_size:
                self._evict_lru()
            
            expires_at = time.time() + ttl
            self._cache[key] = {
                'value': value,
                'created_at': time.time(),
                'accessed_at': time.time(),
                'expires_at': expires_at
            }
            return True
            
        except Exception:
            return False
    
    def delete(self, key: str) -> bool:
        """캐시에서 값 삭제"""
        if key in self._cache:
            del self._cache[key]
            return True
        return False
    
    def clear(self) -> bool:
        """모든 캐시 삭제"""
        self._cache.clear()
        return True
    
    def _evict_lru(self):
        """가장 오래된 항목 제거 (LRU)"""
        if not self._cache:
            return
            
        # 가장 오래 전에 접근된 항목 찾기
        oldest_key = min(
            self._cache.keys(),
            key=lambda k: self._cache[k]['accessed_at']
        )
        del self._cache[oldest_key]
    
    def get_stats(self) -> Dict:
        """캐시 통계 정보"""
        current_time = time.time()
        valid_items = 0
        expired_items = 0
        
        for item in self._cache.values():
            if item['expires_at'] > current_time:
                valid_items += 1
            else:
                expired_items += 1
        
        return {
            'total_items': len(self._cache),
            'valid_items': valid_items,
            'expired_items': expired_items,
            'max_size': self._max_size
        }

class CacheManager:
    """캐시 매니저 팩토리"""
    
    def __init__(self, cache_type: str = "memory", redis_url: str = None):
        # 현재는 메모리 캐시만 지원
        self._cache = MemoryCacheManager()
        self.cache_type = cache_type
    
    def get(self, key: str) -> Optional[Any]:
        """캐시에서 값 조회"""
        return self._cache.get(key)
    
    def set(self, key: str, value: Any, ttl: int = 3600) -> bool:
        """캐시에 값 저장"""
        return self._cache.set(key, value, ttl)
    
    def delete(self, key: str) -> bool:
        """캐시에서 값 삭제"""
        return self._cache.delete(key)
    
    def clear(self) -> bool:
        """모든 캐시 삭제"""
        return self._cache.clear()
    
    def get_stats(self) -> Dict:
        """캐시 통계 정보"""
        if hasattr(self._cache, 'get_stats'):
            stats = self._cache.get_stats()
            stats['cache_type'] = self.cache_type
            return stats
        
        return {'cache_type': self.cache_type, 'stats': 'not available'}
