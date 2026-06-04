from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd


INPUT_CSV = Path("actual_youth_housing_supply_seoul.csv")
OUTPUT_CSV = Path("actual_youth_housing_supply_seoul_geocoded.csv")
OUTPUT_XLSX = Path("actual_youth_housing_supply_seoul_geocoded.xlsx")
CACHE_PATH = Path("geocode_cache.json")
SUMMARY_PATH = Path("geocode_summary.md")
CACHE_VERSION = "v2"


def clean(value: Any) -> str:
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except Exception:
        pass
    return re.sub(r"\s+", " ", str(value)).strip()


def normalize_query(address: str) -> str:
    text = clean(address)
    if text and not text.startswith("서울"):
        text = "서울특별시 " + text
    return text


def normalize_query_with_district(address: str, district: str) -> str:
    text = normalize_query(address)
    district = clean(district)
    if district and district not in text:
        text = text.replace("서울특별시 ", f"서울특별시 {district} ", 1)
    return text


def fallback_query(address: str, district: str) -> str:
    text = normalize_query_with_district(address, district)
    text = re.sub(r"\s*외\s*\d+\s*필지", "", text)
    text = re.sub(r"\s*외\s*\d+", "", text)
    text = re.sub(r"\s*일원", "", text)
    text = re.sub(r"(\d+-\d+),\d+(,\d+)*", r"\1", text)
    text = re.sub(r"\([^)]*\)\s*.+$", lambda m: m.group(0).split(")")[0] + ")", text)
    return clean(text)


def parse_district(text: str) -> str:
    match = re.search(r"([가-힣]+구)", clean(text))
    return match.group(1) if match else ""


def district_matches(expected: str, result_address: str) -> bool:
    expected = clean(expected)
    if not expected:
        return True
    return parse_district(result_address) == expected


def kakao_address_search(query: str, api_key: str) -> dict[str, Any]:
    params = urlencode({"query": query, "size": 5})
    url = f"https://dapi.kakao.com/v2/local/search/address.json?{params}"
    request = Request(url, headers={"Authorization": f"KakaoAK {api_key}"})
    with urlopen(request, timeout=15) as response:
        return json.loads(response.read().decode("utf-8"))


def extract_result(payload: dict[str, Any], expected_district: str) -> dict[str, str] | None:
    documents = payload.get("documents") or []
    if not documents:
        return None

    selected = None
    for doc in documents:
        result_address = clean(doc.get("address_name"))
        road_address = clean((doc.get("road_address") or {}).get("address_name"))
        if district_matches(expected_district, result_address or road_address):
            selected = doc
            break
    if selected is None:
        selected = documents[0]

    address_name = clean(selected.get("address_name"))
    road_name = clean((selected.get("road_address") or {}).get("address_name"))
    x = clean(selected.get("x"))
    y = clean(selected.get("y"))
    if not x or not y:
        return None

    match_ok = district_matches(expected_district, address_name or road_name)
    return {
        "lat": y,
        "lon": x,
        "geocoded_address": road_name or address_name,
        "geocode_confidence": "district_match" if match_ok else "district_mismatch",
    }


def geocode_one(address: str, district: str, api_key: str, cache: dict[str, Any]) -> dict[str, str]:
    primary = normalize_query_with_district(address, district)
    fallback = fallback_query(address, district)
    cache_key = f"{CACHE_VERSION}|{district}|{primary}"
    if cache_key in cache:
        return cache[cache_key]

    result = {
        "lat": "",
        "lon": "",
        "geocode_status": "failed",
        "geocode_source": "kakao",
        "geocoded_address": "",
        "geocode_confidence": "",
        "geocode_query": primary,
    }

    for idx, query in enumerate([primary, fallback]):
        if not query or (idx == 1 and query == primary):
            continue
        try:
            payload = kakao_address_search(query, api_key)
            extracted = extract_result(payload, district)
        except Exception as exc:
            result["geocode_status"] = "error"
            result["geocode_confidence"] = type(exc).__name__
            break
        if not extracted:
            time.sleep(0.04)
            continue

        result.update(extracted)
        if result["geocode_confidence"] == "district_mismatch":
            result["lat"] = ""
            result["lon"] = ""
            result["geocode_status"] = "ambiguous"
        else:
            result["geocode_status"] = "success"
        result["geocode_query"] = query
        if idx == 1 and result["geocode_confidence"] == "district_match":
            result["geocode_confidence"] = "fallback_query_district_match"
        break

    cache[cache_key] = result
    time.sleep(0.04)
    return result


def main() -> None:
    api_key = os.getenv("KAKAO_REST_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("KAKAO_REST_API_KEY environment variable is required.")
    if not INPUT_CSV.exists():
        raise FileNotFoundError(INPUT_CSV)

    df = pd.read_csv(INPUT_CSV, encoding="utf-8-sig", dtype=str).fillna("")
    cache: dict[str, Any] = {}
    if CACHE_PATH.exists():
        cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))

    for col in ["geocode_status", "geocode_source", "geocoded_address", "geocode_confidence", "geocode_query"]:
        if col not in df.columns:
            df[col] = ""

    for idx, row in df.iterrows():
        address = clean(row.get("address"))
        if not address:
            df.at[idx, "geocode_status"] = "missing_address"
            continue
        geo = geocode_one(address, clean(row.get("district")), api_key, cache)
        for key, value in geo.items():
            if key in df.columns:
                df.at[idx, key] = value

    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
    with pd.ExcelWriter(OUTPUT_XLSX, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="통합공급현황_좌표")
        ws = writer.book["통합공급현황_좌표"]
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        widths = {
            "A": 14,
            "B": 42,
            "C": 16,
            "D": 18,
            "E": 12,
            "F": 48,
            "G": 28,
            "H": 16,
            "R": 14,
            "S": 14,
            "T": 72,
            "U": 18,
            "V": 16,
            "W": 48,
            "X": 28,
            "Y": 48,
        }
        for col, width in widths.items():
            ws.column_dimensions[col].width = width

    status_counts = df["geocode_status"].value_counts(dropna=False).to_dict()
    confidence_counts = df["geocode_confidence"].value_counts(dropna=False).to_dict()
    failed = df[df["geocode_status"].ne("success")][["source_org", "housing_type", "district", "address", "geocode_status"]]
    mismatch = df[df["geocode_confidence"].eq("district_mismatch")][
        ["source_org", "housing_type", "district", "address", "geocoded_address", "geocode_query"]
    ]
    lines = [
        "# 지오코딩 요약",
        "",
        f"- 입력 행 수: {len(df):,}",
        f"- 성공 행 수: {int((df['geocode_status'] == 'success').sum()):,}",
        f"- 실패/오류 행 수: {int((df['geocode_status'] != 'success').sum()):,}",
        "",
        "## 상태별 건수",
        *[f"- {key}: {value}" for key, value in status_counts.items()],
        "",
        "## 신뢰도별 건수",
        *[f"- {key or '(blank)'}: {value}" for key, value in confidence_counts.items()],
        "",
        "## 수동 확인 필요",
    ]
    if failed.empty and mismatch.empty:
        lines.append("- 없음")
    else:
        for _, item in failed.head(100).iterrows():
            lines.append(f"- geocode 실패: {item.to_dict()}")
        for _, item in mismatch.head(100).iterrows():
            lines.append(f"- 자치구 불일치 가능성: {item.to_dict()}")
    lines.append("")
    lines.append("## 메모")
    lines.append("- 카카오 주소검색 API 결과를 사용했습니다.")
    lines.append("- 원문 주소 조회 실패 시 `외N`, `일원` 표현을 제거한 fallback query를 1회 시도했습니다.")
    lines.append("- 좌표는 WGS84 위도/경도입니다.")
    SUMMARY_PATH.write_text("\n".join(lines), encoding="utf-8")

    print(f"rows={len(df)}")
    print(f"status_counts={status_counts}")
    print(f"confidence_counts={confidence_counts}")
    print(f"csv={OUTPUT_CSV.resolve()}")
    print(f"xlsx={OUTPUT_XLSX.resolve()}")
    print(f"summary={SUMMARY_PATH.resolve()}")


if __name__ == "__main__":
    main()
