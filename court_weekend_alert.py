#!/usr/bin/env python3
"""
서남센터 테니스/배드민턴 코트 주말 예약 알림 스크립트

사용법:
  python3 court_weekend_alert.py          # 주말 코트 조회
  python3 court_weekend_alert.py --debug  # 전체 응답 구조 확인 (첫 실행 시 권장)
"""

import json
import sys
import urllib.request
import urllib.parse
from datetime import datetime

# ── 설정 ──────────────────────────────────────────────────────────────────────
API_URL = "https://yeyak.seoul.go.kr/web/reservation/selectListReservSvcAjax.do"

PARAMS = {
    "areacode": "SE04",   # 서남권
    "clcode": "T108",     # T108: 테니스코트 (배드민턴 등 다른 종목이면 변경)
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "https://yeyak.seoul.go.kr/web/service/selectServiceList.do",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Accept-Language": "ko-KR,ko;q=0.9",
    "X-Requested-With": "XMLHttpRequest",
}

# 날짜 필드 후보 (API 응답 확인 후 맞는 필드명으로 조정)
# --debug 실행 시 실제 필드명을 확인할 수 있습니다.
DATE_FIELD_CANDIDATES = [
    "SVCOPNBGNDT",   # 서비스 오픈(예약시작) 날짜  ← 가장 흔한 이름
    "RCPTBGNDT",     # 접수 시작일
    "SVCENDDT",      # 서비스 종료일
    "RSRVDT",        # 예약일
    "SVCDT",         # 서비스 날짜
    "svcDate",
    "date",
    "Date",
]
# ─────────────────────────────────────────────────────────────────────────────


def fetch_courts() -> list[dict]:
    url = API_URL + "?" + urllib.parse.urlencode(PARAMS)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=10) as resp:
        raw = resp.read().decode("utf-8")

    data = json.loads(raw)

    # 응답이 {result: [...]} 형태인 경우
    for key in ("result", "data", "list", "body", "resultList", "svcList"):
        if key in data and isinstance(data[key], list):
            return data[key]

    # 최상위가 리스트인 경우
    if isinstance(data, list):
        return data

    # 그 외 → 디버그용 전체 출력
    print("[DEBUG] 응답 전체:", json.dumps(data, ensure_ascii=False, indent=2))
    return []


def parse_date(value: str) -> datetime | None:
    for fmt in ("%Y-%m-%d", "%Y%m%d", "%Y.%m.%d", "%Y/%m/%d",
                "%Y-%m-%d %H:%M:%S", "%Y%m%d%H%M%S"):
        try:
            return datetime.strptime(value.strip()[:len(fmt.replace("%", "XX").replace("X", ""))], fmt)
        except ValueError:
            continue
    # 길이 기반 추가 시도
    v = value.strip().replace("-", "").replace(".", "").replace("/", "")[:8]
    try:
        return datetime.strptime(v, "%Y%m%d")
    except ValueError:
        return None


def get_date_from_item(item: dict) -> datetime | None:
    for field in DATE_FIELD_CANDIDATES:
        if field in item and item[field]:
            dt = parse_date(str(item[field]))
            if dt:
                return dt
    return None


def is_weekend(dt: datetime) -> bool:
    """토요일(weekday=5) 또는 일요일(weekday=6)"""
    return dt.weekday() >= 5


def weekday_name(dt: datetime) -> str:
    names = ["월", "화", "수", "목", "금", "토", "일"]
    return names[dt.weekday()]


def print_court(item: dict, idx: int):
    name   = (item.get("SVCNM") or item.get("svcNm") or
               item.get("serviceName") or item.get("name") or "이름 없음")
    status = (item.get("SVCSTATNM") or item.get("svcStatNm") or
               item.get("status") or "-")
    place  = (item.get("PLACENM") or item.get("placeNm") or
               item.get("place") or "-")
    dt     = get_date_from_item(item)
    date_str = f"{dt.strftime('%Y-%m-%d')} ({weekday_name(dt)})" if dt else "날짜 미확인"

    print(f"  [{idx}] {name}")
    print(f"       날짜 : {date_str}")
    print(f"       장소 : {place}")
    print(f"       상태 : {status}")
    print()


def run_debug(courts: list[dict]):
    """--debug: 첫 번째 항목의 전체 필드를 출력해 날짜 필드명 파악."""
    if not courts:
        print("데이터 없음")
        return
    print(f"전체 항목 수: {len(courts)}\n")
    print("=== 첫 번째 항목 전체 필드 ===")
    print(json.dumps(courts[0], ensure_ascii=False, indent=2))
    print("\n=== 날짜 관련 필드 탐색 결과 ===")
    for k, v in courts[0].items():
        if any(kw in k.upper() for kw in ("DATE", "DT", "DAY", "TIME", "BGNDT", "ENDDT")):
            print(f"  {k}: {v}")


def main():
    debug = "--debug" in sys.argv

    print(f"=== 서남센터 주말 코트 알림 ({datetime.now().strftime('%Y-%m-%d %H:%M')}) ===\n")

    try:
        courts = fetch_courts()
    except Exception as e:
        print(f"[오류] API 호출 실패: {e}")
        print("\n체크리스트:")
        print("  1. 인터넷 연결 확인")
        print("  2. 브라우저에서 직접 접속 후 쿠키/헤더 복사 필요할 수 있음")
        print("  3. clcode 값이 맞는지 확인 (T108 = 테니스)")
        return

    if debug:
        run_debug(courts)
        return

    if not courts:
        print("[오류] 데이터를 가져오지 못했습니다.")
        print("  → python3 court_weekend_alert.py --debug 로 응답 구조를 확인하세요.")
        return

    print(f"전체 항목 수: {len(courts)}")

    # 날짜 필드를 못 찾는 항목 비율 체크
    no_date = sum(1 for c in courts if get_date_from_item(c) is None)
    if no_date == len(courts):
        print("\n[경고] 날짜 필드를 인식하지 못했습니다.")
        print("  → --debug 옵션으로 실행해 실제 날짜 필드명을 확인하고")
        print("    DATE_FIELD_CANDIDATES 목록을 수정하세요.\n")
        run_debug(courts)
        return

    weekend_courts = [c for c in courts if (dt := get_date_from_item(c)) and is_weekend(dt)]

    if not weekend_courts:
        print("\n현재 예약 가능한 주말 코트가 없습니다.")
    else:
        print(f"\n★ 주말 예약 가능 코트: {len(weekend_courts)}건 ★\n")
        for i, item in enumerate(weekend_courts, 1):
            print_court(item, i)


if __name__ == "__main__":
    main()
