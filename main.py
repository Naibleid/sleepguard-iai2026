"""
SleepGuard - Sistema de Detección de Fatiga y Distracción en Tiempo Real
Inteligencia Artificial Aplicada 2026-1 | Universidad de Lima
"""

import cv2
import mediapipe as mp
import numpy as np
import pygame
import time
import pandas as pd
from datetime import datetime
from pathlib import Path
from metrics import calcular_EAR, calcular_MAR, estimar_pose
from alerts import AlertaManager
from logger import EventLogger

# ─── CONFIGURACIÓN DE UMBRALES ────────────────────────────────────────────────
CONFIG = {
    # EAR
    "EAR_UMBRAL": 0.25,          # Por debajo → ojo cerrado
    "EAR_FRAMES_CONSEC": 20,     # Frames consecutivos para activar alerta

    # MAR
    "MAR_UMBRAL": 0.60,          # Por encima → bostezo
    "MAR_FRAMES_CONSEC": 15,

    # HEAD POSE
    "YAW_UMBRAL": 30,            # Grados de rotación horizontal
    "PITCH_UMBRAL": 20,          # Grados de rotación vertical
    "POSE_FRAMES_CONSEC": 20,

    # GENERAL
    "CAMARA_ID": 0,
    "FPS_TARGET": 30,
    "RESOLUCION": (640, 480),
    "GUARDAR_LOG": True,
    "LOG_PATH": "logs/sesion.csv",
}

# ─── ÍNDICES DE LANDMARKS (MediaPipe Face Mesh 468 puntos) ───────────────────
# Ojo derecho
OJO_DER = [33, 160, 158, 133, 153, 144]
# Ojo izquierdo
OJO_IZQ = [362, 385, 387, 263, 373, 380]
# Boca (contorno externo)
BOCA = [61, 39, 0, 269, 291, 405, 17, 181]
# Puntos para estimación de pose (nariz, mentón, ojo izq, ojo der, oreja izq, oreja der)
POSE_PUNTOS = [1, 152, 263, 33, 287, 57]


def obtener_coordenadas(landmarks, indices, w, h):
    """Extrae coordenadas (x, y) de landmarks dados sus índices."""
    return np.array([
        (landmarks[i].x * w, landmarks[i].y * h)
        for i in indices
    ], dtype=np.float64)


def dibujar_overlay(frame, ear, mar, yaw, pitch, estado, contadores):
    """Dibuja métricas y estado sobre el frame."""
    h, w = frame.shape[:2]

    # Panel de fondo semitransparente
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (280, 130), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.5, frame, 0.5, 0, frame)

    # Métricas
    color_ear = (0, 255, 0) if ear >= CONFIG["EAR_UMBRAL"] else (0, 0, 255)
    color_mar = (0, 255, 0) if mar <= CONFIG["MAR_UMBRAL"] else (0, 165, 255)

    cv2.putText(frame, f"EAR: {ear:.3f}", (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, color_ear, 2)
    cv2.putText(frame, f"MAR: {mar:.3f}", (10, 50),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, color_mar, 2)
    cv2.putText(frame, f"Yaw: {yaw:.1f}  Pitch: {pitch:.1f}", (10, 75),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
    cv2.putText(frame, f"Eventos: F={contadores['fatiga']} B={contadores['bostezo']} D={contadores['distraccion']}",
                (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (200, 200, 200), 1)

    # Alerta principal
    if estado == "FATIGA":
        cv2.rectangle(frame, (0, 0), (w, h), (0, 0, 255), 8)
        cv2.putText(frame, "⚠ FATIGA DETECTADA", (w//2 - 160, h - 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 3)
    elif estado == "BOSTEZO":
        cv2.rectangle(frame, (0, 0), (w, h), (0, 165, 255), 6)
        cv2.putText(frame, "⚠ BOSTEZO DETECTADO", (w//2 - 165, h - 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 165, 255), 3)
    elif estado == "DISTRACCION":
        cv2.rectangle(frame, (0, 0), (w, h), (255, 0, 255), 6)
        cv2.putText(frame, "⚠ DISTRACCION", (w//2 - 120, h - 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 0, 255), 3)
    else:
        cv2.putText(frame, "ACTIVO", (w - 110, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    # FPS
    return frame


def main():
    print("=" * 55)
    print("  SleepGuard — Detección de Fatiga y Distracción")
    print("  Universidad de Lima | IAA 2026-1")
    print("  Presiona 'Q' para salir")
    print("=" * 55)

    # Inicializar cámara
    cap = cv2.VideoCapture(CONFIG["CAMARA_ID"])
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CONFIG["RESOLUCION"][0])
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CONFIG["RESOLUCION"][1])
    cap.set(cv2.CAP_PROP_FPS, CONFIG["FPS_TARGET"])

    if not cap.isOpened():
        print("[ERROR] No se pudo abrir la cámara.")
        return

    # Inicializar MediaPipe Face Mesh
    mp_face_mesh = mp.solutions.face_mesh
    face_mesh = mp_face_mesh.FaceMesh(
        static_image_mode=False,
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5
    )

    # Inicializar módulos auxiliares
    alerta_mgr = AlertaManager()
    logger = EventLogger(CONFIG["LOG_PATH"]) if CONFIG["GUARDAR_LOG"] else None

    # Contadores de persistencia
    cont_ear = 0
    cont_mar = 0
    cont_pose = 0

    # Contadores de eventos totales
    contadores = {"fatiga": 0, "bostezo": 0, "distraccion": 0}

    # Estado actual
    estado = "OK"
    tiempo_inicio = time.time()

    print("\n[INFO] Sistema iniciado. Monitoreando...\n")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[ERROR] No se pudo leer el frame.")
            break

        h, w = frame.shape[:2]
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Procesar con MediaPipe
        resultado = face_mesh.process(frame_rgb)

        ear, mar, yaw, pitch = 0.30, 0.20, 0.0, 0.0
        estado = "OK"

        if resultado.multi_face_landmarks:
            lms = resultado.multi_face_landmarks[0].landmark

            # ── Calcular EAR ──────────────────────────────────────────────
            pts_der = obtener_coordenadas(lms, OJO_DER, w, h)
            pts_izq = obtener_coordenadas(lms, OJO_IZQ, w, h)
            ear_der = calcular_EAR(pts_der)
            ear_izq = calcular_EAR(pts_izq)
            ear = (ear_der + ear_izq) / 2.0

            # ── Calcular MAR ──────────────────────────────────────────────
            pts_boca = obtener_coordenadas(lms, BOCA, w, h)
            mar = calcular_MAR(pts_boca)

            # ── Estimación de pose ────────────────────────────────────────
            pts_pose = obtener_coordenadas(lms, POSE_PUNTOS, w, h)
            yaw, pitch = estimar_pose(pts_pose, w, h)

            # ── Motor de decisión ─────────────────────────────────────────
            # FATIGA (EAR)
            if ear < CONFIG["EAR_UMBRAL"]:
                cont_ear += 1
            else:
                cont_ear = 0

            # BOSTEZO (MAR)
            if mar > CONFIG["MAR_UMBRAL"]:
                cont_mar += 1
            else:
                cont_mar = 0

            # DISTRACCIÓN (POSE)
            if abs(yaw) > CONFIG["YAW_UMBRAL"] or abs(pitch) > CONFIG["PITCH_UMBRAL"]:
                cont_pose += 1
            else:
                cont_pose = 0

            # ── Determinar estado (prioridad: FATIGA > DISTRACCION > BOSTEZO)
            if cont_ear >= CONFIG["EAR_FRAMES_CONSEC"]:
                estado = "FATIGA"
                if cont_ear == CONFIG["EAR_FRAMES_CONSEC"]:  # Solo cuenta 1 vez
                    contadores["fatiga"] += 1
                    alerta_mgr.activar("fatiga")
                    if logger:
                        logger.registrar("FATIGA", ear, mar, yaw, pitch)

            elif cont_pose >= CONFIG["POSE_FRAMES_CONSEC"]:
                estado = "DISTRACCION"
                if cont_pose == CONFIG["POSE_FRAMES_CONSEC"]:
                    contadores["distraccion"] += 1
                    alerta_mgr.activar("distraccion")
                    if logger:
                        logger.registrar("DISTRACCION", ear, mar, yaw, pitch)

            elif cont_mar >= CONFIG["MAR_FRAMES_CONSEC"]:
                estado = "BOSTEZO"
                if cont_mar == CONFIG["MAR_FRAMES_CONSEC"]:
                    contadores["bostezo"] += 1
                    alerta_mgr.activar("bostezo")
                    if logger:
                        logger.registrar("BOSTEZO", ear, mar, yaw, pitch)

            # Dibujar landmarks oculares
            mp.solutions.drawing_utils.draw_landmarks(
                frame,
                resultado.multi_face_landmarks[0],
                mp_face_mesh.FACEMESH_LEFT_EYE,
                landmark_drawing_spec=None,
                connection_drawing_spec=mp.solutions.drawing_styles
                    .get_default_face_mesh_contours_style()
            )

        else:
            cv2.putText(frame, "Sin rostro detectado", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

        # Dibujar overlay con métricas
        frame = dibujar_overlay(frame, ear, mar, yaw, pitch, estado, contadores)

        # FPS en pantalla
        fps_actual = 1.0 / max((time.time() - tiempo_inicio), 1e-6)
        tiempo_inicio = time.time()
        cv2.putText(frame, f"FPS: {fps_actual:.1f}", (w - 100, h - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 180, 180), 1)

        cv2.imshow("SleepGuard | Universidad de Lima", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            print("\n[INFO] Sistema detenido por el usuario.")
            break

    # Cierre limpio
    cap.release()
    cv2.destroyAllWindows()
    face_mesh.close()
    alerta_mgr.cerrar()

    if logger:
        logger.guardar()
        print(f"[INFO] Log guardado en: {CONFIG['LOG_PATH']}")

    print(f"\n[RESUMEN] Eventos detectados:")
    print(f"  Fatiga:      {contadores['fatiga']}")
    print(f"  Bostezo:     {contadores['bostezo']}")
    print(f"  Distracción: {contadores['distraccion']}")


if __name__ == "__main__":
    main()
