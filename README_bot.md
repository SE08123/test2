# 텔레그램 PDF 검증 봇

텔레그램 채팅방에 업로드되는 PDF 파일을 이전 파일과 자동 비교·검증합니다.

## 기능

- PDF 업로드 시 이전 파일과 자동 비교
- 페이지별 텍스트 변경사항(추가/삭제 줄) 표시
- 추가/삭제된 페이지 감지
- MD5 해시로 파일 동일 여부 즉시 확인
- 채팅방(chat_id)별 독립적인 기준 파일 관리

## 설치

```bash
pip install -r requirements.txt
```

## 설정

```bash
cp .env.example .env
# .env 파일을 열어 TELEGRAM_BOT_TOKEN 입력
```

### BotFather에서 봇 생성

1. 텔레그램에서 `@BotFather` 검색
2. `/newbot` 명령 실행 후 이름/username 입력
3. 발급된 토큰을 `.env`의 `TELEGRAM_BOT_TOKEN`에 입력

## 실행

```bash
python bot.py
```

## 봇 명령어

| 명령어 | 설명 |
|--------|------|
| `/start` | 시작 메시지 |
| `/status` | 현재 기준 파일 확인 |
| `/reset` | 기준 파일 초기화 |
| `/help` | 도움말 |

## 사용 흐름

1. 첫 번째 PDF 업로드 → 기준 파일로 저장
2. 이후 PDF 업로드 → 기준 파일과 비교 후 결과 리포트
3. 비교 완료 후 새 파일이 새 기준 파일이 됨

## 프로젝트 구조

```
bot.py            # 텔레그램 봇 메인
pdf_validator.py  # PDF 비교 로직
requirements.txt  # 의존성
.env.example      # 환경변수 예시
pdf_storage/      # 기준 파일 저장 디렉토리 (자동 생성)
```
