"""
PDF 텍스트 추출 모듈

PyMuPDF(fitz)를 사용하여 PDF 파일에서 텍스트를 추출합니다.
페이지별 구조를 유지하고 메타데이터를 함께 추출합니다.
"""

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

import fitz  # PyMuPDF

from lang_translator.config.settings import Settings, get_settings

logger = logging.getLogger(__name__)


class PDFExtractionError(Exception):
    """PDF 추출 관련 오류"""

    pass


class PDFFileSizeError(PDFExtractionError):
    """파일 크기 초과 오류"""

    pass


class PDFPageLimitError(PDFExtractionError):
    """페이지 수 초과 오류"""

    pass


class PDFPasswordError(PDFExtractionError):
    """암호화된 PDF 오류"""

    pass


@dataclass
class PageContent:
    """페이지별 추출 결과를 담는 데이터 클래스"""

    page_number: int  # 1-based 페이지 번호
    text: str
    width: float
    height: float
    char_count: int = field(init=False)

    def __post_init__(self) -> None:
        self.char_count = len(self.text)


@dataclass
class PDFMetadata:
    """PDF 메타데이터"""

    title: str | None
    author: str | None
    subject: str | None
    creator: str | None
    producer: str | None
    page_count: int
    file_size_bytes: int


class PDFExtractor:
    """
    PDF 텍스트 추출기

    PyMuPDF를 사용하여 PDF 파일에서 텍스트를 추출합니다.
    페이지별 구조를 유지하고 파일 크기 및 페이지 수 제한을 검증합니다.

    Example:
        >>> extractor = PDFExtractor()
        >>> for page in extractor.extract("document.pdf"):
        ...     print(f"Page {page.page_number}: {page.char_count} chars")
    """

    def __init__(self, settings: Settings | None = None) -> None:
        """
        PDFExtractor 초기화

        Args:
            settings: 설정 인스턴스. None이면 기본 설정 사용.
        """
        self._settings = settings or get_settings()
        logger.info(
            "PDFExtractor 초기화: max_size=%dMB, max_pages=%d",
            self._settings.max_file_size_mb,
            self._settings.max_pages,
        )

    def validate_file(self, file_path: Path | str) -> None:
        """
        PDF 파일 유효성 검증

        Args:
            file_path: PDF 파일 경로

        Raises:
            FileNotFoundError: 파일이 존재하지 않을 때
            PDFFileSizeError: 파일 크기 초과 시
            PDFPasswordError: 암호화된 PDF일 때
            PDFPageLimitError: 페이지 수 초과 시
        """
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"파일을 찾을 수 없습니다: {path}")

        if not path.suffix.lower() == ".pdf":
            raise PDFExtractionError(f"PDF 파일이 아닙니다: {path}")

        # 파일 크기 확인
        file_size = path.stat().st_size
        max_size = self._settings.get_max_file_size_bytes()
        if file_size > max_size:
            raise PDFFileSizeError(
                f"파일 크기 초과: {file_size / (1024*1024):.1f}MB > {self._settings.max_file_size_mb}MB"
            )

        # PDF 열기 및 암호화/페이지 수 확인
        try:
            doc = fitz.open(path)
        except Exception as e:
            raise PDFExtractionError(f"PDF 파일을 열 수 없습니다: {e}") from e

        try:
            if doc.is_encrypted:
                raise PDFPasswordError("암호화된 PDF는 지원하지 않습니다")

            if doc.page_count > self._settings.max_pages:
                raise PDFPageLimitError(
                    f"페이지 수 초과: {doc.page_count} > {self._settings.max_pages}"
                )
        finally:
            doc.close()

    def get_metadata(self, file_path: Path | str) -> PDFMetadata:
        """
        PDF 메타데이터 추출

        Args:
            file_path: PDF 파일 경로

        Returns:
            PDFMetadata: 문서 메타데이터

        Raises:
            PDFExtractionError: 메타데이터 추출 실패 시
        """
        path = Path(file_path)

        try:
            doc = fitz.open(path)
        except Exception as e:
            raise PDFExtractionError(f"PDF 파일을 열 수 없습니다: {e}") from e

        try:
            metadata = doc.metadata
            return PDFMetadata(
                title=metadata.get("title") or None,
                author=metadata.get("author") or None,
                subject=metadata.get("subject") or None,
                creator=metadata.get("creator") or None,
                producer=metadata.get("producer") or None,
                page_count=doc.page_count,
                file_size_bytes=path.stat().st_size,
            )
        finally:
            doc.close()

    def extract(self, file_path: Path | str) -> Iterator[PageContent]:
        """
        PDF 텍스트 추출 (제너레이터)

        메모리 효율적인 페이지 단위 추출을 수행합니다.

        Args:
            file_path: PDF 파일 경로

        Yields:
            PageContent: 페이지별 추출 결과

        Raises:
            PDFExtractionError: 추출 실패 시
        """
        path = Path(file_path)
        self.validate_file(path)

        logger.info("PDF 텍스트 추출 시작: %s", path.name)

        try:
            doc = fitz.open(path)
        except Exception as e:
            raise PDFExtractionError(f"PDF 파일을 열 수 없습니다: {e}") from e

        try:
            for page_num in range(doc.page_count):
                page = doc[page_num]
                text = page.get_text("text")
                rect = page.rect

                page_content = PageContent(
                    page_number=page_num + 1,  # 1-based
                    text=text,
                    width=rect.width,
                    height=rect.height,
                )

                logger.debug(
                    "페이지 %d 추출 완료: %d자",
                    page_content.page_number,
                    page_content.char_count,
                )

                yield page_content

        except Exception as e:
            raise PDFExtractionError(f"텍스트 추출 실패: {e}") from e
        finally:
            doc.close()

        logger.info("PDF 텍스트 추출 완료")

    def extract_all(self, file_path: Path | str) -> list[PageContent]:
        """
        PDF 전체 텍스트 추출 (리스트)

        모든 페이지를 한 번에 추출합니다.
        대용량 PDF의 경우 extract() 제너레이터 사용을 권장합니다.

        Args:
            file_path: PDF 파일 경로

        Returns:
            list[PageContent]: 모든 페이지의 추출 결과
        """
        return list(self.extract(file_path))

    def get_full_text(self, file_path: Path | str) -> str:
        """
        PDF 전체 텍스트를 단일 문자열로 추출

        페이지 구분 없이 전체 텍스트를 연결합니다.

        Args:
            file_path: PDF 파일 경로

        Returns:
            str: 전체 텍스트
        """
        pages = self.extract_all(file_path)
        return "\n\n".join(page.text for page in pages)

    def get_page_count(self, file_path: Path | str) -> int:
        """
        PDF 페이지 수 반환

        Args:
            file_path: PDF 파일 경로

        Returns:
            int: 페이지 수
        """
        path = Path(file_path)

        try:
            doc = fitz.open(path)
            count = doc.page_count
            doc.close()
            return count
        except Exception as e:
            raise PDFExtractionError(f"페이지 수 확인 실패: {e}") from e
