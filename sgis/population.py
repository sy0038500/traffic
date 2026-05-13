import csv
import time
from pathlib import Path
from typing import Optional
import requests

# 현재 population.py가 있는 폴더
BASE_DIR = Path(__file__).resolve().parent

# 파일 경로
ADM_FILE = BASE_DIR / "adm_cd_list.csv"
ENV_FILE = BASE_DIR / "key.env"
OUTPUT_FILE = BASE_DIR / "population_eupmyeondong_5years.csv"

# SGIS API 주소
AUTH_URL = "https://sgisapi.mods.go.kr/OpenAPI3/auth/authentication.json"
POPULATION_URL = "https://sgisapi.mods.go.kr/OpenAPI3/stats/searchpopulation.json"

# 조회할 연도
YEARS = [2020, 2021, 2022, 2023, 2024]


def load_env(env_path: Path) -> dict:
    """key.env 파일에서 SGIS 키 읽기"""
    env = {}

    if not env_path.exists():
        raise FileNotFoundError(f"key.env 파일이 없습니다: {env_path}")

    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()

            if not line or line.startswith("#"):
                continue

            if "=" not in line:
                continue

            key, value = line.split("=", 1)
            env[key.strip()] = value.strip()

    return env


def get_access_token(consumer_key: str, consumer_secret: str) -> str:
    """SGIS AccessToken 발급"""
    params = {
        "consumer_key": consumer_key,
        "consumer_secret": consumer_secret,
    }

    response = requests.get(AUTH_URL, params=params, timeout=15)
    response.raise_for_status()

    data = response.json()

    if data.get("errCd") != 0:
        raise RuntimeError(f"AccessToken 발급 실패: {data}")

    return data["result"]["accessToken"]


def read_adm_codes() -> list[dict]:
    """adm_cd_list.csv 읽기"""
    if not ADM_FILE.exists():
        raise FileNotFoundError(f"adm_cd_list.csv 파일이 없습니다: {ADM_FILE}")

    with open(ADM_FILE, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    required_columns = {"adm_cd", "sgg_nm", "adm_nm"}
    if not required_columns.issubset(reader.fieldnames or []):
        raise ValueError(
            f"CSV 컬럼명이 잘못되었습니다. 필요한 컬럼: {required_columns}, 현재 컬럼: {reader.fieldnames}"
        )

    return rows


def fetch_population(access_token: str, adm_cd: str, year: int) -> Optional[dict]:
    """특정 행정동 코드와 연도에 대한 인구 조회"""
    params = {
        "accessToken": access_token,
        "adm_cd": adm_cd,
        "year": year,
    }

    response = requests.get(POPULATION_URL, params=params, timeout=15)
    response.raise_for_status()

    data = response.json()

    if data.get("errCd") != 0:
        print(f"[실패] adm_cd={adm_cd}, year={year}, 응답={data}")
        return None

    result = data.get("result", [])

    if not result:
        print(f"[빈 결과] adm_cd={adm_cd}, year={year}")
        return None

    return result[0]


def save_population(rows: list[dict]) -> None:
    """결과 CSV 저장"""
    fieldnames = [
        "adm_cd",
        "sgg_nm",
        "adm_nm",
        "year",
        "population",
    ]

    with open(OUTPUT_FILE, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    print("SGIS 인구 데이터 수집 시작")

    env = load_env(ENV_FILE)

    consumer_key = env.get("SGIS_CONSUMER_KEY")
    consumer_secret = env.get("SGIS_CONSUMER_SECRET")

    if not consumer_key or not consumer_secret:
        raise ValueError("key.env에 SGIS_CONSUMER_KEY 또는 SGIS_CONSUMER_SECRET 값이 없습니다.")

    print("AccessToken 발급 중...")
    access_token = get_access_token(consumer_key, consumer_secret)
    print("AccessToken 발급 성공")

    adm_rows = read_adm_codes()
    print(f"행정동 코드 {len(adm_rows)}개 읽음")

    result_rows = []
    total = len(adm_rows) * len(YEARS)
    count = 0

    for adm in adm_rows:
        adm_cd = str(adm["adm_cd"]).strip()
        sgg_nm = str(adm["sgg_nm"]).strip()
        adm_nm = str(adm["adm_nm"]).strip()

        for year in YEARS:
            count += 1
            print(f"[{count}/{total}] {sgg_nm} {adm_nm} {year} 조회 중...")

            try:
                result = fetch_population(access_token, adm_cd, year)

                if result is None:
                    continue

                population = result.get("population")

                result_rows.append({
                    "adm_cd": adm_cd,
                    "sgg_nm": sgg_nm,
                    "adm_nm": adm_nm,
                    "year": year,
                    "population": population,
                })

                # SGIS 서버에 부담을 덜 주기 위해 잠깐 쉬기
                time.sleep(0.15)

            except requests.exceptions.RequestException as e:
                print(f"[요청 에러] adm_cd={adm_cd}, year={year}, error={e}")

            except Exception as e:
                print(f"[기타 에러] adm_cd={adm_cd}, year={year}, error={e}")

    save_population(result_rows)

    print("수집 완료")
    print(f"저장 파일: {OUTPUT_FILE}")
    print(f"저장 행 수: {len(result_rows)}")


if __name__ == "__main__":
    main()