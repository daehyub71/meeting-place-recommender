#!/usr/bin/env python3
"""
네이버 API 연동 테스트 스크립트
- API 키 유효성 검증
- 각 API 엔드포인트 테스트
- 문제 진단 및 해결책 제시
"""

import os
import requests
import json
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv()

class NaverAPITester:
    def __init__(self):
        self.client_id = os.getenv('NAVER_CLIENT_ID', '')
        self.client_secret = os.getenv('NAVER_CLIENT_SECRET', '')
        
        print(f"📊 API 키 정보:")
        print(f"  - Client ID: {self.client_id[:10]}... (길이: {len(self.client_id)})")
        print(f"  - Client Secret: {self.client_secret[:5]}... (길이: {len(self.client_secret)})")
        print()
    
    def test_geocoding_ncp(self):
        """NCP 지오코딩 API 테스트"""
        print("🧪 1. NCP 지오코딩 API 테스트")
        
        url = "https://naveropenapi.apigw.ntruss.com/map-geocode/v2/geocode"
        headers = {
            "X-NCP-APIGW-API-KEY-ID": self.client_id,
            "X-NCP-APIGW-API-KEY": self.client_secret,
            "Content-Type": "application/json"
        }
        params = {
            "query": "서울특별시 강남구 역삼동",
            "coordinate": "127.1054328,37.3595963",
            "count": 1
        }
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            print(f"  상태 코드: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print("  ✅ NCP 지오코딩 API 성공!")
                if data.get('addresses'):
                    addr = data['addresses'][0]
                    print(f"  결과: {addr.get('roadAddress', addr.get('jibunAddress'))}")
                    print(f"  좌표: ({addr['y']}, {addr['x']})")
                return True
            elif response.status_code == 401:
                print("  ❌ 401 인증 실패 - NCP API 키가 유효하지 않음")
                print(f"  응답: {response.text}")
                return False
            elif response.status_code == 403:
                print("  ❌ 403 권한 없음 - 해당 API 서비스가 활성화되지 않음")
                return False
            else:
                print(f"  ❌ 오류 {response.status_code}: {response.text}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f"  ❌ 요청 실패: {e}")
            return False
    
    def test_search_openapi(self):
        """네이버 오픈 API 검색 테스트"""
        print("\n🧪 2. 네이버 오픈 API 검색 테스트")
        
        url = "https://openapi.naver.com/v1/search/local.json"
        headers = {
            "X-Naver-Client-Id": self.client_id,
            "X-Naver-Client-Secret": self.client_secret
        }
        params = {
            "query": "강남역 맛집",
            "display": 5,
            "start": 1,
            "sort": "comment"
        }
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            print(f"  상태 코드: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print("  ✅ 네이버 오픈 API 검색 성공!")
                print(f"  검색 결과: {len(data.get('items', []))}개")
                if data.get('items'):
                    first_item = data['items'][0]
                    print(f"  첫 번째 결과: {first_item.get('title', '').replace('<b>', '').replace('</b>', '')}")
                return True
            elif response.status_code == 401:
                print("  ❌ 401 인증 실패 - 오픈 API 키가 유효하지 않음")
                print(f"  응답: {response.text}")
                return False
            elif response.status_code == 403:
                print("  ❌ 403 권한 없음 - 해당 API 서비스가 활성화되지 않음")
                return False
            else:
                print(f"  ❌ 오류 {response.status_code}: {response.text}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f"  ❌ 요청 실패: {e}")
            return False
    
    def test_reverse_geocoding(self):
        """역지오코딩 API 테스트"""
        print("\n🧪 3. NCP 역지오코딩 API 테스트")
        
        url = "https://naveropenapi.apigw.ntruss.com/map-reversegeocode/v2/gc"
        headers = {
            "X-NCP-APIGW-API-KEY-ID": self.client_id,
            "X-NCP-APIGW-API-KEY": self.client_secret,
            "Content-Type": "application/json"
        }
        params = {
            "coords": "126.9780,37.5665",  # 서울시청 좌표
            "sourcecrs": "epsg:4326",
            "targetcrs": "epsg:4326",
            "orders": "roadaddr,addr"
        }
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            print(f"  상태 코드: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print("  ✅ NCP 역지오코딩 API 성공!")
                if data.get('results'):
                    result = data['results'][0]
                    region = result.get('region', {})
                    print(f"  결과 주소: {region.get('area1', {}).get('name')} {region.get('area2', {}).get('name')} {region.get('area3', {}).get('name')}")
                return True
            elif response.status_code == 401:
                print("  ❌ 401 인증 실패")
                print(f"  응답: {response.text}")
                return False
            else:
                print(f"  ❌ 오류 {response.status_code}: {response.text}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f"  ❌ 요청 실패: {e}")
            return False
    
    def diagnose_and_recommend(self, ncp_success, openapi_success):
        """문제 진단 및 해결책 제시"""
        print("\n📋 진단 결과 및 권장사항:")
        print("=" * 50)
        
        if not ncp_success and not openapi_success:
            print("❌ 모든 API 테스트 실패")
            print("\n🔧 해결 방법:")
            print("1. 네이버 클라우드 플랫폼(NCP)에서 새로운 API 키 발급")
            print("   - https://console.ncloud.com/ 접속")
            print("   - AI·NAVER API > Application 등록")
            print("   - Maps, Geocoding, Search 서비스 선택")
            print("\n2. 또는 네이버 개발자센터에서 오픈 API 키 발급")
            print("   - https://developers.naver.com/ 접속")
            print("   - 애플리케이션 등록 > 지도, 검색 API 선택")
            
        elif ncp_success and not openapi_success:
            print("✅ NCP API 작동, ❌ 오픈 API 실패")
            print("\n🔧 권장사항:")
            print("- 현재 NCP API는 정상 작동 중")
            print("- 지역 검색은 NCP Local Search API 사용 고려")
            print("- 또는 오픈 API 키를 별도 발급받아 사용")
            
        elif not ncp_success and openapi_success:
            print("❌ NCP API 실패, ✅ 오픈 API 작동")
            print("\n🔧 권장사항:")
            print("- 지오코딩은 다른 서비스(Google Maps, Kakao) 고려")
            print("- 또는 NCP에서 지오코딩 서비스 활성화")
            
        else:
            print("✅ 모든 API 정상 작동")
            print("\n🎉 API 설정이 올바릅니다!")
            print("- 애플리케이션에서 401 오류가 발생한다면 네트워크 또는 요청 형식을 확인하세요")
    
    def run_all_tests(self):
        """모든 테스트 실행"""
        print("🚀 네이버 API 종합 테스트 시작")
        print("=" * 50)
        
        if not self.client_id or not self.client_secret:
            print("❌ API 키가 설정되지 않았습니다.")
            print("📝 .env 파일에 NAVER_CLIENT_ID와 NAVER_CLIENT_SECRET을 설정하세요.")
            return
        
        # 각 API 테스트 실행
        ncp_geocoding = self.test_geocoding_ncp()
        openapi_search = self.test_search_openapi()
        ncp_reverse = self.test_reverse_geocoding()
        
        # 진단 및 권장사항
        self.diagnose_and_recommend(ncp_geocoding and ncp_reverse, openapi_search)

if __name__ == "__main__":
    tester = NaverAPITester()
    tester.run_all_tests()
