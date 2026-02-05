"""
UI 모듈 테스트

PyQt6 UI 컴포넌트를 테스트합니다.
pytest-qt를 사용하여 Qt 위젯을 테스트합니다.
"""

from unittest.mock import MagicMock, patch

import pytest

from lang_translator.core.translator import TranslationProgress, TranslationStatus


class TestPreviewWidget:
    """PreviewWidget 테스트"""

    @pytest.fixture
    def preview_widget(self, qtbot):
        """PreviewWidget 픽스처"""
        from lang_translator.ui.preview_widget import PreviewWidget

        widget = PreviewWidget()
        qtbot.addWidget(widget)
        return widget

    def test_init(self, preview_widget):
        """초기화 테스트"""
        assert preview_widget is not None

    def test_set_original_pages(self, preview_widget):
        """원본 페이지 설정"""
        pages = ["Page 1", "Page 2", "Page 3"]
        preview_widget.set_original_pages(pages)

        # 페이지가 설정되었는지 확인
        assert preview_widget._original_panel._pages == pages

    def test_set_translated_pages(self, preview_widget):
        """번역 페이지 설정"""
        pages = ["페이지 1", "페이지 2"]
        preview_widget.set_translated_pages(pages)

        assert preview_widget._translated_panel._pages == pages

    def test_clear_all(self, preview_widget):
        """모든 미리보기 초기화"""
        preview_widget.set_original_pages(["Test"])
        preview_widget.set_translated_pages(["테스트"])

        preview_widget.clear_all()

        assert preview_widget._original_panel._pages == []
        assert preview_widget._translated_panel._pages == []

    def test_go_to_page(self, preview_widget):
        """페이지 이동"""
        preview_widget.set_original_pages(["P1", "P2", "P3"])
        preview_widget.set_translated_pages(["T1", "T2", "T3"])

        preview_widget.go_to_page(1)  # 0-based

        assert preview_widget._original_panel.get_current_page() == 1
        assert preview_widget._translated_panel.get_current_page() == 1


class TestTextPreviewPanel:
    """TextPreviewPanel 테스트"""

    @pytest.fixture
    def panel(self, qtbot):
        """TextPreviewPanel 픽스처"""
        from lang_translator.ui.preview_widget import TextPreviewPanel

        panel = TextPreviewPanel("Test Panel")
        qtbot.addWidget(panel)
        return panel

    def test_init(self, panel):
        """초기화 테스트"""
        assert panel._title == "Test Panel"
        assert panel._pages == []
        assert panel._current_page == 0

    def test_set_pages(self, panel):
        """페이지 설정"""
        panel.set_pages(["A", "B", "C"])

        assert len(panel._pages) == 3
        assert panel._current_page == 0

    def test_set_text(self, panel):
        """단일 텍스트 설정"""
        panel.set_text("Single page content")

        assert len(panel._pages) == 1
        assert panel._pages[0] == "Single page content"

    def test_clear(self, panel):
        """초기화"""
        panel.set_pages(["A", "B"])
        panel.clear()

        assert panel._pages == []
        assert panel._current_page == -1

    def test_navigation(self, panel, qtbot):
        """페이지 네비게이션"""
        panel.set_pages(["P1", "P2", "P3"])

        # 다음 페이지
        qtbot.mouseClick(panel._next_btn, panel._next_btn.cursor().pos())
        panel._on_next_page()
        assert panel._current_page == 1

        panel._on_next_page()
        assert panel._current_page == 2

        # 마지막 페이지에서는 더 이상 이동 안됨
        panel._on_next_page()
        assert panel._current_page == 2

        # 이전 페이지
        panel._on_prev_page()
        assert panel._current_page == 1

    def test_go_to_page_valid(self, panel):
        """유효한 페이지로 이동"""
        panel.set_pages(["A", "B", "C"])
        panel.go_to_page(2)

        assert panel._current_page == 2

    def test_go_to_page_invalid(self, panel):
        """잘못된 페이지 이동 무시"""
        panel.set_pages(["A", "B", "C"])
        panel.go_to_page(10)  # 범위 초과

        assert panel._current_page == 0  # 변경 없음


class TestProgressWidget:
    """ProgressWidget 테스트"""

    @pytest.fixture
    def progress_widget(self, qtbot):
        """ProgressWidget 픽스처"""
        from lang_translator.ui.progress_widget import ProgressWidget

        widget = ProgressWidget()
        qtbot.addWidget(widget)
        return widget

    def test_init(self, progress_widget):
        """초기화 테스트"""
        assert progress_widget._start_time is None

    def test_update_progress_translating(self, progress_widget):
        """번역 중 상태 업데이트"""
        progress = TranslationProgress(
            status=TranslationStatus.TRANSLATING,
            current_page=5,
            total_pages=10,
            current_chunk=15,
            total_chunks=30,
            percentage=50.0,
            message="번역 중...",
        )

        progress_widget.update_progress(progress)

        assert progress_widget._progress_bar.value() == 50
        assert "5" in progress_widget._page_label.text()
        assert "10" in progress_widget._page_label.text()

    def test_update_progress_completed(self, progress_widget):
        """완료 상태 업데이트"""
        progress = TranslationProgress(
            status=TranslationStatus.COMPLETED,
            percentage=100.0,
            message="번역 완료!",
        )

        progress_widget.update_progress(progress)

        assert progress_widget._progress_bar.value() == 100

    def test_reset(self, progress_widget):
        """상태 초기화"""
        # 먼저 진행 상태 설정
        progress = TranslationProgress(
            status=TranslationStatus.TRANSLATING,
            percentage=50.0,
        )
        progress_widget.update_progress(progress)

        # 초기화
        progress_widget.reset()

        assert progress_widget._progress_bar.value() == 0
        assert progress_widget._start_time is None

    def test_cancel_signal(self, progress_widget, qtbot):
        """취소 시그널 테스트"""
        with qtbot.waitSignal(progress_widget.cancel_requested, timeout=1000):
            progress_widget._on_cancel()

    def test_format_time(self, progress_widget):
        """시간 포맷팅"""
        assert progress_widget._format_time(0) == "00:00"
        assert progress_widget._format_time(65) == "01:05"
        assert progress_widget._format_time(3600) == "60:00"


class TestMainWindow:
    """MainWindow 테스트"""

    @pytest.fixture
    def main_window(self, qtbot):
        """MainWindow 픽스처"""
        with patch("lang_translator.ui.main_window.TranslationPipeline"):
            from lang_translator.ui.main_window import MainWindow

            window = MainWindow()
            qtbot.addWidget(window)
            return window

    def test_init(self, main_window):
        """초기화 테스트"""
        assert main_window.windowTitle() == "Lang Translator - PDF 번역기"
        assert main_window._current_pdf is None
        assert main_window._translated_pages == []

    def test_ui_components_exist(self, main_window):
        """UI 컴포넌트 존재 확인"""
        assert main_window._preview is not None
        assert main_window._progress is not None
        assert main_window._translate_btn is not None
        assert main_window._save_btn is not None

    def test_initial_button_states(self, main_window):
        """초기 버튼 상태"""
        assert main_window._translate_btn.isEnabled() is False
        assert main_window._save_btn.isEnabled() is False
        assert main_window._open_btn.isEnabled() is True

    def test_load_pdf_enables_translate(self, main_window, sample_pdf_path):
        """PDF 로드 후 번역 버튼 활성화"""
        main_window._load_pdf(sample_pdf_path)

        assert main_window._translate_btn.isEnabled() is True
        assert main_window._current_pdf == sample_pdf_path

    def test_cancel_token_reset(self, main_window):
        """취소 토큰 리셋"""
        main_window._cancellation_token.cancel()
        main_window._cancellation_token.reset()

        assert main_window._cancellation_token.is_cancelled is False


class TestTranslationWorker:
    """TranslationWorker 테스트"""

    def test_worker_creation(self, sample_pdf_path):
        """워커 생성"""
        from lang_translator.core.translator import CancellationToken
        from lang_translator.ui.main_window import TranslationWorker

        token = CancellationToken()
        worker = TranslationWorker(sample_pdf_path, token)

        assert worker._pdf_path == sample_pdf_path
        assert worker._cancellation_token is token
