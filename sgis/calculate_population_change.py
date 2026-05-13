import csv
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path(__file__).resolve().parent

# 현재 네 파일명 기준
INPUT_FILE = BASE_DIR / "population_eupmyeondong_5years.csv"
OUTPUT_FILE = BASE_DIR / "population_change_eupmyeondong_2020_2024.csv"
INCOMPLETE_FILE = BASE_DIR / "incomplete_population_areas.csv"

YEARS = [2020, 2021, 2022, 2023, 2024]
BASE_YEAR = 2020


def to_int(value):
    """문자열 인구수를 정수로 변환"""
    if value is None or str(value).strip() == "":
        return None
    return int(str(value).replace(",", "").strip())


def calculate_rate(current, previous):
    """변화율 계산: (현재 - 이전) / 이전 * 100"""
    if current is None or previous is None:
        return None
    if previous == 0:
        return None
    return round((current - previous) / previous * 100, 2)


def calculate_index(current, base):
    """기준연도 100 지수 계산"""
    if current is None or base is None:
        return None
    if base == 0:
        return None
    return round(current / base * 100, 2)


def classify_decline(change_rate):
    """2020년 대비 변화율 기준 감소 수준 분류"""
    if change_rate is None:
        return "결측"

    if change_rate <= -10:
        return "급감"
    elif change_rate <= -5:
        return "감소"
    elif change_rate < 5:
        return "유지"
    else:
        return "증가"


def read_population_data():
    """수집된 인구 CSV 읽기"""
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"입력 파일이 없습니다: {INPUT_FILE}")

    rows = []

    with open(INPUT_FILE, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)

        required_columns = {"adm_cd", "sgg_nm", "adm_nm", "year", "population"}
        if not required_columns.issubset(reader.fieldnames or []):
            raise ValueError(
                f"CSV 컬럼명이 잘못되었습니다. "
                f"필요한 컬럼: {required_columns}, 현재 컬럼: {reader.fieldnames}"
            )

        for row in reader:
            rows.append({
                "adm_cd": row["adm_cd"].strip(),
                "sgg_nm": row["sgg_nm"].strip(),
                "adm_nm": row["adm_nm"].strip(),
                "year": int(row["year"]),
                "population": to_int(row["population"]),
            })

    return rows


def main():
    print("인구 변화율 계산 시작")

    rows = read_population_data()
    print(f"원본 행 수: {len(rows)}")

    # adm_cd별로 묶기
    grouped = defaultdict(list)

    for row in rows:
        grouped[row["adm_cd"]].append(row)

    result_rows = []
    incomplete_areas = []

    for adm_cd, area_rows in grouped.items():
        # 연도별 데이터 맵 생성
        year_map = {row["year"]: row for row in area_rows}

        # 2020~2024 모두 있는 지역만 변화율 계산
        has_all_years = all(year in year_map for year in YEARS)

        if not has_all_years:
            first_row = area_rows[0]
            missing_years = [year for year in YEARS if year not in year_map]

            incomplete_areas.append({
                "adm_cd": adm_cd,
                "sgg_nm": first_row["sgg_nm"],
                "adm_nm": first_row["adm_nm"],
                "missing_years": ",".join(map(str, missing_years)),
            })
            continue

        base_population = year_map[BASE_YEAR]["population"]

        for year in YEARS:
            current_row = year_map[year]
            current_population = current_row["population"]

            previous_population = None
            if year - 1 in year_map:
                previous_population = year_map[year - 1]["population"]

            pop_change_yoy = calculate_rate(current_population, previous_population)
            pop_change_base = calculate_rate(current_population, base_population)
            pop_index = calculate_index(current_population, base_population)
            decline_level = classify_decline(pop_change_base)

            result_rows.append({
                "adm_cd": adm_cd,
                "sgg_nm": current_row["sgg_nm"],
                "adm_nm": current_row["adm_nm"],
                "year": year,
                "population": current_population,
                "pop_change_yoy": pop_change_yoy,
                "pop_change_base": pop_change_base,
                "pop_index": pop_index,
                "decline_level": decline_level,
            })

    # 변화율 결과 저장
    output_fieldnames = [
        "adm_cd",
        "sgg_nm",
        "adm_nm",
        "year",
        "population",
        "pop_change_yoy",
        "pop_change_base",
        "pop_index",
        "decline_level",
    ]

    with open(OUTPUT_FILE, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=output_fieldnames)
        writer.writeheader()
        writer.writerows(result_rows)

    # 5개 연도 미완전 지역 저장
    incomplete_fieldnames = [
        "adm_cd",
        "sgg_nm",
        "adm_nm",
        "missing_years",
    ]

    with open(INCOMPLETE_FILE, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=incomplete_fieldnames)
        writer.writeheader()
        writer.writerows(incomplete_areas)

    print("변화율 계산 완료")
    print(f"저장 파일: {OUTPUT_FILE}")
    print(f"저장 행 수: {len(result_rows)}")
    print(f"5개 연도 미완전 지역 수: {len(incomplete_areas)}")
    print(f"미완전 지역 목록 저장: {INCOMPLETE_FILE}")


if __name__ == "__main__":
    main()