"""
PDFGenerator 모듈 테스트

PDF 생성 기능을 테스트합니다.
"""

from pathlib import Path

import fitz
import pytest

from lang_translator.pdf.generator import (
    PDFGenerationError,
    PDFGenerator,
    PageLayout,
)


class TestPageLayout:
    """PageLayout 데이터클래스 테스트"""

    def test_default_values(self):
        """기본값 확인"""
        layout = PageLayout()

        assert layout.width == 595.0  # A4
        assert layout.height == 842.0  # A4
        assert layout.margin_top == 50.0
        assert layout.margin_bottom == 50.0
        assert layout.margin_left == 50.0
        assert layout.margin_right == 50.0
        assert layout.font_size == 11.0
        assert layout.line_spacing == 1.5

    def test_custom_values(self):
        """커스텀 값 설정"""
        layout = PageLayout(
            width=612,  # Letter
            height=792,  # Letter
            margin_top=72,
            font_size=12,
        )

        assert layout.width == 612
        assert layout.height == 792
        assert layout.margin_top == 72
        assert layout.font_size == 12


class TestPDFGenerator:
    """PDFGenerator 테스트"""

    def test_init_default_layout(self):
        """기본 레이아웃으로 초기화"""
        generator = PDFGenerator()
        assert generator.layout.width == 595.0

    def test_init_custom_layout(self):
        """커스텀 레이아웃으로 초기화"""
        layout = PageLayout(width=612, height=792)
        generator = PDFGenerator(layout=layout)
        assert generator.layout.width == 612

    def test_generate_single_page(self, temp_dir):
        """단일 페이지 PDF 생성"""
        generator = PDFGenerator()
        output_path = temp_dir / "single.pdf"

        pages = [("This is test content.", None)]
        result = generator.generate(pages, output_path)

        assert result.exists()

        # 생성된 PDF 검증
        doc = fitz.open(result)
        assert doc.page_count == 1
        doc.close()

    def test_generate_multiple_pages(self, temp_dir):
        """다중 페이지 PDF 생성"""
        generator = PDFGenerator()
        output_path = temp_dir / "multiple.pdf"

        pages = [
            ("Page 1 content", None),
            ("Page 2 content", None),
            ("Page 3 content", None),
        ]
        result = generator.generate(pages, output_path)

        doc = fitz.open(result)
        assert doc.page_count == 3
        doc.close()

    def test_generate_with_korean_text(self, temp_dir):
        """한글 텍스트 PDF 생성"""
        generator = PDFGenerator()
        output_path = temp_dir / "korean.pdf"

        pages = [("안녕하세요. 한글 텍스트입니다.", None)]
        result = generator.generate(pages, output_path)

        assert result.exists()

        doc = fitz.open(result)
        assert doc.page_count == 1
        doc.close()

    def test_generate_with_metadata(self, temp_dir):
        """메타데이터 포함 PDF 생성"""
        generator = PDFGenerator()
        output_path = temp_dir / "metadata.pdf"

        pages = [("Content", None)]
        result = generator.generate(
            pages,
            output_path,
            title="Test Document",
            author="Test Author",
        )

        doc = fitz.open(result)
        metadata = doc.metadata

        assert metadata.get("title") == "Test Document"
        assert metadata.get("author") == "Test Author"
        doc.close()

    def test_generate_creates_parent_directory(self, temp_dir):
        """부모 디렉토리 자동 생성"""
        generator = PDFGenerator()
        output_path = temp_dir / "subdir" / "nested" / "output.pdf"

        pages = [("Content", None)]
        result = generator.generate(pages, output_path)

        assert result.exists()
        assert result.parent.exists()

    def test_generate_from_pages_simple(self, temp_dir):
        """간편 인터페이스로 PDF 생성"""
        generator = PDFGenerator()
        output_path = temp_dir / "simple.pdf"

        translated_pages = [
            "첫 번째 페이지입니다.",
            "두 번째 페이지입니다.",
        ]
        result = generator.generate_from_pages(translated_pages, output_path)

        doc = fitz.open(result)
        assert doc.page_count == 2
        doc.close()

    def test_generate_preview(self, temp_dir):
        """미리보기 PDF 생성"""
        generator = PDFGenerator()
        output_path = temp_dir / "preview.pdf"

        result = generator.generate_preview("Preview content here", output_path)

        doc = fitz.open(result)
        assert doc.page_count == 1
        metadata = doc.metadata
        assert metadata.get("title") == "Preview"
        doc.close()

    def test_generate_empty_pages(self, temp_dir):
        """빈 페이지 리스트"""
        generator = PDFGenerator()
        output_path = temp_dir / "empty.pdf"

        pages = []
        result = generator.generate(pages, output_path)

        doc = fitz.open(result)
        assert doc.page_count == 0
        doc.close()

    def test_generate_long_text_wrapping(self, temp_dir):
        """긴 텍스트 자동 줄바꿈"""
        generator = PDFGenerator()
        output_path = temp_dir / "long_text.pdf"

        long_text = "This is a very long text. " * 100
        pages = [(long_text, None)]
        result = generator.generate(pages, output_path)

        assert result.exists()

    def test_page_numbers_added(self, temp_dir):
        """페이지 번호 추가 확인"""
        generator = PDFGenerator()
        output_path = temp_dir / "numbered.pdf"

        pages = [("Page content", None), ("More content", None)]
        result = generator.generate(pages, output_path)

        doc = fitz.open(result)
        # 페이지 번호는 footer에 추가됨
        # 텍스트 검색으로 확인
        page1 = doc[0]
        text = page1.get_text()
        assert "- 1 -" in text

        page2 = doc[1]
        text = page2.get_text()
        assert "- 2 -" in text

        doc.close()
