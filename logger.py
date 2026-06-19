"""
logger.py — Registro de eventos de la sesión de monitoreo
SleepGuard | Universidad de Lima
"""

import pandas as pd
from datetime import datetime
from pathlib import Path


class EventLogger:
    """
    Registra todos los eventos de fatiga/bostezo/distracción
    con su timestamp y métricas asociadas, exportable a CSV.
    """

    COLUMNAS = ["timestamp", "tipo_evento", "EAR", "MAR", "yaw", "pitch"]

    def __init__(self, ruta_csv="logs/sesion.csv"):
        self._ruta = Path(ruta_csv)
        self._ruta.parent.mkdir(parents=True, exist_ok=True)
        self._registros = []
        self._inicio_sesion = datetime.now()
        print(f"[INFO] Logger inicializado. Log en: {self._ruta}")

    def registrar(self, tipo_evento, ear, mar, yaw, pitch):
        """
        Agrega un nuevo evento al registro.

        Parámetros
        ----------
        tipo_evento : str — "FATIGA", "BOSTEZO" o "DISTRACCION"
        ear, mar, yaw, pitch : float — valores de métricas en el momento del evento
        """
        registro = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
            "tipo_evento": tipo_evento,
            "EAR": round(ear, 4),
            "MAR": round(mar, 4),
            "yaw": round(yaw, 2),
            "pitch": round(pitch, 2),
        }
        self._registros.append(registro)

    def guardar(self):
        """Escribe el log completo a CSV."""
        if not self._registros:
            print("[INFO] No se registraron eventos en esta sesión.")
            return

        df = pd.DataFrame(self._registros, columns=self.COLUMNAS)
        df.to_csv(self._ruta, index=False, encoding="utf-8")
        print(f"[INFO] {len(self._registros)} eventos guardados en {self._ruta}")
        self._imprimir_resumen(df)

    def _imprimir_resumen(self, df):
        """Imprime estadísticas de la sesión en consola."""
        print("\n" + "=" * 45)
        print("  RESUMEN DE SESIÓN")
        print("=" * 45)
        conteo = df["tipo_evento"].value_counts()
        for tipo, n in conteo.items():
            print(f"  {tipo:<15}: {n} eventos")
        dur = (datetime.now() - self._inicio_sesion).seconds
        print(f"  Duración sesión: {dur // 60}m {dur % 60}s")
        print("=" * 45)

    def obtener_dataframe(self):
        """Retorna el DataFrame actual (para uso en dashboard)."""
        if not self._registros:
            return pd.DataFrame(columns=self.COLUMNAS)
        return pd.DataFrame(self._registros, columns=self.COLUMNAS)
