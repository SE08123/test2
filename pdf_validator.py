"""PDF 비교 및 검증 모듈"""

import difflib
import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import fitz  # PyMuPDF


@dataclass
class PageDiff:
    page_num: int
    old_text: str
    new_text: str
    added_lines: list[str] = field(default_factory=list)
    removed_lines: list[str] = field(default_factory=list)
    changed: bool = False


@dataclass
class PDFCompareResult:
    is_identical: bool
    old_file: str
    new_file: str
    old_page_count: int
    new_page_count: int
    old_hash: str
    new_hash: str
    page_diffs: list[PageDiff] = field(default_factory=list)
    added_pages: list[int] = field(default_factory=list)
    removed_pages: list[int] = field(default_factory=list)

    @property
    def summary(self) -> str:
        lines = []
        if self.is_identical:
            lines.append("✅ 파일이 동일합니다.")
        else:
            lines.append("🔍 변경사항이 감지되었습니다.")

        lines.append(f"📄 이전 파일: {self.old_file} ({self.old_page_count}페이지)")
        lines.append(f"📄 새 파일: {self.new_file} ({self.new_page_count}페이지)")

        if self.old_hash == self.new_hash:
            lines.append("🔒 해시: 동일 (내용 무변경)")
        else:
            lines.append(f"🔑 이전 해시(MD5): {self.old_hash[:12]}...")
            lines.append(f"🔑 새 해시(MD5): {self.new_hash[:12]}...")

        if self.removed_pages:
            lines.append(f"➖ 삭제된 페이지: {self.removed_pages}")
        if self.added_pages:
            lines.append(f"➕ 추가된 페이지: {self.added_pages}")

        changed_pages = [d.page_num for d in self.page_diffs if d.changed]
        if changed_pages:
            lines.append(f"✏️ 변경된 페이지: {changed_pages}")

        return "\n".join(lines)

    def detailed_diff(self, max_pages: int = 5) -> str:
        """상세 diff 텍스트 반환 (최대 max_pages 페이지)"""
        if self.is_identical:
            return "변경사항 없음"

        parts = []
        shown = 0
        for diff in self.page_diffs:
            if not diff.changed:
                continue
            if shown >= max_pages:
                remaining = sum(1 for d in self.page_diffs if d.changed) - shown
                if remaining > 0:
                    parts.append(f"... 외 {remaining}페이지 더 변경됨")
                break

            parts.append(f"━━━ 페이지 {diff.page_num} ━━━")
            for line in diff.removed_lines[:10]:
                parts.append(f"➖ {line}")
            for line in diff.added_lines[:10]:
                parts.append(f"➕ {line}")
            if len(diff.removed_lines) > 10 or len(diff.added_lines) > 10:
                parts.append(f"  (변경 내용 생략됨)")
            shown += 1

        return "\n".join(parts) if parts else "텍스트 변경사항 없음 (이미지/포맷 변경 가능)"


def _file_md5(path: Path) -> str:
    md5 = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            md5.update(chunk)
    return md5.hexdigest()


def _extract_pages(path: Path) -> dict[int, str]:
    """페이지 번호(1-based) -> 텍스트 딕셔너리 반환"""
    doc = fitz.open(str(path))
    pages = {}
    try:
        for i, page in enumerate(doc, start=1):
            pages[i] = page.get_text()
    finally:
        doc.close()
    return pages


def compare_pdfs(old_path: Path, new_path: Path) -> PDFCompareResult:
    """두 PDF 파일을 비교하여 결과 반환"""
    old_hash = _file_md5(old_path)
    new_hash = _file_md5(new_path)

    old_pages = _extract_pages(old_path)
    new_pages = _extract_pages(new_path)

    old_count = len(old_pages)
    new_count = len(new_pages)

    is_identical = old_hash == new_hash

    all_page_nums = set(old_pages) | set(new_pages)
    removed_pages = sorted(set(old_pages) - set(new_pages))
    added_pages = sorted(set(new_pages) - set(old_pages))

    page_diffs: list[PageDiff] = []
    for num in sorted(all_page_nums):
        old_text = old_pages.get(num, "")
        new_text = new_pages.get(num, "")

        if old_text == new_text:
            continue

        old_lines = old_text.splitlines()
        new_lines = new_text.splitlines()
        diff = list(difflib.ndiff(old_lines, new_lines))
        removed = [l[2:] for l in diff if l.startswith("- ")]
        added = [l[2:] for l in diff if l.startswith("+ ")]

        page_diffs.append(PageDiff(
            page_num=num,
            old_text=old_text,
            new_text=new_text,
            added_lines=added,
            removed_lines=removed,
            changed=True,
        ))

    return PDFCompareResult(
        is_identical=is_identical,
        old_file=old_path.name,
        new_file=new_path.name,
        old_page_count=old_count,
        new_page_count=new_count,
        old_hash=old_hash,
        new_hash=new_hash,
        page_diffs=page_diffs,
        added_pages=added_pages,
        removed_pages=removed_pages,
    )
