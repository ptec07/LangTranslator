"""
PDF 생성 모듈

PyMuPDF를 사용하여 번역된 텍스트로 새 PDF를 생성합니다.
한글 폰트를 지원하며 원본 레이아웃을 최대한 보존합니다.
"""

import logging
from dataclasses import dataclass
from pathlib import Path

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)


class PDFGenerationError(Exception):
    """PDF 생성 관련 오류"""

    pass


@dataclass
class PageLayout:
    """페이지 레이아웃 설정"""

    width: float = 595.0  # A4 너비 (포인트)
    height: float = 842.0  # A4 높이 (포인트)
    margin_top: float = 50.0
    margin_bottom: float = 50.0
    margin_left: float = 50.0
    margin_right: float = 50.0
    font_size: float = 11.0
    line_spacing: float = 1.5


class PDFGenerator:
    """
    PDF 생성기

    번역된 텍스트로 새로운 PDF 문서를 생성합니다.
    한글 폰트를 지원하며 페이지 레이아웃을 커스터마이징할 수 있습니다.

    Example:
        >>> generator = PDFGenerator()
        >>> pages = [("Page 1 translated text", None), ("Page 2 text", None)]
        >>> generator.generate(pages, "output.pdf")
    """

    # 한글을 지원하는 기본 폰트 (PyMuPDF 내장)
    DEFAULT_KOREAN_FONT = "korea"  # PyMuPDF의 내장 한글 폰트

    def __init__(self, layout: PageLayout | None = None) -> None:
        """
        PDFGenerator 초기화

        Args:
            layout: 페이지 레이아웃 설정. None이면 기본값 사용.
        """
        self._layout = layout or PageLayout()
        logger.info(
            "PDFGenerator 초기화: page=%.0fx%.0f, font_size=%.1f",
            self._layout.width,
            self._layout.height,
            self._layout.font_size,
        )

    @property
    def layout(self) -> PageLayout:
        """현재 페이지 레이아웃"""
        return self._layout

    def _get_text_rect(self) -> fitz.Rect:
        """텍스트 영역 계산"""
        return fitz.Rect(
            self._layout.margin_left,
            self._layout.margin_top,
            self._layout.width - self._layout.margin_right,
            self._layout.height - self._layout.margin_bottom,
        )

    def generate(
        self,
        pages: list[tuple[str, dict | None]],
        output_path: Path | str,
        title: str | None = None,
        author: str | None = None,
    ) -> Path:
        """
        번역된 텍스트로 PDF 생성

        Args:
            pages: (텍스트, 메타데이터) 튜플 리스트. 메타데이터는 선택 사항.
            output_path: 출력 PDF 파일 경로
            title: PDF 제목 메타데이터
            author: PDF 작성자 메타데이터

        Returns:
            Path: 생성된 PDF 파일 경로

        Raises:
            PDFGenerationError: PDF 생성 실패 시
        """
        output = Path(output_path)
        logger.info("PDF 생성 시작: %s (%d 페이지)", output.name, len(pages))

        try:
            # 새 PDF 문서 생성
            doc = fitz.open()

            # 메타데이터 설정
            if title or author:
                doc.set_metadata(
                    {
                        "title": title or "",
                        "author": author or "Lang Translator",
                        "creator": "Lang Translator",
                        "producer": "PyMuPDF",
                    }
                )

            # 각 페이지 생성
            for idx, (text, _metadata) in enumerate(pages, 1):
                self._add_page(doc, text, idx)
                logger.debug("페이지 %d 생성 완료", idx)

            # 출력 디렉토리 생성
            output.parent.mkdir(parents=True, exist_ok=True)

            # PDF 저장
            doc.save(output)
            doc.close()

            logger.info("PDF 생성 완료: %s", output)
            return output

        except Exception as e:
            raise PDFGenerationError(f"PDF 생성 실패: {e}") from e

    def _add_page(self, doc: fitz.Document, text: str, page_num: int) -> None:
        """페이지 추가"""
        # 새 페이지 생성
        page = doc.new_page(
            width=self._layout.width,
            height=self._layout.height,
        )

        # 텍스트 영역 계산
        text_rect = self._get_text_rect()

        # 텍스트 삽입 (한글 폰트 사용)
        # PyMuPDF의 insert_textbox는 자동 줄바꿈을 지원
        try:
            # 한글 폰트로 텍스트 삽입 시도
            page.insert_textbox(
                text_rect,
                text,
                fontname=self.DEFAULT_KOREAN_FONT,
                fontsize=self._layout.font_size,
                align=fitz.TEXT_ALIGN_LEFT,
            )
        except Exception:
            # 폴백: 기본 폰트 사용 (한글이 깨질 수 있음)
            logger.warning("한글 폰트 사용 실패, 기본 폰트로 폴백")
            page.insert_textbox(
                text_rect,
                text,
                fontsize=self._layout.font_size,
                align=fitz.TEXT_ALIGN_LEFT,
            )

        # 페이지 번호 추가
        footer_rect = fitz.Rect(
            self._layout.margin_left,
            self._layout.height - 30,
            self._layout.width - self._layout.margin_right,
            self._layout.height - 10,
        )
        page.insert_textbox(
            footer_rect,
            f"- {page_num} -",
            fontsize=9,
            align=fitz.TEXT_ALIGN_CENTER,
        )

    def generate_from_pages(
        self,
        translated_pages: list[str],
        output_path: Path | str,
        title: str | None = None,
    ) -> Path:
        """
        페이지 리스트로 PDF 생성 (간편 인터페이스)

        Args:
            translated_pages: 번역된 텍스트 리스트 (페이지별)
            output_path: 출력 PDF 파일 경로
            title: PDF 제목

        Returns:
            Path: 생성된 PDF 파일 경로
        """
        pages = [(text, None) for text in translated_pages]
        return self.generate(pages, output_path, title=title)

    def generate_preview(
        self,
        text: str,
        output_path: Path | str,
    ) -> Path:
        """
        단일 페이지 미리보기 PDF 생성

        Args:
            text: 미리보기할 텍스트
            output_path: 출력 PDF 파일 경로

        Returns:
            Path: 생성된 PDF 파일 경로
        """
        return self.generate([(text, None)], output_path, title="Preview")
