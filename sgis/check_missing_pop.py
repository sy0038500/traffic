import csv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

ADM_FILE = BASE_DIR / "adm_cd_list.csv"
POP_FILE = BASE_DIR / "population_eupmyeondong_5years.csv"
MISSING_FILE = BASE_DIR / "missing_population_rows.csv"

YEARS = [2020, 2021, 2022, 2023, 2024]


def read_adm_codes():
    with open(ADM_FILE, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read_population_rows():
    with open(POP_FILE, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    adm_rows = read_adm_codes()
    pop_rows = read_population_rows()

    existing_keys = set()

    for row in pop_rows:
        existing_keys.add((row["adm_cd"], str(row["year"])))

    missing_rows = []

    for adm in adm_rows:
        adm_cd = adm["adm_cd"]
        sgg_nm = adm["sgg_nm"]
        adm_nm = adm["adm_nm"]

        for year in YEARS:
            key = (adm_cd, str(year))

            if key not in existing_keys:
                missing_rows.append({
                    "adm_cd": adm_cd,
                    "sgg_nm": sgg_nm,
                    "adm_nm": adm_nm,
                    "year": year,
                })

    with open(MISSING_FILE, "w", encoding="utf-8-sig", newline="") as f:
        fieldnames = ["adm_cd", "sgg_nm", "adm_nm", "year"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(missing_rows)

    print(f"예상 행 수: {len(adm_rows) * len(YEARS)}")
    print(f"실제 저장 행 수: {len(pop_rows)}")
    print(f"누락 행 수: {len(missing_rows)}")
    print(f"누락 목록 저장: {MISSING_FILE}")


if __name__ == "__main__":
    main()