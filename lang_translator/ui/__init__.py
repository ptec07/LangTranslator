"""
UI 모듈

PyQt6 기반 데스크톱 사용자 인터페이스를 제공합니다.
메인 윈도우, 미리보기 패널, 진행률 위젯을 포함합니다.
"""

from lang_translator.ui.main_window import MainWindow
from lang_translator.ui.preview_widget import PreviewWidget
from lang_translator.ui.progress_widget import ProgressWidget

__all__ = ["MainWindow", "PreviewWidget", "ProgressWidget"]
