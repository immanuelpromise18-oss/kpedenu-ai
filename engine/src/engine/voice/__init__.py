"""Offline-first local Voice layer (STT + TTS with barge-in cancellation)."""

from .audio import LocalVoiceEngine, VoiceCapabilities, detect_voice_capabilities

__all__ = ["LocalVoiceEngine", "VoiceCapabilities", "detect_voice_capabilities"]
