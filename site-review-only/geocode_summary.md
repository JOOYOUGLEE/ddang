# 지오코딩 요약

- 입력 행 수: 444
- 성공 행 수: 427
- 실패/오류 행 수: 17

## 상태별 건수
- success: 427
- failed: 17

## 신뢰도별 건수
- district_match: 424
- (blank): 17
- fallback_query_district_match: 3

## 수동 확인 필요
- geocode 실패: {'source_org': 'SH', 'housing_type': '청년안심주택', 'district': '강남구', 'address': '반포대로333 (반포동 1-1)', 'geocode_status': 'failed'}
- geocode 실패: {'source_org': 'SH', 'housing_type': '청년안심주택', 'district': '동작구', 'address': '대방동 403-14', 'geocode_status': 'failed'}
- geocode 실패: {'source_org': 'SH', 'housing_type': '청년안심주택', 'district': '성북구', 'address': '종암로21길 47 51(종암동)', 'geocode_status': 'failed'}
- geocode 실패: {'source_org': 'SH', 'housing_type': '청년안심주택', 'district': '종로구', 'address': '오목로 55', 'geocode_status': 'failed'}
- geocode 실패: {'source_org': '서울특별시', 'housing_type': '청년안심주택', 'district': '강동구', 'address': '강동구 성내동 87-1', 'geocode_status': 'failed'}
- geocode 실패: {'source_org': '서울특별시', 'housing_type': '청년안심주택', 'district': '강서구', 'address': '강서구 염창동 274-17', 'geocode_status': 'failed'}
- geocode 실패: {'source_org': '서울특별시', 'housing_type': '청년안심주택', 'district': '관악구', 'address': '관악구 신림동 240-3', 'geocode_status': 'failed'}
- geocode 실패: {'source_org': '서울특별시', 'housing_type': '청년안심주택', 'district': '관악구', 'address': '관악구 신림동 75-6 외2', 'geocode_status': 'failed'}
- geocode 실패: {'source_org': '서울특별시', 'housing_type': '청년안심주택', 'district': '광진구', 'address': '광진구 자양동 8-8', 'geocode_status': 'failed'}
- geocode 실패: {'source_org': '서울특별시', 'housing_type': '청년안심주택', 'district': '동대문구', 'address': '동대문구 휘경동 281-1 외9', 'geocode_status': 'failed'}
- geocode 실패: {'source_org': '서울특별시', 'housing_type': '청년안심주택', 'district': '동작구', 'address': '동작구 대방동 403-14 일원', 'geocode_status': 'failed'}
- geocode 실패: {'source_org': '서울특별시', 'housing_type': '청년안심주택', 'district': '마포구', 'address': '마포구 서교동 395-43 외5', 'geocode_status': 'failed'}
- geocode 실패: {'source_org': '서울특별시', 'housing_type': '청년안심주택', 'district': '마포구', 'address': '마포구 창전동 19-8 외1', 'geocode_status': 'failed'}
- geocode 실패: {'source_org': '서울특별시', 'housing_type': '청년안심주택', 'district': '서대문구', 'address': '서대문구 충정로3가 72-1 외7', 'geocode_status': 'failed'}
- geocode 실패: {'source_org': '서울특별시', 'housing_type': '청년안심주택', 'district': '영등포구', 'address': '영등포구 당산동2가 45-5', 'geocode_status': 'failed'}
- geocode 실패: {'source_org': '서울특별시', 'housing_type': '청년안심주택', 'district': '영등포구', 'address': '영등포구 신길동 3608 일원', 'geocode_status': 'failed'}
- geocode 실패: {'source_org': '서울특별시', 'housing_type': '청년안심주택', 'district': '용산구', 'address': '용산구 한강로2가 2-350 외66', 'geocode_status': 'failed'}

## 메모
- 카카오 주소검색 API 결과를 사용했습니다.
- 원문 주소 조회 실패 시 `외N`, `일원` 표현을 제거한 fallback query를 1회 시도했습니다.
- 좌표는 WGS84 위도/경도입니다.