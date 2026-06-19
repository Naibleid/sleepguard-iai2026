"""
alerts.py — Gestión de alertas visuales y sonoras
SleepGuard | Universidad de Lima
"""

import time
import os


class AlertaManager:
    """
    Gestiona alertas sonoras evitando spam de notificaciones.
    Implementa un cooldown entre alertas del mismo tipo.
    """

    COOLDOWN_SEG = 4  # Segundos mínimos entre alertas del mismo tipo

    MENSAJES = {
        "fatiga":      "⚠ ALERTA: Fatiga detectada. Descanse.",
        "bostezo":     "⚠ ALERTA: Bostezo detectado. Señal de cansancio.",
        "distraccion": "⚠ ALERTA: Distracción detectada. Enfoque la vista.",
    }

    def __init__(self):
        self._ultimo_tiempo = {"fatiga": 0, "bostezo": 0, "distraccion": 0}
        self._pygame_ok = False
        self._inicializar_audio()

    def _inicializar_audio(self):
        """Intenta inicializar pygame para audio. Falla silenciosamente si no está disponible."""
        try:
            import pygame
            pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)
            self._pygame = pygame
            self._pygame_ok = True
            print("[INFO] Sistema de audio inicializado correctamente.")
        except Exception as e:
            print(f"[WARN] Audio no disponible: {e}. Las alertas serán solo visuales.")

    def _generar_tono(self, tipo):
        """Genera un tono de alerta sin necesidad de archivo de audio externo."""
        if not self._pygame_ok:
            return
        try:
            import numpy as np
            freq = {"fatiga": 880, "bostezo": 660, "distraccion": 770}.get(tipo, 750)
            duracion = 0.4  # segundos
            sample_rate = 44100
            t = np.linspace(0, duracion, int(sample_rate * duracion), False)
            tono = (np.sin(2 * np.pi * freq * t) * 32767).astype(np.int16)
            # Repetir para canal mono requerido por pygame
            tono_stereo = np.column_stack([tono, tono])
            sonido = self._pygame.sndarray.make_sound(tono_stereo)
            sonido.play()
        except Exception:
            pass  # Falla silenciosa

    def activar(self, tipo):
        """
        Activa la alerta del tipo especificado si ha pasado el cooldown.

        Parámetros
        ----------
        tipo : str — "fatiga", "bostezo" o "distraccion"
        """
        ahora = time.time()
        if ahora - self._ultimo_tiempo.get(tipo, 0) < self.COOLDOWN_SEG:
            return

        self._ultimo_tiempo[tipo] = ahora
        print(f"[ALERTA] {self.MENSAJES.get(tipo, tipo.upper())}")
        self._generar_tono(tipo)

    def cerrar(self):
        """Libera recursos de audio."""
        if self._pygame_ok:
            try:
                self._pygame.mixer.quit()
            except Exception:
                pass
