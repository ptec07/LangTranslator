"""
LLM 클라이언트 모듈

Ollama API를 통해 로컬 LLM과 통신하는 클라이언트를 제공합니다.
번역 프롬프트 생성 및 응답 처리를 담당합니다.
"""

from lang_translator.llm.ollama_client import OllamaClient, OllamaError

__all__ = ["OllamaClient", "OllamaError"]
