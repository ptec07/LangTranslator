"""
TextChunker 모듈 테스트

텍스트 청킹 기능을 테스트합니다.
"""

import pytest

from lang_translator.core.chunker import TextChunk, TextChunker


class TestTextChunk:
    """TextChunk 데이터클래스 테스트"""

    def test_creation(self):
        """TextChunk 생성"""
        chunk = TextChunk(
            index=0,
            text="Hello World",
            char_count=11,
            is_first=True,
            is_last=False,
            page_number=1,
        )

        assert chunk.index == 0
        assert chunk.text == "Hello World"
        assert chunk.char_count == 11
        assert chunk.is_first is True
        assert chunk.is_last is False
        assert chunk.page_number == 1


class TestTextChunker:
    """TextChunker 테스트"""

    def test_init_default_settings(self, test_settings):
        """기본 설정으로 초기화"""
        chunker = TextChunker(settings=test_settings)
        assert chunker.max_size == 500  # test_settings의 chunk_size

    def test_init_custom_max_size(self, test_settings):
        """커스텀 max_size로 초기화"""
        chunker = TextChunker(max_size=1000, settings=test_settings)
        assert chunker.max_size == 1000

    def test_chunk_empty_text(self, test_settings):
        """빈 텍스트 청킹"""
        chunker = TextChunker(settings=test_settings)
        chunks = chunker.chunk("")

        assert chunks == []

    def test_chunk_whitespace_only(self, test_settings):
        """공백만 있는 텍스트 청킹"""
        chunker = TextChunker(settings=test_settings)
        chunks = chunker.chunk("   \n\n   ")

        assert chunks == []

    def test_chunk_small_text(self, test_settings):
        """작은 텍스트는 단일 청크"""
        chunker = TextChunker(max_size=500, settings=test_settings)
        text = "This is a small text."

        chunks = chunker.chunk(text)

        assert len(chunks) == 1
        assert chunks[0].text == text
        assert chunks[0].is_first is True
        assert chunks[0].is_last is True

    def test_chunk_preserves_paragraphs(self, test_settings):
        """문단 구조 보존"""
        chunker = TextChunker(max_size=500, settings=test_settings)
        text = """First paragraph with some content.

Second paragraph with more content.

Third paragraph at the end."""

        chunks = chunker.chunk(text)

        # 작은 텍스트이므로 단일 청크
        assert len(chunks) == 1
        assert "First paragraph" in chunks[0].text
        assert "Second paragraph" in chunks[0].text
        assert "Third paragraph" in chunks[0].text

    def test_chunk_large_text(self, large_text, test_settings):
        """대용량 텍스트 청킹"""
        chunker = TextChunker(max_size=1000, settings=test_settings)

        chunks = chunker.chunk(large_text)

        # 여러 청크로 분할되어야 함
        assert len(chunks) > 1

        # 모든 청크가 max_size 이하
        for chunk in chunks:
            assert chunk.char_count <= 1000

        # 첫 번째와 마지막 청크 표시
        assert chunks[0].is_first is True
        assert chunks[-1].is_last is True

        # 중간 청크들은 first/last가 False
        for chunk in chunks[1:-1]:
            assert chunk.is_first is False
            assert chunk.is_last is False

    def test_chunk_with_page_number(self, test_settings):
        """페이지 번호 포함"""
        chunker = TextChunker(max_size=500, settings=test_settings)
        text = "Page content here."

        chunks = chunker.chunk(text, page_number=5)

        assert chunks[0].page_number == 5

    def test_chunk_pages_multiple(self, sample_pages, test_settings):
        """여러 페이지 청킹"""
        chunker = TextChunker(max_size=100, settings=test_settings)

        page_tuples = [(i + 1, text) for i, text in enumerate(sample_pages)]
        chunks = chunker.chunk_pages(page_tuples)

        # 모든 청크에 인덱스가 순차적으로 할당됨
        for i, chunk in enumerate(chunks):
            assert chunk.index == i

        # 첫 번째와 마지막 청크 표시
        assert chunks[0].is_first is True
        assert chunks[-1].is_last is True

    def test_chunk_very_long_sentence(self, test_settings):
        """매우 긴 문장 강제 분할"""
        chunker = TextChunker(max_size=100, settings=test_settings)

        # 청크 크기보다 긴 단일 문장
        long_sentence = "A" * 250  # 250자

        chunks = chunker.chunk(long_sentence)

        # 강제로 분할되어야 함
        assert len(chunks) >= 2

        # 원본 텍스트가 모두 포함됨
        combined = "".join(chunk.text for chunk in chunks)
        assert len(combined) == 250

    def test_estimate_chunks(self, test_settings):
        """청크 수 추정"""
        chunker = TextChunker(max_size=100, settings=test_settings)

        # 250자 텍스트 -> 최소 3청크 예상
        text = "A" * 250
        estimate = chunker.estimate_chunks(text)

        assert estimate >= 3

    def test_estimate_chunks_empty(self, test_settings):
        """빈 텍스트 청크 수 추정"""
        chunker = TextChunker(settings=test_settings)

        assert chunker.estimate_chunks("") == 0
        assert chunker.estimate_chunks(None) == 0

    def test_normalize_text_multiple_spaces(self, test_settings):
        """여러 공백 정규화"""
        chunker = TextChunker(settings=test_settings)

        text = "Hello    World   Test"
        normalized = chunker._normalize_text(text)

        assert "    " not in normalized
        assert "Hello World Test" == normalized

    def test_normalize_text_multiple_newlines(self, test_settings):
        """여러 줄바꿈 정규화"""
        chunker = TextChunker(settings=test_settings)

        text = "Hello\n\n\n\n\nWorld"
        normalized = chunker._normalize_text(text)

        # 3개 이상의 줄바꿈은 2개로
        assert "\n\n\n" not in normalized
        assert "Hello\n\nWorld" == normalized

    def test_split_paragraphs(self, test_settings):
        """문단 분리"""
        chunker = TextChunker(settings=test_settings)

        text = "Para 1.\n\nPara 2.\n\nPara 3."
        paragraphs = chunker._split_paragraphs(text)

        assert len(paragraphs) == 3
        assert paragraphs[0] == "Para 1."
        assert paragraphs[1] == "Para 2."
        assert paragraphs[2] == "Para 3."

    def test_split_sentences(self, test_settings):
        """문장 분리"""
        chunker = TextChunker(settings=test_settings)

        text = "First sentence. Second sentence! Third sentence?"
        sentences = chunker._split_sentences(text)

        assert len(sentences) == 3

    def test_chunk_index_continuity(self, test_settings):
        """청크 인덱스 연속성"""
        chunker = TextChunker(max_size=50, settings=test_settings)

        page_tuples = [
            (1, "A" * 100),  # 여러 청크
            (2, "B" * 100),  # 여러 청크
        ]
        chunks = chunker.chunk_pages(page_tuples)

        # 인덱스가 연속적인지 확인
        for i, chunk in enumerate(chunks):
            assert chunk.index == i
