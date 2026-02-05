"""
PDF 처리 모듈

PyMuPDF를 사용하여 PDF 텍스트 추출 및 생성 기능을 제공합니다.
페이지별 구조를 유지하며 한글 폰트를 지원합니다.
"""

from lang_translator.pdf.extractor import PDFExtractor, PDFExtractionError, PageContent
from lang_translator.pdf.generator import PDFGenerator, PDFGenerationError

__all__ = [
    "PDFExtractor",
    "PDFExtractionError",
    "PageContent",
    "PDFGenerator",
    "PDFGenerationError",
]
