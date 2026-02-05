"""
진행률 위젯 모듈

번역 진행 상태를 시각적으로 표시하는 위젯입니다.
진행률 바, 상태 메시지, 예상 남은 시간을 표시합니다.
"""

import logging
import time

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from lang_translator.core.translator import TranslationProgress, TranslationStatus

logger = logging.getLogger(__name__)


class ProgressWidget(QWidget):
    """
    번역 진행률 위젯

    번역 진행 상태를 시각적으로 표시합니다.
    진행률 바, 페이지/청크 정보, 예상 남은 시간, 취소 버튼을 포함합니다.
    """

    # 취소 버튼 클릭 시그널
    cancel_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._start_time: float | None = None
        self._setup_ui()

    def _setup_ui(self) -> None:
        """UI 구성"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # 프레임
        frame = QFrame()
        frame.setFrameShape(QFrame.Shape.StyledPanel)
        frame.setFrameShadow(QFrame.Shadow.Raised)
        frame.setStyleSheet(
            """
            QFrame {
                background-color: #f5f5f5;
                border: 1px solid #ddd;
                border-radius: 4px;
            }
            """
        )

        frame_layout = QVBoxLayout(frame)
        frame_layout.setContentsMargins(12, 12, 12, 12)
        frame_layout.setSpacing(8)

        # 상태 메시지
        self._status_label = QLabel("대기 중...")
        self._status_label.setStyleSheet("font-size: 13px; color: #333;")
        frame_layout.addWidget(self._status_label)

        # 진행률 바
        self._progress_bar = QProgressBar()
        self._progress_bar.setMinimum(0)
        self._progress_bar.setMaximum(100)
        self._progress_bar.setValue(0)
        self._progress_bar.setTextVisible(True)
        self._progress_bar.setFormat("%p%")
        self._progress_bar.setStyleSheet(
            """
            QProgressBar {
                border: 1px solid #ccc;
                border-radius: 4px;
                background-color: white;
                text-align: center;
                height: 20px;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
                border-radius: 3px;
            }
            """
        )
        frame_layout.addWidget(self._progress_bar)

        # 상세 정보 행
        info_layout = QHBoxLayout()

        # 페이지 정보
        self._page_label = QLabel("페이지: 0 / 0")
        self._page_label.setStyleSheet("font-size: 12px; color: #666;")
        info_layout.addWidget(self._page_label)

        info_layout.addStretch()

        # 청크 정보
        self._chunk_label = QLabel("청크: 0 / 0")
        self._chunk_label.setStyleSheet("font-size: 12px; color: #666;")
        info_layout.addWidget(self._chunk_label)

        info_layout.addStretch()

        # 예상 남은 시간
        self._time_label = QLabel("예상 시간: --:--")
        self._time_label.setStyleSheet("font-size: 12px; color: #666;")
        info_layout.addWidget(self._time_label)

        frame_layout.addLayout(info_layout)

        # 취소 버튼
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self._cancel_btn = QPushButton("취소 (ESC)")
        self._cancel_btn.setFixedWidth(100)
        self._cancel_btn.clicked.connect(self._on_cancel)
        self._cancel_btn.setEnabled(False)
        self._cancel_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 12px;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
            QPushButton:disabled {
                background-color: #ccc;
            }
            """
        )
        btn_layout.addWidget(self._cancel_btn)

        frame_layout.addLayout(btn_layout)

        layout.addWidget(frame)

    def _on_cancel(self) -> None:
        """취소 버튼 클릭 핸들러"""
        self.cancel_requested.emit()

    def update_progress(self, progress: TranslationProgress) -> None:
        """
        진행 상태 업데이트

        Args:
            progress: 번역 진행 상태
        """
        # 상태 메시지
        self._status_label.setText(progress.message or self._get_status_text(progress.status))

        # 진행률 바
        self._progress_bar.setValue(int(progress.percentage))

        # 페이지 정보
        self._page_label.setText(f"페이지: {progress.current_page} / {progress.total_pages}")

        # 청크 정보
        self._chunk_label.setText(f"청크: {progress.current_chunk} / {progress.total_chunks}")

        # 예상 남은 시간 계산
        if progress.status == TranslationStatus.TRANSLATING:
            if self._start_time is None:
                self._start_time = time.time()

            elapsed = time.time() - self._start_time
            if progress.current_chunk > 0:
                avg_time = elapsed / progress.current_chunk
                remaining_chunks = progress.total_chunks - progress.current_chunk
                remaining_time = avg_time * remaining_chunks
                self._time_label.setText(f"예상 시간: {self._format_time(remaining_time)}")
            else:
                self._time_label.setText("예상 시간: 계산 중...")
        else:
            self._time_label.setText("예상 시간: --:--")

        # 취소 버튼 상태
        self._cancel_btn.setEnabled(
            progress.status in (TranslationStatus.TRANSLATING, TranslationStatus.EXTRACTING)
        )

        # 완료/오류 시 스타일 변경
        if progress.status == TranslationStatus.COMPLETED:
            self._progress_bar.setStyleSheet(
                """
                QProgressBar {
                    border: 1px solid #ccc;
                    border-radius: 4px;
                    background-color: white;
                    text-align: center;
                    height: 20px;
                }
                QProgressBar::chunk {
                    background-color: #2196F3;
                    border-radius: 3px;
                }
                """
            )
        elif progress.status == TranslationStatus.ERROR:
            self._status_label.setStyleSheet("font-size: 13px; color: #f44336;")
        elif progress.status == TranslationStatus.CANCELLED:
            self._status_label.setStyleSheet("font-size: 13px; color: #FF9800;")

    def reset(self) -> None:
        """상태 초기화"""
        self._start_time = None
        self._progress_bar.setValue(0)
        self._status_label.setText("대기 중...")
        self._status_label.setStyleSheet("font-size: 13px; color: #333;")
        self._page_label.setText("페이지: 0 / 0")
        self._chunk_label.setText("청크: 0 / 0")
        self._time_label.setText("예상 시간: --:--")
        self._cancel_btn.setEnabled(False)
        self._progress_bar.setStyleSheet(
            """
            QProgressBar {
                border: 1px solid #ccc;
                border-radius: 4px;
                background-color: white;
                text-align: center;
                height: 20px;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
                border-radius: 3px;
            }
            """
        )

    def _get_status_text(self, status: TranslationStatus) -> str:
        """상태 열거형을 텍스트로 변환"""
        texts = {
            TranslationStatus.IDLE: "대기 중...",
            TranslationStatus.EXTRACTING: "PDF에서 텍스트 추출 중...",
            TranslationStatus.CHUNKING: "텍스트 분할 중...",
            TranslationStatus.TRANSLATING: "번역 중...",
            TranslationStatus.MERGING: "결과 병합 중...",
            TranslationStatus.COMPLETED: "번역 완료!",
            TranslationStatus.CANCELLED: "번역 취소됨",
            TranslationStatus.ERROR: "오류 발생",
        }
        return texts.get(status, "알 수 없음")

    def _format_time(self, seconds: float) -> str:
        """초를 mm:ss 형식으로 변환"""
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes:02d}:{secs:02d}"

    def start_timing(self) -> None:
        """타이밍 시작"""
        self._start_time = time.time()

    def stop_timing(self) -> None:
        """타이밍 중지"""
        self._start_time = None
