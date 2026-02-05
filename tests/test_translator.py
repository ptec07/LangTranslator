"""
TranslationPipeline 모듈 테스트

번역 파이프라인의 전체 워크플로우를 테스트합니다.
"""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from lang_translator.core.translator import (
    CancellationToken,
    TranslationPipeline,
    TranslationProgress,
    TranslationResult,
    TranslationStatus,
)
from lang_translator.llm.gguf_client import GGUFConnectionError


class TestTranslationStatus:
    """TranslationStatus 열거형 테스트"""

    def test_all_statuses(self):
        """모든 상태값 확인"""
        statuses = [
            TranslationStatus.IDLE,
            TranslationStatus.EXTRACTING,
            TranslationStatus.CHUNKING,
            TranslationStatus.TRANSLATING,
            TranslationStatus.MERGING,
            TranslationStatus.COMPLETED,
            TranslationStatus.CANCELLED,
            TranslationStatus.ERROR,
        ]

        assert len(statuses) == 8


class TestTranslationProgress:
    """TranslationProgress 데이터클래스 테스트"""

    def test_creation(self):
        """Progress 객체 생성"""
        progress = TranslationProgress(
            status=TranslationStatus.TRANSLATING,
            current_page=5,
            total_pages=10,
            current_chunk=15,
            total_chunks=30,
            percentage=50.0,
            message="번역 중...",
        )

        assert progress.status == TranslationStatus.TRANSLATING
        assert progress.current_page == 5
        assert progress.percentage == 50.0

    def test_to_dict(self):
        """딕셔너리 변환"""
        progress = TranslationProgress(
            status=TranslationStatus.COMPLETED,
            percentage=100.0,
        )

        d = progress.to_dict()

        assert d["status"] == "completed"
        assert d["percentage"] == 100.0

    def test_error_field(self):
        """에러 필드"""
        progress = TranslationProgress(
            status=TranslationStatus.ERROR,
            error="Connection failed",
        )

        assert progress.error == "Connection failed"


class TestCancellationToken:
    """CancellationToken 테스트"""

    def test_initial_state(self):
        """초기 상태"""
        token = CancellationToken()
        assert token.is_cancelled is False

    def test_cancel(self):
        """취소 요청"""
        token = CancellationToken()
        token.cancel()
        assert token.is_cancelled is True

    def test_reset(self):
        """취소 상태 초기화"""
        token = CancellationToken()
        token.cancel()
        token.reset()
        assert token.is_cancelled is False


class TestTranslationResult:
    """TranslationResult 데이터클래스 테스트"""

    def test_success_result(self):
        """성공 결과"""
        result = TranslationResult(
            success=True,
            translated_pages=["Page 1", "Page 2"],
            total_chars_original=100,
            total_chars_translated=120,
            pages_count=2,
            chunks_count=4,
        )

        assert result.success is True
        assert len(result.translated_pages) == 2
        assert result.error_message is None

    def test_failure_result(self):
        """실패 결과"""
        result = TranslationResult(
            success=False,
            error_message="Translation failed",
        )

        assert result.success is False
        assert result.error_message == "Translation failed"
        assert result.translated_pages == []


class TestTranslationPipeline:
    """TranslationPipeline 테스트"""

    def test_init(self, test_settings):
        """파이프라인 초기화"""
        with patch("lang_translator.core.translator.GGUFClient"):
            with patch("lang_translator.core.translator.PDFExtractor"):
                pipeline = TranslationPipeline(settings=test_settings)
                assert pipeline is not None

    def test_check_llm_connection(self, test_settings, mock_gguf_client):
        """LLM 모델 로드 확인"""
        with patch("lang_translator.core.translator.GGUFClient") as mock_cls:
            mock_cls.return_value = mock_gguf_client

            pipeline = TranslationPipeline(settings=test_settings)
            assert pipeline.check_llm_connection() is True

    def test_check_ollama_connection_alias(self, test_settings, mock_gguf_client):
        """하위 호환성 별칭 확인"""
        with patch("lang_translator.core.translator.GGUFClient") as mock_cls:
            mock_cls.return_value = mock_gguf_client

            pipeline = TranslationPipeline(settings=test_settings)
            # check_ollama_connection은 check_llm_connection의 별칭
            assert pipeline.check_ollama_connection() is True

    def test_check_model_available(self, test_settings, mock_gguf_client):
        """모델 가용성 확인"""
        with patch("lang_translator.core.translator.GGUFClient") as mock_cls:
            mock_cls.return_value = mock_gguf_client

            pipeline = TranslationPipeline(settings=test_settings)
            assert pipeline.check_model_available() is True

    @pytest.mark.asyncio
    async def test_translate_pdf_empty(self, temp_dir, test_settings):
        """빈 PDF 번역"""
        import fitz

        # 빈 PDF 생성
        pdf_path = temp_dir / "empty.pdf"
        doc = fitz.open()
        page = doc.new_page()
        # 텍스트 없음
        doc.save(pdf_path)
        doc.close()

        with patch("lang_translator.core.translator.GGUFClient"):
            pipeline = TranslationPipeline(settings=test_settings)
            result = await pipeline.translate_pdf(pdf_path)

            # 텍스트가 없으므로 실패 또는 빈 결과
            # (구현에 따라 다를 수 있음)

    @pytest.mark.asyncio
    async def test_translate_pdf_with_callback(
        self, sample_pdf_path, test_settings, mock_gguf_client
    ):
        """콜백과 함께 PDF 번역"""
        progress_updates = []

        def callback(progress: TranslationProgress):
            progress_updates.append(progress)

        with patch("lang_translator.core.translator.GGUFClient") as mock_cls:
            mock_gguf_client.translate_async = AsyncMock(
                return_value=MagicMock(
                    original_text="test",
                    translated_text="테스트",
                    model="test-model",
                )
            )
            mock_cls.return_value = mock_gguf_client

            pipeline = TranslationPipeline(settings=test_settings)
            result = await pipeline.translate_pdf(
                sample_pdf_path,
                progress_callback=callback,
            )

            # 콜백이 호출되었는지 확인
            assert len(progress_updates) > 0

            # 상태 순서 확인
            statuses = [p.status for p in progress_updates]
            assert TranslationStatus.EXTRACTING in statuses

    @pytest.mark.asyncio
    async def test_translate_pdf_cancelled(
        self, sample_pdf_path, test_settings, mock_gguf_client
    ):
        """번역 취소"""
        token = CancellationToken()
        token.cancel()  # 즉시 취소

        with patch("lang_translator.core.translator.GGUFClient") as mock_cls:
            mock_cls.return_value = mock_gguf_client

            pipeline = TranslationPipeline(settings=test_settings)
            result = await pipeline.translate_pdf(
                sample_pdf_path,
                cancellation_token=token,
            )

            assert result.success is False
            assert "취소" in (result.error_message or "")

    @pytest.mark.asyncio
    async def test_translate_pdf_success(
        self, sample_pdf_path, test_settings, mock_gguf_client
    ):
        """번역 성공"""
        with patch("lang_translator.core.translator.GGUFClient") as mock_cls:
            mock_gguf_client.translate_async = AsyncMock(
                return_value=MagicMock(
                    original_text="test",
                    translated_text="테스트",
                    model="test-model",
                )
            )
            mock_cls.return_value = mock_gguf_client

            pipeline = TranslationPipeline(settings=test_settings)
            result = await pipeline.translate_pdf(sample_pdf_path)

            assert result.success is True
            assert result.pages_count > 0
            assert len(result.translated_pages) == result.pages_count

    @pytest.mark.asyncio
    async def test_translate_with_retry(self, test_settings, mock_gguf_client):
        """재시도 로직 테스트"""
        # 처음 2번 실패, 3번째 성공
        mock_gguf_client.translate_async = AsyncMock(
            side_effect=[
                GGUFConnectionError("Retry 1"),
                GGUFConnectionError("Retry 2"),
                MagicMock(
                    original_text="test",
                    translated_text="테스트",
                    model="test-model",
                ),
            ]
        )

        with patch("lang_translator.core.translator.GGUFClient") as mock_cls:
            mock_cls.return_value = mock_gguf_client

            pipeline = TranslationPipeline(settings=test_settings)
            result = await pipeline._translate_with_retry("test")

            assert result == "테스트"
            assert mock_gguf_client.translate_async.call_count == 3

    def test_merge_chunks_to_pages(self, test_settings):
        """청크를 페이지로 병합"""
        from lang_translator.core.chunker import TextChunk

        with patch("lang_translator.core.translator.GGUFClient"):
            pipeline = TranslationPipeline(settings=test_settings)

            chunks = [
                TextChunk(0, "Chunk 1", 7, True, False, 1),
                TextChunk(1, "Chunk 2", 7, False, False, 1),
                TextChunk(2, "Chunk 3", 7, False, False, 2),
                TextChunk(3, "Chunk 4", 7, False, True, 2),
            ]

            translated = ["청크 1", "청크 2", "청크 3", "청크 4"]

            merged = pipeline._merge_chunks_to_pages(chunks, translated, 2)

            assert len(merged) == 2
            assert "청크 1" in merged[0]
            assert "청크 2" in merged[0]
            assert "청크 3" in merged[1]
            assert "청크 4" in merged[1]

    def test_cancelled_result(self, test_settings):
        """취소 결과 생성"""
        with patch("lang_translator.core.translator.GGUFClient"):
            pipeline = TranslationPipeline(settings=test_settings)

            result = pipeline._cancelled_result()

            assert result.success is False
            assert "취소" in result.error_message

    def test_cancelled_result_with_partial(self, test_settings):
        """부분 결과 포함 취소"""
        with patch("lang_translator.core.translator.GGUFClient"):
            pipeline = TranslationPipeline(settings=test_settings)

            partial = ["페이지 1", "페이지 2"]
            result = pipeline._cancelled_result(partial_pages=partial)

            assert result.success is False
            assert len(result.translated_pages) == 2
