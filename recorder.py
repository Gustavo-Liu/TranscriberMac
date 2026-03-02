"""Thread-safe audio recording using sounddevice and numpy."""

import threading
from typing import List, Optional

import numpy as np
import sounddevice as sd
import soundfile as sf

from config import AudioConfig


class AudioRecorder:
    def __init__(self, audio_config: AudioConfig):
        self._config = audio_config
        self._frames: List[np.ndarray] = []
        self._lock = threading.Lock()
        self._stream: Optional[sd.InputStream] = None
        self._is_recording = False

    def _audio_callback(self, indata: np.ndarray, frames: int, time, status) -> None:
        """Sounddevice realtime callback — only appends data, no blocking ops."""
        if status:
            print(f"Audio callback status: {status}")
        with self._lock:
            self._frames.append(indata.copy())

    def start(self) -> None:
        """Start recording audio."""
        if self._is_recording:
            return
        with self._lock:
            self._frames = []
        self._stream = sd.InputStream(
            samplerate=self._config.sample_rate,
            channels=self._config.channels,
            dtype="float32",
            callback=self._audio_callback,
        )
        self._stream.start()
        self._is_recording = True

    def stop(self) -> str:
        """Stop recording, write WAV file, return file path."""
        if not self._is_recording or self._stream is None:
            raise RuntimeError("Not currently recording")

        self._stream.stop()
        self._stream.close()
        self._stream = None
        self._is_recording = False

        with self._lock:
            frames_copy = list(self._frames)
            self._frames = []

        if not frames_copy:
            raise RuntimeError("No audio data captured")

        audio_data = np.concatenate(frames_copy, axis=0)
        output_path = self._config.temp_file
        sf.write(output_path, audio_data, self._config.sample_rate)
        return output_path

    @property
    def is_recording(self) -> bool:
        return self._is_recording
