#!/usr/bin/env python3
"""www.google.co.kr 접속 테스트 프로그램"""

import urllib.request
import urllib.error
import time
import socket


def test_google_korea():
    url = "https://www.google.co.kr"
    print(f"=== www.google.co.kr 접속 테스트 ===")
    print(f"대상 URL: {url}")
    print(f"테스트 시작: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 40)

    # DNS 조회 테스트
    print("[1] DNS 조회 테스트...")
    try:
        ip = socket.gethostbyname("www.google.co.kr")
        print(f"    성공: www.google.co.kr -> {ip}")
    except socket.gaierror as e:
        print(f"    실패: DNS 조회 오류 - {e}")

    # HTTP 접속 테스트
    print("[2] HTTP 접속 테스트...")
    try:
        start = time.time()
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Access-Test)"}
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            elapsed = time.time() - start
            status = response.getcode()
            content_type = response.headers.get("Content-Type", "알 수 없음")
            content_length = response.headers.get("Content-Length", "알 수 없음")
            body_preview = response.read(200).decode("utf-8", errors="replace")

            print(f"    성공!")
            print(f"    HTTP 상태 코드 : {status}")
            print(f"    Content-Type   : {content_type}")
            print(f"    Content-Length : {content_length}")
            print(f"    응답 시간      : {elapsed:.3f}초")
            print(f"    본문 미리보기  : {body_preview[:100]}...")

    except urllib.error.URLError as e:
        print(f"    실패: {e.reason}")
    except Exception as e:
        print(f"    실패: {e}")

    print("-" * 40)
    print(f"테스트 완료: {time.strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    test_google_korea()
