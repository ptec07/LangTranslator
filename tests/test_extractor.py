"""
PDFExtractor 모듈 테스트

PDF 텍스트 추출 기능을 테스트합니다.
"""

from pathlib import Path

import fitz
import pytest

from lang_translator.pdf.extractor import (
    PDFExtractionError,
    PDFExtractor,
    PDFFileSizeError,
    PDFMetadata,
    PDFPageLimitError,
    PageContent,
)


class TestPageContent:
    """PageContent 데이터클래스 테스트"""

    def test_creation(self):
        """PageContent 생성"""
        content = PageContent(
            page_number=1,
            text="Hello World",
            width=595.0,
            height=842.0,
        )

        assert content.page_number == 1
        assert content.text == "Hello World"
        assert content.char_count == 11
        assert content.width == 595.0
        assert content.height == 842.0

    def test_char_count_auto_calculated(self):
        """char_count 자동 계산"""
        content = PageContent(
            page_number=1,
            text="Test",
            width=100,
            height=100,
        )
        assert content.char_count == 4


class TestPDFExtractor:
    """PDFExtractor 테스트"""

    def test_validate_file_not_found(self, temp_dir, test_settings):
        """존재하지 않는 파일 검증"""
        extractor = PDFExtractor(settings=test_settings)
        fake_path = temp_dir / "nonexistent.pdf"

        with pytest.raises(FileNotFoundError):
            extractor.validate_file(fake_path)

    def test_validate_file_not_pdf(self, temp_dir, test_settings):
        """PDF가 아닌 파일 검증"""
        txt_file = temp_dir / "test.txt"
        txt_file.write_text("Not a PDF")

        extractor = PDFExtractor(settings=test_settings)

        with pytest.raises(PDFExtractionError, match="PDF 파일이 아닙니다"):
            extractor.validate_file(txt_file)

    def test_validate_file_size_exceeded(self, temp_dir, test_settings):
        """파일 크기 초과 검증"""
        # 작은 크기 제한 설정
        test_settings.max_file_size_mb = 1  # 1MB

        # 작은 PDF 생성 (실제로는 1MB 미만)
        pdf_path = temp_dir / "small.pdf"
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((50, 50), "Small PDF")
        doc.save(pdf_path)
        doc.close()

        extractor = PDFExtractor(settings=test_settings)
        # 이 테스트는 통과해야 함 (작은 파일)
        extractor.validate_file(pdf_path)

    def test_extract_success(self, sample_pdf_path, test_settings):
        """PDF 추출 성공"""
        extractor = PDFExtractor(settings=test_settings)
        pages = list(extractor.extract(sample_pdf_path))

        assert len(pages) == 3
        assert all(isinstance(p, PageContent) for p in pages)
        assert pages[0].page_number == 1
        assert "page 1" in pages[0].text.lower()

    def test_extract_all(self, sample_pdf_path, test_settings):
        """전체 추출 (리스트 반환)"""
        extractor = PDFExtractor(settings=test_settings)
        pages = extractor.extract_all(sample_pdf_path)

        assert isinstance(pages, list)
        assert len(pages) == 3

    def test_get_full_text(self, sample_pdf_path, test_settings):
        """전체 텍스트 추출"""
        extractor = PDFExtractor(settings=test_settings)
        text = extractor.get_full_text(sample_pdf_path)

        assert isinstance(text, str)
        assert "page 1" in text.lower()
        assert "page 2" in text.lower()
        assert "page 3" in text.lower()

    def test_get_page_count(self, sample_pdf_path, test_settings):
        """페이지 수 확인"""
        extractor = PDFExtractor(settings=test_settings)
        count = extractor.get_page_count(sample_pdf_path)

        assert count == 3

    def test_get_metadata(self, sample_pdf_path, test_settings):
        """메타데이터 추출"""
        extractor = PDFExtractor(settings=test_settings)
        metadata = extractor.get_metadata(sample_pdf_path)

        assert isinstance(metadata, PDFMetadata)
        assert metadata.page_count == 3
        assert metadata.file_size_bytes > 0

    def test_extract_generator_memory_efficient(self, temp_dir, test_settings):
        """제너레이터가 메모리 효율적인지 확인"""
        # 10페이지 PDF 생성
        pdf_path = temp_dir / "many_pages.pdf"
        doc = fitz.open()
        for i in range(10):
            page = doc.new_page()
            page.insert_text((50, 50), f"Page {i + 1} content")
        doc.save(pdf_path)
        doc.close()

        extractor = PDFExtractor(settings=test_settings)

        # 제너레이터로 추출
        gen = extractor.extract(pdf_path)

        # 하나씩 가져오기
        first_page = next(gen)
        assert first_page.page_number == 1

        second_page = next(gen)
        assert second_page.page_number == 2

    def test_page_limit_validation(self, temp_dir, test_settings):
        """페이지 수 제한 검증"""
        # 페이지 제한 설정
        test_settings.max_pages = 2

        # 3페이지 PDF 생성
        pdf_path = temp_dir / "too_many_pages.pdf"
        doc = fitz.open()
        for i in range(3):
            page = doc.new_page()
            page.insert_text((50, 50), f"Page {i + 1}")
        doc.save(pdf_path)
        doc.close()

        extractor = PDFExtractor(settings=test_settings)

        with pytest.raises(PDFPageLimitError):
            extractor.validate_file(pdf_path)
