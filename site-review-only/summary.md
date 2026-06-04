# actual_youth_housing_supply_seoul 추출 요약

## 산출물
- actual_youth_housing_supply_seoul.csv
- actual_youth_housing_supply_seoul.xlsx

## 처리 방식
- PDF는 pdfplumber의 표 추출 결과를 우선 사용했습니다.
- 주소 기준으로 중복 행을 병합했고, 병합된 출처는 `source_file`과 `notes`의 source_list에 남겼습니다.
- 확실히 매핑 가능한 값만 통합 컬럼에 입력했고, 불확실한 값은 빈칸으로 두었습니다.
- 청년안심주택은 사업지 단위, 매입임대는 공급 호/주택 행 단위에서 추출한 뒤 주소 기준으로 통합했습니다.

## 추출 건수
- 원본 추출 행 수: 1,326
- 주소 병합 후 행 수: 444

### 기관별 원본 행 수
- LH: 373
- SH: 818
- 서울특별시: 135

### 파일별 원본 행 수
- 26년_1차_청년매입임대_공급주택목록(서울지역본부).xlsx: 373
- SH4_ [주택목록] 2025년 2차 청년 매입임대주택 입주자모집 주택목록(홈페이지 공개용).pdf: 716
- SH_ [주택목록] 2026년 상반기 청년 매입임대 우선공급 주택목록(홈페이지 공개용).pdf: 25
- 서울주택도시개발공사_주택관리현황(2026)_.xlsx: 77
- 청년안심주택사업추진현황_2026.4 이후_ 서울특별시.pdf: 135

## 주요 누락 컬럼 수(병합 후)
- supply_type: 134
- building_name: 134
- nearest_station: 309
- exclusive_area_m2: 211
- site_area_m2: 309
- households_total: 236
- public_units: 309
- private_units: 309
- status: 233
- rent_deposit: 211
- monthly_rent: 211
- elevator: 332
- lat: 444
- lon: 444

## 경고 및 수동 확인 필요
- 없음

## 검증 메모
- 각 PDF의 첫 페이지 표 일부를 사전 확인했고, 표 헤더와 추출 행 구조가 일치하는 것을 확인했습니다.
- 월임대료 일부는 PDF 텍스트 추출 과정에서 숫자 사이 공백이 들어간 값을 정규화했습니다. 원본 대조가 필요한 경우 `notes`의 페이지 번호를 참고하세요.
- SH 주택관리현황은 전체 공공임대 관리현황 자료라 청년주택 전용 공급목록으로 보기 어려운 행은 제외했습니다.