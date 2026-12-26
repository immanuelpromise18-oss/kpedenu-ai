"""Offline-first local Voice layer (STT + neural/local TTS with barge-in cancellation)."""

from .audio import (
    LocalVoiceEngine,
    VoiceCapabilities,
    clean_for_speech,
    detect_voice_capabilities,
    pcm_to_wav_data_url,
)

__all__ = [
    "LocalVoiceEngine",
    "VoiceCapabilities",
    "clean_for_speech",
    "detect_voice_capabilities",
    "pcm_to_wav_data_url",
]
