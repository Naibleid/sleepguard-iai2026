"""
metrics.py — Cálculo de métricas de fatiga y distracción
SleepGuard | Universidad de Lima
"""

import numpy as np
import cv2


def distancia_euclidiana(p1, p2):
    """Distancia euclidiana entre dos puntos 2D."""
    return np.linalg.norm(p1 - p2)


def calcular_EAR(puntos_ojo):
    """
    Calcula el Eye Aspect Ratio (EAR).
    Fórmula: (‖p2−p6‖ + ‖p3−p5‖) / (2 × ‖p1−p4‖)

    Parámetros
    ----------
    puntos_ojo : np.ndarray de shape (6, 2)
        Coordenadas [p1..p6] del contorno del ojo.

    Retorna
    -------
    float : valor EAR (≈0.30 abierto, ≈0 cerrado)
    """
    # Distancias verticales
    A = distancia_euclidiana(puntos_ojo[1], puntos_ojo[5])  # p2 - p6
    B = distancia_euclidiana(puntos_ojo[2], puntos_ojo[4])  # p3 - p5
    # Distancia horizontal
    C = distancia_euclidiana(puntos_ojo[0], puntos_ojo[3])  # p1 - p4

    ear = (A + B) / (2.0 * C)
    return float(ear)


def calcular_MAR(puntos_boca):
    """
    Calcula el Mouth Aspect Ratio (MAR).
    Adaptado de Abtahi et al. (2011).

    Parámetros
    ----------
    puntos_boca : np.ndarray de shape (8, 2)
        Contorno externo de la boca.

    Retorna
    -------
    float : valor MAR (> 0.60 indica bostezo)
    """
    # Distancias verticales (3 pares)
    A = distancia_euclidiana(puntos_boca[1], puntos_boca[7])
    B = distancia_euclidiana(puntos_boca[2], puntos_boca[6])
    C = distancia_euclidiana(puntos_boca[3], puntos_boca[5])
    # Distancia horizontal
    D = distancia_euclidiana(puntos_boca[0], puntos_boca[4])

    mar = (A + B + C) / (3.0 * D)
    return float(mar)


# Modelo 3D genérico de puntos faciales (en mm, sistema de coordenadas del rostro)
MODELO_3D = np.array([
    [0.0,    0.0,    0.0],     # Punta de la nariz (punto 1)
    [0.0,   -63.6,  -12.5],    # Mentón (punto 152)
    [-43.3,  32.7,  -26.0],    # Comisura ojo izquierdo (punto 263)
    [43.3,   32.7,  -26.0],    # Comisura ojo derecho (punto 33)
    [-28.9, -28.9,  -24.1],    # Comisura labio izquierdo (punto 287)
    [28.9,  -28.9,  -24.1],    # Comisura labio derecho (punto 57)
], dtype=np.float64)


def estimar_pose(puntos_2d, ancho_frame, alto_frame):
    """
    Estima la orientación de la cabeza usando solvePnP.

    Parámetros
    ----------
    puntos_2d : np.ndarray de shape (6, 2)
        Proyecciones 2D de los 6 puntos del modelo facial.
    ancho_frame, alto_frame : int
        Dimensiones del frame para la matriz de cámara.

    Retorna
    -------
    yaw : float (grados) — rotación horizontal
    pitch : float (grados) — rotación vertical
    """
    focal = ancho_frame
    centro = (ancho_frame / 2, alto_frame / 2)
    matriz_camara = np.array([
        [focal, 0,     centro[0]],
        [0,     focal, centro[1]],
        [0,     0,     1        ]
    ], dtype=np.float64)

    coef_distorsion = np.zeros((4, 1))

    exito, vec_rotacion, vec_traslacion = cv2.solvePnP(
        MODELO_3D,
        puntos_2d.astype(np.float64),
        matriz_camara,
        coef_distorsion,
        flags=cv2.SOLVEPNP_ITERATIVE
    )

    if not exito:
        return 0.0, 0.0

    # Convertir vector de rotación a matriz de rotación
    matriz_rotacion, _ = cv2.Rodrigues(vec_rotacion)

    # Descomponer en ángulos de Euler
    sy = np.sqrt(matriz_rotacion[0, 0]**2 + matriz_rotacion[1, 0]**2)
    singular = sy < 1e-6

    if not singular:
        pitch = np.degrees(np.arctan2(matriz_rotacion[2, 1], matriz_rotacion[2, 2]))
        yaw   = np.degrees(np.arctan2(-matriz_rotacion[2, 0], sy))
    else:
        pitch = np.degrees(np.arctan2(-matriz_rotacion[1, 2], matriz_rotacion[1, 1]))
        yaw   = np.degrees(np.arctan2(-matriz_rotacion[2, 0], sy))

    return float(yaw), float(pitch)
