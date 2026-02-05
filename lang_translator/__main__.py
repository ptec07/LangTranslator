"""
Lang Translator 애플리케이션 진입점

명령줄에서 애플리케이션을 실행하기 위한 모듈입니다.
python -m lang_translator 또는 lang-translator 명령으로 실행 가능합니다.
"""

import logging
import sys

from lang_translator.config.settings import get_settings

logger = logging.getLogger(__name__)


def main() -> int:
    """
    애플리케이션 메인 함수

    Returns:
        int: 종료 코드 (0: 성공, 1: 오류)
    """
    # 설정 로드 및 로깅 초기화
    settings = get_settings()
    settings.setup_logging()

    logger.info("Lang Translator 시작")
    logger.info("GGUF 모델 경로: %s", settings.gguf_model_path)
    logger.info("모델 식별자: %s", settings.model_name)

    try:
        # PyQt6 애플리케이션 시작
        from PyQt6.QtWidgets import QApplication

        from lang_translator.ui.main_window import MainWindow

        app = QApplication(sys.argv)
        app.setApplicationName("Lang Translator")
        app.setApplicationVersion("0.2.0")
        app.setOrganizationName("LangTranslator")

        # 메인 윈도우 생성 및 표시
        window = MainWindow()
        window.show()

        logger.info("UI 초기화 완료")
        return app.exec()

    except ImportError as e:
        logger.error("필수 모듈 임포트 실패: %s", e)
        logger.error("PyQt6가 설치되어 있는지 확인하세요: pip install PyQt6")
        return 1
    except Exception as e:
        logger.exception("애플리케이션 오류: %s", e)
        return 1
    finally:
        logger.info("Lang Translator 종료")


if __name__ == "__main__":
    sys.exit(main())
