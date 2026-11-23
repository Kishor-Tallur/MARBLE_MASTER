"""Lightweight procedural audio effects for Marble Masters."""

from __future__ import annotations

import array
import math

import pygame


class SoundManager:
    """Generates short in-memory tones; safe when mixer audio is unavailable."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self.available = True
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.pre_init(44100, -16, 1, 512)
                pygame.mixer.init()
        except pygame.error:
            self.available = False

        self._cache: dict[str, pygame.mixer.Sound] = {}
        if self.available:
            self._cache["button"] = self._tone([(440, 0.055)])
            self._cache["select"] = self._tone([(660, 0.055)])
            self._cache["move"] = self._tone([(220, 0.065), (330, 0.075)])
            self._cache["capture"] = self._tone([(150, 0.06), (240, 0.09)])
            self._cache["hint"] = self._tone([(520, 0.08), (650, 0.08)])
            self._cache["victory"] = self._tone(
                [(523, 0.13), (659, 0.13), (784, 0.13), (1047, 0.28)]
            )
            self._cache["failure"] = self._tone([(220, 0.16), (174, 0.22)])

    def play(self, name: str) -> None:
        if not self.enabled or not self.available:
            return
        sound = self._cache.get(name)
        if sound is not None:
            sound.play()

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        if not enabled:
            pygame.mixer.stop()

    def _tone(self, notes: list[tuple[int, float]]) -> pygame.mixer.Sound:
        sample_rate = 44100
        samples = array.array("h")
        for frequency, duration in notes:
            count = int(sample_rate * duration)
            for index in range(count):
                envelope = min(1.0, index / 180) * min(1.0, (count - index) / 180)
                value = int(6500 * envelope * math.sin(2 * math.pi * frequency * index / sample_rate))
                samples.append(value)
        return pygame.mixer.Sound(buffer=samples.tobytes())
