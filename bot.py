"""텔레그램 PDF 검증 봇"""

import logging
import os
import shutil
from pathlib import Path

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from pdf_validator import compare_pdfs

load_dotenv()

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

STORAGE_DIR = Path(os.getenv("PDF_STORAGE_DIR", "./pdf_storage"))
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

# 채팅방별 최신 PDF 경로: {chat_id: Path}
_latest_pdf: dict[int, Path] = {}


def _chat_dir(chat_id: int) -> Path:
    d = STORAGE_DIR / str(chat_id)
    d.mkdir(parents=True, exist_ok=True)
    return d


def _load_latest_from_disk(chat_id: int) -> Path | None:
    """디스크에서 채팅방의 마지막 PDF를 복원"""
    d = _chat_dir(chat_id)
    pdfs = sorted(d.glob("latest_*.pdf"))
    return pdfs[-1] if pdfs else None


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "📑 *PDF 검증 봇*\n\n"
        "PDF 파일을 업로드하면 이전 파일과 자동으로 비교합니다.\n\n"
        "명령어:\n"
        "  /status — 현재 저장된 기준 파일 확인\n"
        "  /reset  — 기준 파일 초기화\n"
        "  /help   — 도움말",
        parse_mode="Markdown",
    )


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    path = _latest_pdf.get(chat_id) or _load_latest_from_disk(chat_id)
    if path and path.exists():
        await update.message.reply_text(f"📂 현재 기준 파일: `{path.name}`", parse_mode="Markdown")
    else:
        await update.message.reply_text("📂 저장된 기준 파일이 없습니다. PDF를 업로드하세요.")


async def cmd_reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    d = _chat_dir(chat_id)
    removed = list(d.glob("latest_*.pdf"))
    for f in removed:
        f.unlink()
    _latest_pdf.pop(chat_id, None)
    await update.message.reply_text(f"🗑️ 기준 파일이 초기화되었습니다. ({len(removed)}개 삭제)")


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "📖 *사용 방법*\n\n"
        "1. 텔레그램 채팅에 PDF 파일을 업로드합니다.\n"
        "2. 첫 업로드는 기준 파일로 저장됩니다.\n"
        "3. 이후 업로드된 PDF는 기준 파일과 비교되어\n"
        "   변경된 페이지, 추가/삭제된 내용을 알려줍니다.\n"
        "4. 비교 후 새 파일이 새 기준 파일로 저장됩니다.\n\n"
        "*명령어*\n"
        "  /status — 현재 기준 파일 확인\n"
        "  /reset  — 기준 파일 초기화\n"
        "  /start  — 시작 메시지",
        parse_mode="Markdown",
    )


async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    doc = update.message.document
    if not doc.mime_type == "application/pdf":
        return  # PDF가 아니면 무시

    chat_id = update.effective_chat.id
    file_name = doc.file_name or f"upload_{doc.file_id}.pdf"

    await update.message.reply_text(f"⏳ `{file_name}` 다운로드 중...", parse_mode="Markdown")

    # 파일 다운로드
    tg_file = await context.bot.get_file(doc.file_id)
    new_path = _chat_dir(chat_id) / f"new_{doc.file_id}.pdf"
    await tg_file.download_to_drive(str(new_path))

    # 이전 파일 확인
    old_path = _latest_pdf.get(chat_id) or _load_latest_from_disk(chat_id)

    if old_path is None or not old_path.exists():
        # 기준 파일 없음 → 최초 등록
        latest_path = _chat_dir(chat_id) / f"latest_{file_name}"
        shutil.move(str(new_path), str(latest_path))
        _latest_pdf[chat_id] = latest_path
        await update.message.reply_text(
            f"✅ 기준 파일로 저장되었습니다.\n📄 파일명: `{file_name}`\n\n"
            "다음 PDF 업로드 시 이 파일과 비교합니다.",
            parse_mode="Markdown",
        )
        return

    # 비교 수행
    await update.message.reply_text("🔍 이전 파일과 비교 중...")
    try:
        result = compare_pdfs(old_path, new_path)
    except Exception as e:
        logger.exception("PDF 비교 중 오류 발생")
        await update.message.reply_text(f"❌ 비교 중 오류 발생:\n`{e}`", parse_mode="Markdown")
        new_path.unlink(missing_ok=True)
        return

    # 요약 전송
    summary = result.summary
    await update.message.reply_text(summary)

    # 상세 diff 전송 (변경사항 있을 때만)
    if not result.is_identical:
        detail = result.detailed_diff(max_pages=5)
        if detail:
            # 텔레그램 메시지 길이 제한(4096자)
            if len(detail) > 3800:
                detail = detail[:3800] + "\n...(이하 생략)"
            await update.message.reply_text(f"📋 *상세 변경 내용*\n\n```\n{detail}\n```", parse_mode="Markdown")

    # 새 파일을 기준 파일로 저장
    old_path.unlink(missing_ok=True)
    latest_path = _chat_dir(chat_id) / f"latest_{file_name}"
    shutil.move(str(new_path), str(latest_path))
    _latest_pdf[chat_id] = latest_path

    if not result.is_identical:
        await update.message.reply_text("💾 새 파일이 기준 파일로 업데이트되었습니다.")


def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN 환경변수가 설정되지 않았습니다. .env 파일을 확인하세요.")

    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("reset", cmd_reset))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(MessageHandler(filters.Document.PDF, handle_document))

    logger.info("봇 시작...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
