"""
메인 윈도우 모듈

애플리케이션의 메인 윈도우를 구현합니다.
파일 로드, 번역 실행, 결과 저장 등 전체 워크플로우를 관리합니다.
"""

import asyncio
import logging
from pathlib import Path

from PyQt6.QtCore import QThread, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QMainWindow,
    QMenuBar,
    QMessageBox,
    QPushButton,
    QStatusBar,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from lang_translator.config.settings import get_settings
from lang_translator.core.translator import (
    CancellationToken,
    TranslationPipeline,
    TranslationProgress,
    TranslationResult,
    TranslationStatus,
)
from lang_translator.pdf.extractor import PDFExtractor
from lang_translator.pdf.generator import PDFGenerator
from lang_translator.ui.preview_widget import PreviewWidget
from lang_translator.ui.progress_widget import ProgressWidget

logger = logging.getLogger(__name__)


class TranslationWorker(QThread):
    """
    번역 작업 워커 스레드

    메인 UI 스레드를 블로킹하지 않고 번역을 수행합니다.
    진행 상태 시그널과 완료 시그널을 제공합니다.
    """

    # 시그널 정의
    progress_updated = pyqtSignal(object)  # TranslationProgress
    translation_finished = pyqtSignal(object)  # TranslationResult
    error_occurred = pyqtSignal(str)

    def __init__(
        self,
        pdf_path: Path,
        cancellation_token: CancellationToken,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._pdf_path = pdf_path
        self._cancellation_token = cancellation_token
        self._pipeline = TranslationPipeline()

    def run(self) -> None:
        """워커 스레드 실행"""
        try:
            # 이벤트 루프 생성 및 실행
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            try:
                result = loop.run_until_complete(
                    self._pipeline.translate_pdf(
                        self._pdf_path,
                        progress_callback=self._on_progress,
                        cancellation_token=self._cancellation_token,
                    )
                )
                self.translation_finished.emit(result)
            finally:
                loop.close()

        except Exception as e:
            logger.exception("번역 워커 오류: %s", e)
            self.error_occurred.emit(str(e))

    def _on_progress(self, progress: TranslationProgress) -> None:
        """진행 상태 콜백"""
        self.progress_updated.emit(progress)


class MainWindow(QMainWindow):
    """
    애플리케이션 메인 윈도우

    PDF 로드, 번역, 저장 기능을 제공하는 메인 UI입니다.
    비동기 번역 처리와 진행 상태 표시를 지원합니다.
    """

    def __init__(self) -> None:
        super().__init__()
        self._settings = get_settings()
        self._current_pdf: Path | None = None
        self._original_pages: list[str] = []
        self._translated_pages: list[str] = []
        self._worker: TranslationWorker | None = None
        self._cancellation_token = CancellationToken()

        self._setup_ui()
        self._setup_menu()
        self._setup_toolbar()
        self._setup_shortcuts()
        self._check_ollama_connection()

    def _setup_ui(self) -> None:
        """UI 구성"""
        self.setWindowTitle("Lang Translator - PDF 번역기")
        self.resize(self._settings.window_width, self._settings.window_height)

        # 중앙 위젯
        central = QWidget()
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # 미리보기 위젯
        self._preview = PreviewWidget()
        layout.addWidget(self._preview, stretch=1)

        # 진행률 위젯
        self._progress = ProgressWidget()
        self._progress.cancel_requested.connect(self._on_cancel)
        layout.addWidget(self._progress)

        # 상태 바
        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)
        self._status_bar.showMessage("파일을 열어 시작하세요")

    def _setup_menu(self) -> None:
        """메뉴 구성"""
        menubar = self.menuBar()

        # 파일 메뉴
        file_menu = menubar.addMenu("파일(&F)")

        open_action = QAction("열기(&O)...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._on_open_file)
        file_menu.addAction(open_action)

        save_action = QAction("저장(&S)...", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self._on_save_file)
        file_menu.addAction(save_action)

        file_menu.addSeparator()

        exit_action = QAction("종료(&X)", self)
        exit_action.setShortcut("Alt+F4")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # 번역 메뉴
        translate_menu = menubar.addMenu("번역(&T)")

        translate_action = QAction("번역 시작(&T)", self)
        translate_action.setShortcut("Ctrl+T")
        translate_action.triggered.connect(self._on_translate)
        translate_menu.addAction(translate_action)

        cancel_action = QAction("번역 취소(&C)", self)
        cancel_action.setShortcut("Escape")
        cancel_action.triggered.connect(self._on_cancel)
        translate_menu.addAction(cancel_action)

        # 도움말 메뉴
        help_menu = menubar.addMenu("도움말(&H)")

        about_action = QAction("정보(&A)...", self)
        about_action.triggered.connect(self._on_about)
        help_menu.addAction(about_action)

    def _setup_toolbar(self) -> None:
        """툴바 구성"""
        toolbar = QToolBar("메인 툴바")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        # 파일 열기 버튼
        self._open_btn = QPushButton("파일 열기")
        self._open_btn.clicked.connect(self._on_open_file)
        toolbar.addWidget(self._open_btn)

        toolbar.addSeparator()

        # 번역 시작 버튼
        self._translate_btn = QPushButton("번역 시작 (Ctrl+T)")
        self._translate_btn.clicked.connect(self._on_translate)
        self._translate_btn.setEnabled(False)
        self._translate_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #ccc;
            }
            """
        )
        toolbar.addWidget(self._translate_btn)

        toolbar.addSeparator()

        # 저장 버튼
        self._save_btn = QPushButton("저장")
        self._save_btn.clicked.connect(self._on_save_file)
        self._save_btn.setEnabled(False)
        toolbar.addWidget(self._save_btn)

    def _setup_shortcuts(self) -> None:
        """키보드 단축키 설정"""
        # ESC로 취소
        esc_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        esc_shortcut.activated.connect(self._on_cancel)

    def _check_ollama_connection(self) -> None:
        """Ollama 연결 상태 확인"""
        try:
            pipeline = TranslationPipeline()
            if pipeline.check_ollama_connection():
                if pipeline.check_model_available():
                    self._status_bar.showMessage("Ollama 연결됨 - 준비 완료")
                else:
                    self._status_bar.showMessage(
                        f"경고: 모델 '{self._settings.model_name}'을(를) 찾을 수 없습니다"
                    )
            else:
                self._status_bar.showMessage("경고: Ollama 서버에 연결할 수 없습니다")
        except Exception as e:
            logger.warning("Ollama 연결 확인 실패: %s", e)
            self._status_bar.showMessage("경고: Ollama 연결 확인 실패")

    def _on_open_file(self) -> None:
        """파일 열기 다이얼로그"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "PDF 파일 열기",
            "",
            "PDF 파일 (*.pdf);;모든 파일 (*.*)",
        )

        if file_path:
            self._load_pdf(Path(file_path))

    def _load_pdf(self, path: Path) -> None:
        """PDF 파일 로드"""
        try:
            extractor = PDFExtractor()
            pages = list(extractor.extract(path))

            self._current_pdf = path
            self._original_pages = [p.text for p in pages]
            self._translated_pages = []

            # 미리보기 업데이트
            self._preview.set_original_pages(self._original_pages)
            self._preview.clear_translated()

            # UI 상태 업데이트
            self._translate_btn.setEnabled(True)
            self._save_btn.setEnabled(False)
            self._progress.reset()

            self._status_bar.showMessage(f"로드됨: {path.name} ({len(pages)} 페이지)")
            logger.info("PDF 로드 완료: %s (%d 페이지)", path.name, len(pages))

        except Exception as e:
            logger.error("PDF 로드 실패: %s", e)
            QMessageBox.critical(
                self,
                "오류",
                f"PDF 파일을 열 수 없습니다:\n{e}",
            )

    def _on_translate(self) -> None:
        """번역 시작"""
        if not self._current_pdf:
            QMessageBox.warning(self, "경고", "먼저 PDF 파일을 열어주세요.")
            return

        if self._worker and self._worker.isRunning():
            QMessageBox.information(self, "정보", "이미 번역이 진행 중입니다.")
            return

        # 취소 토큰 초기화
        self._cancellation_token.reset()

        # 워커 시작
        self._worker = TranslationWorker(self._current_pdf, self._cancellation_token)
        self._worker.progress_updated.connect(self._on_progress_updated)
        self._worker.translation_finished.connect(self._on_translation_finished)
        self._worker.error_occurred.connect(self._on_error)

        self._worker.start()

        # UI 상태 업데이트
        self._translate_btn.setEnabled(False)
        self._open_btn.setEnabled(False)
        self._progress.start_timing()

        self._status_bar.showMessage("번역 중...")

    def _on_cancel(self) -> None:
        """번역 취소"""
        if self._worker and self._worker.isRunning():
            self._cancellation_token.cancel()
            self._status_bar.showMessage("취소 요청됨...")

    def _on_progress_updated(self, progress: TranslationProgress) -> None:
        """진행 상태 업데이트"""
        self._progress.update_progress(progress)

    def _on_translation_finished(self, result: TranslationResult) -> None:
        """번역 완료 처리"""
        self._progress.stop_timing()

        if result.success:
            self._translated_pages = result.translated_pages
            self._preview.set_translated_pages(self._translated_pages)
            self._save_btn.setEnabled(True)
            self._status_bar.showMessage(
                f"번역 완료: {result.pages_count} 페이지, "
                f"{result.total_chars_original:,}자 -> {result.total_chars_translated:,}자"
            )
            logger.info("번역 완료: %d 페이지", result.pages_count)
        else:
            if "취소" in (result.error_message or ""):
                self._status_bar.showMessage("번역이 취소되었습니다")
            else:
                QMessageBox.critical(
                    self,
                    "번역 오류",
                    f"번역 중 오류가 발생했습니다:\n{result.error_message}",
                )
                self._status_bar.showMessage("번역 실패")

        # UI 상태 복원
        self._translate_btn.setEnabled(True)
        self._open_btn.setEnabled(True)

    def _on_error(self, error_message: str) -> None:
        """오류 처리"""
        self._progress.stop_timing()
        QMessageBox.critical(
            self,
            "오류",
            f"예기치 않은 오류가 발생했습니다:\n{error_message}",
        )
        self._translate_btn.setEnabled(True)
        self._open_btn.setEnabled(True)
        self._status_bar.showMessage("오류 발생")

    def _on_save_file(self) -> None:
        """번역 결과 저장"""
        if not self._translated_pages:
            QMessageBox.warning(self, "경고", "저장할 번역 결과가 없습니다.")
            return

        # 기본 파일명 생성
        default_name = ""
        if self._current_pdf:
            default_name = self._current_pdf.stem + "_translated.pdf"

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "번역된 PDF 저장",
            default_name,
            "PDF 파일 (*.pdf)",
        )

        if file_path:
            self._save_translated_pdf(Path(file_path))

    def _save_translated_pdf(self, path: Path) -> None:
        """번역된 PDF 저장"""
        try:
            generator = PDFGenerator()
            generator.generate_from_pages(
                self._translated_pages,
                path,
                title=f"번역됨: {self._current_pdf.name if self._current_pdf else 'Unknown'}",
            )

            self._status_bar.showMessage(f"저장됨: {path.name}")
            logger.info("번역 PDF 저장 완료: %s", path)

            QMessageBox.information(
                self,
                "저장 완료",
                f"번역된 PDF가 저장되었습니다:\n{path}",
            )

        except Exception as e:
            logger.error("PDF 저장 실패: %s", e)
            QMessageBox.critical(
                self,
                "저장 오류",
                f"PDF를 저장할 수 없습니다:\n{e}",
            )

    def _on_about(self) -> None:
        """정보 다이얼로그"""
        QMessageBox.about(
            self,
            "Lang Translator 정보",
            """<h2>Lang Translator</h2>
            <p>버전: 0.1.0</p>
            <p>로컬 LLM을 사용한 PDF 번역 애플리케이션</p>
            <p>영어 PDF를 한국어로 번역합니다.</p>
            <hr>
            <p><b>사용 기술:</b></p>
            <ul>
                <li>PyQt6 - 데스크톱 UI</li>
                <li>PyMuPDF - PDF 처리</li>
                <li>Ollama - 로컬 LLM</li>
            </ul>
            """,
        )

    def closeEvent(self, event) -> None:
        """윈도우 종료 이벤트"""
        if self._worker and self._worker.isRunning():
            reply = QMessageBox.question(
                self,
                "종료 확인",
                "번역이 진행 중입니다. 종료하시겠습니까?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )

            if reply == QMessageBox.StandardButton.Yes:
                self._cancellation_token.cancel()
                self._worker.wait(3000)  # 최대 3초 대기
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()
