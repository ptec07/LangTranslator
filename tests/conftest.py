"""
pytest 공통 설정 및 픽스처

테스트 전역에서 사용하는 픽스처와 설정을 정의합니다.
"""

import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from lang_translator.config.settings import Settings


@pytest.fixture
def temp_dir():
    """임시 디렉토리 픽스처"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def test_settings():
    """테스트용 Settings 픽스처"""
    return Settings(
        ollama_host="http://localhost:11434",
        model_name="test-model",
        chunk_size=500,
        temperature=0.3,
        max_retries=2,
        max_file_size_mb=10,
        max_pages=50,
        log_level="DEBUG",
    )


@pytest.fixture
def sample_text():
    """샘플 영어 텍스트"""
    return """This is a sample English text for testing.
It contains multiple sentences and paragraphs.

This is the second paragraph with more content.
The translation should preserve the paragraph structure.

Finally, this is the third and last paragraph.
It helps verify that chunking works correctly."""


@pytest.fixture
def sample_pages():
    """샘플 페이지 데이터"""
    return [
        "Page 1 content. This is the first page of the document.",
        "Page 2 content. This is the second page with more text.",
        "Page 3 content. Final page of the test document.",
    ]


@pytest.fixture
def mock_ollama_client():
    """Ollama 클라이언트 모킹"""
    mock = MagicMock()
    mock.is_connected.return_value = True
    mock.is_model_available.return_value = True

    # 동기 번역 모킹
    mock.translate.return_value = MagicMock(
        original_text="Hello",
        translated_text="안녕하세요",
        model="test-model",
    )

    # 비동기 번역 모킹
    async_mock = AsyncMock(
        return_value=MagicMock(
            original_text="Hello",
            translated_text="안녕하세요",
            model="test-model",
        )
    )
    mock.translate_async = async_mock

    return mock


@pytest.fixture
def sample_pdf_path(temp_dir):
    """샘플 PDF 파일 생성 픽스처"""
    import fitz  # PyMuPDF

    pdf_path = temp_dir / "sample.pdf"

    # 간단한 PDF 생성
    doc = fitz.open()
    for i in range(3):
        page = doc.new_page()
        text = f"This is page {i + 1} content.\nIt contains some sample text for testing."
        page.insert_text((50, 50), text)

    doc.save(pdf_path)
    doc.close()

    return pdf_path


@pytest.fixture
def large_text():
    """청킹 테스트용 대용량 텍스트"""
    paragraph = "This is a test sentence. " * 50  # ~1000자 문단
    return "\n\n".join([paragraph] * 5)  # 5개 문단, 총 ~5000자
