# 😴 SleepGuard
### Sistema de Detección de Fatiga y Distracción en Tiempo Real
**Universidad de Lima | Inteligencia Artificial Aplicada 2026-1**

---

## 📋 Descripción

SleepGuard es un sistema de visión computacional que detecta en tiempo real indicadores de **fatiga** y **distracción** en el operador (conductor o trabajador), generando alertas automáticas para prevenir accidentes.

| ODS asociado | Descripción |
|---|---|
| 🎯 ODS 3 | Salud y Bienestar — reducción de accidentes evitables |
| 🎯 ODS 8 | Trabajo Decente — seguridad laboral en transporte e industria |

---

## ⚠️ Nota sobre los datos de evaluación

Este repositorio contiene **únicamente el código fuente**. Las carpetas `logs/` y `datos/` (donde se guardan los eventos de sesión y el ground truth) están excluidas mediante `.gitignore` y se generan localmente al ejecutar el sistema con datos reales del equipo.

Los valores de precisión, recall y F1-Score que aparecen en el informe deben provenir de pruebas reales ejecutadas por el equipo siguiendo el protocolo de la sección 4.1, **no de datos de ejemplo**.

---

## 🏗️ Arquitectura del sistema

```
sleepguard/
├── main.py          # Módulo principal — bucle de detección en tiempo real
├── metrics.py       # Cálculo de EAR, MAR y estimación de pose de cabeza
├── alerts.py        # Gestión de alertas sonoras y visuales
├── logger.py        # Registro de eventos a CSV
├── dashboard.py     # Dashboard interactivo (Streamlit)
├── evaluate.py      # Evaluación de rendimiento con métricas de clasificación
├── requirements.txt # Dependencias del proyecto
└── logs/            # Carpeta de logs generada automáticamente
```

---

## ⚙️ Requisitos del sistema

- Python **3.10** o superior
- Sistema operativo: Windows 10/11, Ubuntu 20.04+, macOS 12+
- Cámara web estándar (720p recomendado)
- RAM: mínimo 4 GB
- **No se requiere GPU**

---

## 🚀 Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/[usuario]/sleepguard-iai2026.git
cd sleepguard-iai2026
```

### 2. Crear entorno virtual (recomendado)

```bash
python -m venv venv

# Windows:
venv\Scripts\activate

# Linux / macOS:
source venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

---

## ▶️ Ejecución

### Sistema principal de detección (tiempo real)

```bash
python main.py
```

- Presiona **Q** para detener el sistema.
- Los eventos detectados se guardan automáticamente en `logs/sesion.csv`.

### Dashboard de análisis

En una segunda terminal (con el entorno virtual activado):

```bash
streamlit run dashboard.py
```

Abre automáticamente en: `http://localhost:8501`

### Evaluación de rendimiento

```bash
# Generar ground truth de ejemplo
python evaluate.py --generar-gt

# Evaluar con datos reales
python evaluate.py --pred logs/sesion.csv --gt datos/ground_truth.csv
```

---

## 📊 Métricas implementadas

| Métrica | Fórmula | Umbral de alerta |
|---|---|---|
| **EAR** (Eye Aspect Ratio) | `(‖p2−p6‖ + ‖p3−p5‖) / (2×‖p1−p4‖)` | `< 0.25` por ≥ 20 frames |
| **MAR** (Mouth Aspect Ratio) | `(A+B+C) / (3×D)` | `> 0.60` por ≥ 15 frames |
| **Head Pose** (yaw/pitch) | solvePnP (OpenCV) | `yaw > ±30°` o `pitch > ±20°` |

---

## 📁 Estructura de logs

El archivo `logs/sesion.csv` tiene el siguiente formato:

```
timestamp,tipo_evento,EAR,MAR,yaw,pitch
2026-07-01 10:15:32.412,FATIGA,0.1823,0.2341,2.14,-1.23
2026-07-01 10:18:05.891,BOSTEZO,0.2910,0.7124,0.87,3.11
```

---

## 👥 Equipo

| Nombre | Código | Carrera |
|---|---|---|
| Alumno 01 | 20XXXXXX | [Carrera] |
| Alumno 02 | 20XXXXXX | [Carrera] |
| Alumno 03 | 20XXXXXX | [Carrera] |
| Alumno 04 | 20XXXXXX | [Carrera] |
| Alumno 05 | 20XXXXXX | [Carrera] |

**Docente:** [Nombre del docente]
**Curso:** Inteligencia Artificial Aplicada | 2026-1

---

## 📚 Referencias principales

- Soukupová, T., y Čech, J. (2016). Real-time eye blink detection using facial landmarks.
- Lugaresi, C., et al. (2019). MediaPipe: A framework for building perception pipelines.
- Abtahi, S., et al. (2011). YawDD: A yawning detection dataset.
