from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import pdfplumber


OUTPUT_COLUMNS = [
    "source_org",
    "source_file",
    "housing_type",
    "supply_type",
    "district",
    "address",
    "building_name",
    "nearest_station",
    "exclusive_area_m2",
    "site_area_m2",
    "households_total",
    "public_units",
    "private_units",
    "status",
    "rent_deposit",
    "monthly_rent",
    "elevator",
    "lat",
    "lon",
    "notes",
]


DESKTOP = Path(r"C:\Users\samsung\OneDrive\Desktop")
INPUTS = {
    "lh_2026": DESKTOP / "26년_1차_청년매입임대_공급주택목록(서울지역본부).xlsx",
    "sh_manage_2026": DESKTOP / "서울주택도시개발공사_주택관리현황(2026)_.xlsx",
    "seoul_safe_2026": DESKTOP / "청년안심주택사업추진현황_2026.4 이후_ 서울특별시.pdf",
    "sh_2025_2": DESKTOP / "SH4_ [주택목록] 2025년 2차 청년 매입임대주택 입주자모집 주택목록(홈페이지 공개용).pdf",
    "sh_2026_priority": DESKTOP / "SH_ [주택목록] 2026년 상반기 청년 매입임대 우선공급 주택목록(홈페이지 공개용).pdf",
}


def clean(value: Any) -> str:
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except Exception:
        pass
    text = str(value).replace("\n", " ").strip()
    text = re.sub(r"\s+", " ", text)
    return text


def clean_money(value: Any) -> str:
    text = clean(value)
    if not text:
        return ""
    # PDF extraction sometimes separates digits around commas, e.g. "1 ,000,000" or "3 15,600".
    text = text.replace(" ,", ",").replace(", ", ",")
    text = re.sub(r"(?<=\d)\s+(?=\d{2,3},\d{3}$)", "", text)
    text = re.sub(r"[^\d,.-]", "", text)
    return text


def to_float(value: Any) -> str:
    text = clean(value).replace(",", "")
    if not text:
        return ""
    try:
        return str(float(text))
    except Exception:
        return ""


def to_int_text(value: Any) -> str:
    text = clean(value).replace(",", "")
    if not text:
        return ""
    try:
        return str(int(float(text)))
    except Exception:
        return clean(value)


def parse_district_from_address(address: Any) -> str:
    match = re.search(r"([가-힣]+구)", clean(address))
    return match.group(1) if match else ""


def row_template(**kwargs: str) -> dict[str, str]:
    row = {col: "" for col in OUTPUT_COLUMNS}
    row.update({key: clean(value) for key, value in kwargs.items() if key in row})
    return row


def is_sequence(value: Any) -> bool:
    return bool(re.fullmatch(r"\d+", clean(value)))


def is_district(value: Any) -> bool:
    text = clean(value)
    return text != "자치구" and bool(re.fullmatch(r"[가-힣]+구", text))


@dataclass
class ExtractionLog:
    extracted_counts: Counter
    warnings: list[str]
    manual_review_rows: list[dict[str, str]]


def extract_seoul_safe_housing(path: Path, log: ExtractionLog) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    with pdfplumber.open(str(path)) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            tables = page.extract_tables() or []
            if not tables:
                log.warnings.append(f"{path.name} p.{page_number}: pdfplumber 표 추출 실패")
                continue
            page_count = 0
            for table in tables:
                for raw in table:
                    cells = [clean(cell) for cell in raw]
                    has_sequence = is_sequence(cells[0])
                    has_clear_project_row = is_district(cells[1]) and bool(cells[2]) and bool(cells[3])
                    if cells[0] == "연번" or cells[1] == "자치구" or cells[2] == "위치":
                        continue
                    if len(cells) < 12 or not (has_sequence or has_clear_project_row):
                        continue
                    address = cells[2]
                    if not address:
                        log.manual_review_rows.append(
                            {"source_file": path.name, "page": str(page_number), "reason": "주소 공란", "raw": " | ".join(cells)}
                        )
                        continue
                    rows.append(
                        row_template(
                            source_org="서울특별시",
                            source_file=path.name,
                            housing_type="청년안심주택",
                            supply_type="",
                            district=cells[1],
                            address=address,
                            building_name="",
                            nearest_station=cells[3],
                            exclusive_area_m2="",
                            site_area_m2=to_float(cells[4]),
                            households_total=to_int_text(cells[7]),
                            public_units=to_int_text(cells[8]),
                            private_units=to_int_text(cells[9]),
                            status=cells[11],
                            notes=f"pdfplumber p.{page_number}; 연번={cells[0] or '페이지연속행'}; 층수={cells[5]}; 주차대수={cells[6]}; 분양={cells[10]}; 일정={' / '.join(c for c in cells[12:16] if c)}",
                        )
                    )
                    page_count += 1
            if page_count == 0:
                log.warnings.append(f"{path.name} p.{page_number}: 표는 있으나 사업지 행을 찾지 못함")
    log.extracted_counts[path.name] += len(rows)
    return rows


def extract_sh_youth_pdf(path: Path, source_label: str, log: ExtractionLog) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    with pdfplumber.open(str(path)) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            tables = page.extract_tables() or []
            if not tables:
                log.warnings.append(f"{path.name} p.{page_number}: pdfplumber 표 추출 실패")
                continue
            page_count = 0
            for table in tables:
                for raw in table:
                    cells = [clean(cell) for cell in raw]
                    if len(cells) < 12 or not is_sequence(cells[0]):
                        continue
                    if len(cells) >= 18:
                        deposit = clean_money(cells[10])
                        rent = clean_money(cells[11])
                        notes = (
                            f"pdfplumber p.{page_number}; 호={cells[3]}; 주택형={cells[6]}; "
                            f"주택구조={cells[7]}; 성별={cells[8]}; "
                            f"1순위 대학/취준 보증금={clean_money(cells[12])}; 1순위 대학/취준 임대료={clean_money(cells[13])}; "
                            f"2~3순위 청년 보증금={clean_money(cells[14])}; 2~3순위 청년 임대료={clean_money(cells[15])}; "
                            f"2~3순위 대학/취준 보증금={clean_money(cells[16])}; 2~3순위 대학/취준 임대료={clean_money(cells[17])}"
                        )
                        elevator = ""
                    else:
                        deposit = clean_money(cells[10])
                        rent = clean_money(cells[11])
                        notes = f"pdfplumber p.{page_number}; 호={cells[3]}; 주택구조={cells[7]}; 주택형={cells[8]}"
                        elevator = cells[9]
                    address = cells[5]
                    if not address:
                        log.manual_review_rows.append(
                            {"source_file": path.name, "page": str(page_number), "reason": "주소 공란", "raw": " | ".join(cells)}
                        )
                        continue
                    rows.append(
                        row_template(
                            source_org="SH",
                            source_file=path.name,
                            housing_type="청년매입임대",
                            supply_type=cells[1] or source_label,
                            district=cells[2],
                            address=address,
                            building_name=cells[4],
                            exclusive_area_m2=to_float(cells[9] if len(cells) >= 18 else cells[6]),
                            rent_deposit=deposit,
                            monthly_rent=rent,
                            elevator=elevator,
                            notes=notes,
                        )
                    )
                    page_count += 1
            if page_count == 0:
                log.warnings.append(f"{path.name} p.{page_number}: 표는 있으나 주택 행을 찾지 못함")
    log.extracted_counts[path.name] += len(rows)
    return rows


def extract_lh_youth_xlsx(path: Path, log: ExtractionLog) -> list[dict[str, str]]:
    raw = pd.read_excel(path, sheet_name="청년매입임대 주택목록", header=None, dtype=str)
    header_idx = None
    for idx, row in raw.iterrows():
        values = [clean(v) for v in row.tolist()]
        if "지역본부" in values and "주소" in values and any("전용" in v for v in values):
            header_idx = idx
            break
    if header_idx is None:
        log.warnings.append(f"{path.name}: 헤더 행을 찾지 못함")
        return []

    data = raw.iloc[header_idx + 1 :].copy()
    rows: list[dict[str, str]] = []
    for _, row in data.iterrows():
        cells = [clean(v) for v in row.tolist()]
        if len(cells) < 26 or not is_sequence(cells[0]):
            continue
        address = cells[4]
        if not address:
            log.manual_review_rows.append({"source_file": path.name, "page": "sheet", "reason": "주소 공란", "raw": " | ".join(cells)})
            continue
        rows.append(
            row_template(
                source_org="LH",
                source_file=path.name,
                housing_type="청년매입임대",
                supply_type=cells[9],
                district=parse_district_from_address(address),
                address=address,
                building_name=cells[7],
                exclusive_area_m2=to_float(cells[11]),
                rent_deposit=clean_money(cells[18]),
                monthly_rent=clean_money(cells[19]),
                elevator=cells[16],
                notes=(
                    f"sheet=청년매입임대 주택목록; 지역본부={cells[1]}; 명={cells[3]}; 동={cells[5]}; 호={cells[6]}; "
                    f"주택열람일정={cells[8]}; 공급형={cells[9]}; 성별용도={cells[10]}; "
                    f"주거공용면적={cells[12]}; 면적계={cells[13]}; 방수={cells[14]}; 층수={cells[15]}; 주택유형={cells[17]}; "
                    f"청년1순위 최대전환 보증금={clean_money(cells[20])}; 청년1순위 최대전환 임대료={clean_money(cells[21])}; "
                    f"청년2-3순위 기본 보증금={clean_money(cells[22])}; 청년2-3순위 기본 임대료={clean_money(cells[23])}; "
                    f"청년2-3순위 최대전환 보증금={clean_money(cells[24])}; 청년2-3순위 최대전환 임대료={clean_money(cells[25])}"
                ),
            )
        )
    log.extracted_counts[path.name] += len(rows)
    return rows


def inspect_sh_management(path: Path, log: ExtractionLog) -> list[dict[str, str]]:
    df = pd.read_excel(path, sheet_name="25.12.31.기준", dtype=str)
    youth_mask = df["주택유형"].astype(str).str.contains("역세권청년", na=False)
    matched = df[youth_mask].copy()
    if matched.empty:
        log.warnings.append(
            f"{path.name}: 전체 SH 주택관리현황 자료이나 '역세권청년' 주택유형 행이 없어 통합 CSV에는 포함하지 않음"
        )
        return []
    rows: list[dict[str, str]] = []
    for _, item in matched.iterrows():
        rows.append(
            row_template(
                source_org="SH",
                source_file=path.name,
                housing_type="청년안심주택",
                supply_type=clean(item.get("주택유형")),
                district=clean(item.get("자치구명")),
                address=clean(item.get("주소")),
                building_name=clean(item.get("단지명")),
                households_total=to_int_text(item.get("임대세대수")),
                status="관리현황",
                notes="SH 주택관리현황의 주택유형=역세권청년 행. 서울시 사업추진현황과 중복 주소가 있을 수 있음",
            )
        )
    log.extracted_counts[path.name] += len(rows)
    return rows


def address_key(address: str, building_name: str = "") -> str:
    text = clean(address)
    text = re.sub(r"\s+", "", text)
    text = text.replace("서울시", "서울특별시")
    return text or clean(building_name)


def merge_duplicate_addresses(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        groups[address_key(row.get("address", ""), row.get("building_name", ""))].append(row)

    merged: list[dict[str, str]] = []
    for _, items in groups.items():
        base = {col: "" for col in OUTPUT_COLUMNS}
        for col in OUTPUT_COLUMNS:
            values = [clean(item.get(col)) for item in items if clean(item.get(col))]
            if not values:
                continue
            unique = list(dict.fromkeys(values))
            if col == "source_file":
                base[col] = " | ".join(unique)
            elif col == "notes":
                base[col] = " || ".join(unique[:6])
            elif col in {"exclusive_area_m2", "rent_deposit", "monthly_rent", "supply_type", "building_name"} and len(unique) > 1:
                base[col] = " | ".join(unique[:10])
            else:
                base[col] = unique[0]
        if len(items) > 1:
            source_list = " | ".join(
                dict.fromkeys(f"{item.get('source_org')}:{item.get('source_file')}" for item in items)
            )
            base["notes"] = (base["notes"] + " || " if base["notes"] else "") + f"중복 주소 {len(items)}행 병합; source_list={source_list}"
        merged.append(base)
    return merged


def write_summary(
    output_dir: Path,
    input_rows: list[dict[str, str]],
    merged_rows: list[dict[str, str]],
    log: ExtractionLog,
) -> None:
    source_counter = Counter(row["source_file"] for row in input_rows)
    org_counter = Counter(row["source_org"] for row in input_rows)
    missing_counter = {col: sum(1 for row in merged_rows if not clean(row.get(col))) for col in OUTPUT_COLUMNS}

    lines = [
        "# actual_youth_housing_supply_seoul 추출 요약",
        "",
        "## 산출물",
        "- actual_youth_housing_supply_seoul.csv",
        "- actual_youth_housing_supply_seoul.xlsx",
        "",
        "## 처리 방식",
        "- PDF는 pdfplumber의 표 추출 결과를 우선 사용했습니다.",
        "- 주소 기준으로 중복 행을 병합했고, 병합된 출처는 `source_file`과 `notes`의 source_list에 남겼습니다.",
        "- 확실히 매핑 가능한 값만 통합 컬럼에 입력했고, 불확실한 값은 빈칸으로 두었습니다.",
        "- 청년안심주택은 사업지 단위, 매입임대는 공급 호/주택 행 단위에서 추출한 뒤 주소 기준으로 통합했습니다.",
        "",
        "## 추출 건수",
        f"- 원본 추출 행 수: {len(input_rows):,}",
        f"- 주소 병합 후 행 수: {len(merged_rows):,}",
        "",
        "### 기관별 원본 행 수",
    ]
    lines.extend(f"- {key}: {value:,}" for key, value in sorted(org_counter.items()))
    lines.append("")
    lines.append("### 파일별 원본 행 수")
    lines.extend(f"- {key}: {value:,}" for key, value in sorted(source_counter.items()))
    lines.append("")
    lines.append("## 주요 누락 컬럼 수(병합 후)")
    for col in OUTPUT_COLUMNS:
        if missing_counter[col]:
            lines.append(f"- {col}: {missing_counter[col]:,}")
    lines.append("")
    lines.append("## 경고 및 수동 확인 필요")
    if log.warnings:
        lines.extend(f"- {warning}" for warning in log.warnings)
    else:
        lines.append("- 없음")
    if log.manual_review_rows:
        lines.append("")
        lines.append("### 수동 확인 행")
        for item in log.manual_review_rows[:100]:
            lines.append(f"- {item}")
    lines.append("")
    lines.append("## 검증 메모")
    lines.append("- 각 PDF의 첫 페이지 표 일부를 사전 확인했고, 표 헤더와 추출 행 구조가 일치하는 것을 확인했습니다.")
    lines.append("- 월임대료 일부는 PDF 텍스트 추출 과정에서 숫자 사이 공백이 들어간 값을 정규화했습니다. 원본 대조가 필요한 경우 `notes`의 페이지 번호를 참고하세요.")
    lines.append("- SH 주택관리현황은 전체 공공임대 관리현황 자료라 청년주택 전용 공급목록으로 보기 어려운 행은 제외했습니다.")
    (output_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    missing = [str(path) for path in INPUTS.values() if not path.exists()]
    if missing:
        raise FileNotFoundError("Missing input files:\n" + "\n".join(missing))

    log = ExtractionLog(extracted_counts=Counter(), warnings=[], manual_review_rows=[])
    rows: list[dict[str, str]] = []
    rows.extend(extract_lh_youth_xlsx(INPUTS["lh_2026"], log))
    rows.extend(extract_seoul_safe_housing(INPUTS["seoul_safe_2026"], log))
    rows.extend(extract_sh_youth_pdf(INPUTS["sh_2025_2"], "2025년 2차", log))
    rows.extend(extract_sh_youth_pdf(INPUTS["sh_2026_priority"], "2026년 상반기 우선공급", log))
    rows.extend(inspect_sh_management(INPUTS["sh_manage_2026"], log))

    merged_rows = merge_duplicate_addresses(rows)
    df = pd.DataFrame(merged_rows, columns=OUTPUT_COLUMNS)
    df = df.sort_values(["source_org", "housing_type", "district", "address"], kind="stable").reset_index(drop=True)

    output_dir = Path.cwd()
    csv_path = output_dir / "actual_youth_housing_supply_seoul.csv"
    xlsx_path = output_dir / "actual_youth_housing_supply_seoul.xlsx"
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="통합공급현황")
        ws = writer.book["통합공급현황"]
        ws.freeze_panes = "A2"
        for cell in ws[1]:
            cell.style = "Headline 4"
        widths = {
            "A": 14,
            "B": 42,
            "C": 16,
            "D": 18,
            "E": 12,
            "F": 48,
            "G": 28,
            "H": 16,
            "I": 18,
            "J": 16,
            "K": 18,
            "L": 14,
            "M": 14,
            "N": 14,
            "O": 16,
            "P": 16,
            "Q": 12,
            "R": 12,
            "S": 12,
            "T": 80,
        }
        for col, width in widths.items():
            ws.column_dimensions[col].width = width
        ws.auto_filter.ref = ws.dimensions
    write_summary(output_dir, rows, merged_rows, log)

    print(f"raw_rows={len(rows)}")
    print(f"merged_rows={len(df)}")
    print(f"csv={csv_path}")
    print(f"xlsx={xlsx_path}")
    print(f"summary={output_dir / 'summary.md'}")
    print("counts_by_file=" + repr(dict(log.extracted_counts)))
    if log.warnings:
        print("warnings=" + repr(log.warnings))


if __name__ == "__main__":
    main()
