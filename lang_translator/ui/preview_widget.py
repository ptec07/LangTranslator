"""
PDF 미리보기 위젯 모듈

원본 PDF와 번역 결과를 나란히 미리보기할 수 있는 위젯입니다.
텍스트 기반 미리보기를 제공하며 페이지 탐색을 지원합니다.
"""

import logging
from pathlib import Path

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

logger = logging.getLogger(__name__)


class TextPreviewPanel(QFrame):
    """단일 텍스트 미리보기 패널"""

    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._title = title
        self._pages: list[str] = []
        self._current_page = 0
        self._setup_ui()

    def _setup_ui(self) -> None:
        """UI 구성"""
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFrameShadow(QFrame.Shadow.Raised)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # 헤더
        header_layout = QHBoxLayout()

        self._title_label = QLabel(self._title)
        self._title_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        header_layout.addWidget(self._title_label)

        header_layout.addStretch()

        self._page_label = QLabel("0 / 0")
        header_layout.addWidget(self._page_label)

        layout.addLayout(header_layout)

        # 텍스트 영역
        self._text_edit = QTextEdit()
        self._text_edit.setReadOnly(True)
        self._text_edit.setFont(QFont("Malgun Gothic", 11))
        self._text_edit.setStyleSheet(
            """
            QTextEdit {
                background-color: white;
                border: 1px solid #ccc;
                border-radius: 4px;
                padding: 8px;
            }
            """
        )
        layout.addWidget(self._text_edit)

        # 페이지 네비게이션
        nav_layout = QHBoxLayout()

        self._prev_btn = QPushButton("<")
        self._prev_btn.setFixedWidth(40)
        self._prev_btn.clicked.connect(self._on_prev_page)
        nav_layout.addWidget(self._prev_btn)

        nav_layout.addStretch()

        self._next_btn = QPushButton(">")
        self._next_btn.setFixedWidth(40)
        self._next_btn.clicked.connect(self._on_next_page)
        nav_layout.addWidget(self._next_btn)

        layout.addLayout(nav_layout)

        self._update_navigation()

    def set_pages(self, pages: list[str]) -> None:
        """페이지 데이터 설정"""
        self._pages = pages
        self._current_page = 0 if pages else -1
        self._update_display()

    def set_text(self, text: str) -> None:
        """단일 텍스트 설정 (단일 페이지 모드)"""
        self.set_pages([text] if text else [])

    def clear(self) -> None:
        """미리보기 초기화"""
        self._pages = []
        self._current_page = -1
        self._text_edit.clear()
        self._update_navigation()

    def get_current_page(self) -> int:
        """현재 페이지 번호 반환 (0-based)"""
        return self._current_page

    def go_to_page(self, page: int) -> None:
        """특정 페이지로 이동"""
        if 0 <= page < len(self._pages):
            self._current_page = page
            self._update_display()

    def _on_prev_page(self) -> None:
        """이전 페이지"""
        if self._current_page > 0:
            self._current_page -= 1
            self._update_display()

    def _on_next_page(self) -> None:
        """다음 페이지"""
        if self._current_page < len(self._pages) - 1:
            self._current_page += 1
            self._update_display()

    def _update_display(self) -> None:
        """화면 업데이트"""
        if 0 <= self._current_page < len(self._pages):
            self._text_edit.setText(self._pages[self._current_page])
        else:
            self._text_edit.clear()
        self._update_navigation()

    def _update_navigation(self) -> None:
        """네비게이션 상태 업데이트"""
        total = len(self._pages)
        current = self._current_page + 1 if total > 0 else 0

        self._page_label.setText(f"{current} / {total}")
        self._prev_btn.setEnabled(self._current_page > 0)
        self._next_btn.setEnabled(self._current_page < total - 1)


class PreviewWidget(QWidget):
    """
    PDF 미리보기 위젯

    원본 PDF와 번역 결과를 나란히 표시하는 스플리터 기반 위젯입니다.
    페이지 동기화 옵션을 제공합니다.
    """

    # 페이지 변경 시그널
    page_changed = pyqtSignal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._sync_pages = True
        self._setup_ui()

    def _setup_ui(self) -> None:
        """UI 구성"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # 스플리터 (원본 | 번역)
        self._splitter = QSplitter(Qt.Orientation.Horizontal)

        # 원본 패널
        self._original_panel = TextPreviewPanel("원본 (Original)")
        self._splitter.addWidget(self._original_panel)

        # 번역 패널
        self._translated_panel = TextPreviewPanel("번역 (Translated)")
        self._splitter.addWidget(self._translated_panel)

        # 스플리터 비율 설정 (1:1)
        self._splitter.setSizes([500, 500])

        layout.addWidget(self._splitter)

    def set_original_pages(self, pages: list[str]) -> None:
        """원본 페이지 설정"""
        self._original_panel.set_pages(pages)

    def set_translated_pages(self, pages: list[str]) -> None:
        """번역 페이지 설정"""
        self._translated_panel.set_pages(pages)

    def set_original_text(self, text: str) -> None:
        """원본 텍스트 설정 (단일 페이지)"""
        self._original_panel.set_text(text)

    def set_translated_text(self, text: str) -> None:
        """번역 텍스트 설정 (단일 페이지)"""
        self._translated_panel.set_text(text)

    def clear_original(self) -> None:
        """원본 미리보기 초기화"""
        self._original_panel.clear()

    def clear_translated(self) -> None:
        """번역 미리보기 초기화"""
        self._translated_panel.clear()

    def clear_all(self) -> None:
        """모든 미리보기 초기화"""
        self._original_panel.clear()
        self._translated_panel.clear()

    def go_to_page(self, page: int) -> None:
        """양쪽 패널을 특정 페이지로 이동"""
        self._original_panel.go_to_page(page)
        self._translated_panel.go_to_page(page)

    def sync_pages_enabled(self) -> bool:
        """페이지 동기화 활성화 여부"""
        return self._sync_pages

    def set_sync_pages(self, enabled: bool) -> None:
        """페이지 동기화 설정"""
        self._sync_pages = enabled
