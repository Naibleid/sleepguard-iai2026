"""
dashboard.py — Dashboard de monitoreo de sesión SleepGuard
Ejecutar con: streamlit run dashboard.py

SleepGuard | Universidad de Lima | IAA 2026-1
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
from datetime import datetime
import time

# ─── CONFIGURACIÓN DE PÁGINA ──────────────────────────────────────────────────
st.set_page_config(
    page_title="SleepGuard Dashboard",
    page_icon="😴",
    layout="wide",
    initial_sidebar_state="expanded"
)

LOG_PATH = Path("logs/sesion.csv")

COLORES = {
    "FATIGA":      "#FF4444",
    "BOSTEZO":     "#FF8C00",
    "DISTRACCION": "#CC44FF",
}

# ─── ESTILO PERSONALIZADO ─────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem; font-weight: 800;
        color: #1F3864; margin-bottom: 0;
    }
    .sub-header {
        font-size: 0.95rem; color: #666; margin-bottom: 1.5rem;
    }
    .metric-card {
        background: #f8f9fa; border-radius: 12px;
        padding: 1rem; text-align: center;
        border-left: 5px solid #2E75B6;
    }
    .alerta-fatiga     { border-left-color: #FF4444 !important; }
    .alerta-bostezo    { border-left-color: #FF8C00 !important; }
    .alerta-distraccion { border-left-color: #CC44FF !important; }
</style>
""", unsafe_allow_html=True)


def cargar_datos():
    """Carga el CSV de log. Retorna DataFrame vacío si no existe."""
    if not LOG_PATH.exists():
        return pd.DataFrame(columns=["timestamp", "tipo_evento", "EAR", "MAR", "yaw", "pitch"])
    try:
        df = pd.read_csv(LOG_PATH, parse_dates=["timestamp"])
        return df
    except Exception:
        return pd.DataFrame(columns=["timestamp", "tipo_evento", "EAR", "MAR", "yaw", "pitch"])


# ─── ENCABEZADO ───────────────────────────────────────────────────────────────
st.markdown('<p class="main-header">😴 SleepGuard</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Sistema de Detección de Fatiga y Distracción | Universidad de Lima | IAA 2026-1</p>',
            unsafe_allow_html=True)
st.divider()

# ─── SIDEBAR ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://upload.wikimedia.org/wikipedia/commons/thumb/1/11/Logo_Universidad_de_Lima.svg/320px-Logo_Universidad_de_Lima.svg.png",
             width=180)
    st.markdown("### ⚙️ Configuración")
    auto_refresh = st.toggle("Auto-refresh (5s)", value=False)
    mostrar_raw = st.toggle("Mostrar datos crudos", value=False)
    st.divider()
    st.markdown("**Umbrales configurados:**")
    st.markdown("- EAR fatiga: `< 0.25`")
    st.markdown("- MAR bostezo: `> 0.60`")
    st.markdown("- Yaw distracción: `> ±30°`")
    st.markdown("- Pitch distracción: `> ±20°`")
    st.divider()
    st.markdown("**ODS asociados:**")
    st.markdown("🎯 ODS 3 — Salud y Bienestar")
    st.markdown("🎯 ODS 8 — Trabajo Decente")

# ─── CARGA DE DATOS ───────────────────────────────────────────────────────────
df = cargar_datos()

# ─── MÉTRICAS PRINCIPALES ────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)

total_eventos = len(df)
n_fatiga      = len(df[df["tipo_evento"] == "FATIGA"])      if not df.empty else 0
n_bostezo     = len(df[df["tipo_evento"] == "BOSTEZO"])     if not df.empty else 0
n_distraccion = len(df[df["tipo_evento"] == "DISTRACCION"]) if not df.empty else 0

with col1:
    st.metric("📊 Total Eventos", total_eventos)
with col2:
    st.metric("😴 Fatiga", n_fatiga, delta=None)
with col3:
    st.metric("🥱 Bostezo", n_bostezo)
with col4:
    st.metric("👀 Distracción", n_distraccion)

st.divider()

# ─── GRÁFICOS ─────────────────────────────────────────────────────────────────
if df.empty:
    st.info("⏳ No hay datos de sesión disponibles. Ejecuta **main.py** para iniciar el monitoreo y luego recarga este dashboard.")
    st.markdown("""
    ### 🚀 Cómo usar SleepGuard

    1. Abre una terminal y ejecuta:
    ```bash
    python main.py
    ```
    2. El sistema comenzará a monitorear tu rostro en tiempo real.
    3. Cuando detecte fatiga, bostezo o distracción, generará una alerta y registrará el evento.
    4. Al cerrar con **Q**, los eventos se guardan en `logs/sesion.csv`.
    5. Recarga este dashboard para ver el análisis completo.
    """)
else:
    # Gráfico 1: Timeline de eventos
    st.subheader("📈 Línea de Tiempo de Eventos")
    fig_timeline = px.scatter(
        df,
        x="timestamp",
        y="tipo_evento",
        color="tipo_evento",
        color_discrete_map=COLORES,
        size_max=12,
        title="Distribución temporal de eventos detectados",
        labels={"timestamp": "Tiempo", "tipo_evento": "Tipo de Evento"},
        height=280
    )
    fig_timeline.update_traces(marker=dict(size=12, symbol="diamond"))
    fig_timeline.update_layout(showlegend=True, margin=dict(t=40, b=20))
    st.plotly_chart(fig_timeline, use_container_width=True)

    col_a, col_b = st.columns(2)

    with col_a:
        # Gráfico 2: Distribución de eventos (torta)
        st.subheader("🥧 Distribución de Eventos")
        conteo = df["tipo_evento"].value_counts().reset_index()
        conteo.columns = ["Evento", "Cantidad"]
        fig_pie = px.pie(
            conteo,
            names="Evento",
            values="Cantidad",
            color="Evento",
            color_discrete_map=COLORES,
            hole=0.4,
            height=300
        )
        fig_pie.update_layout(margin=dict(t=20, b=20))
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_b:
        # Gráfico 3: EAR a lo largo del tiempo
        st.subheader("👁️ EAR por Evento")
        fig_ear = px.scatter(
            df,
            x="timestamp",
            y="EAR",
            color="tipo_evento",
            color_discrete_map=COLORES,
            title="Eye Aspect Ratio en momentos de evento",
            labels={"timestamp": "Tiempo", "EAR": "EAR"},
            height=300
        )
        fig_ear.add_hline(y=0.25, line_dash="dash", line_color="red",
                          annotation_text="Umbral fatiga (0.25)")
        fig_ear.update_layout(margin=dict(t=20, b=20))
        st.plotly_chart(fig_ear, use_container_width=True)

    # Gráfico 4: MAR
    st.subheader("👄 MAR — Detección de Bostezos")
    fig_mar = px.bar(
        df[df["tipo_evento"] == "BOSTEZO"] if not df[df["tipo_evento"] == "BOSTEZO"].empty else df,
        x="timestamp",
        y="MAR",
        color_discrete_sequence=["#FF8C00"],
        title="Mouth Aspect Ratio en eventos de bostezo",
        height=260,
        labels={"timestamp": "Tiempo", "MAR": "MAR"}
    )
    fig_mar.add_hline(y=0.60, line_dash="dash", line_color="orange",
                      annotation_text="Umbral bostezo (0.60)")
    st.plotly_chart(fig_mar, use_container_width=True)

    # Tabla de datos crudos
    if mostrar_raw:
        st.subheader("📋 Datos de la Sesión")
        st.dataframe(
            df.sort_values("timestamp", ascending=False),
            use_container_width=True,
            hide_index=True
        )

        # Botón de descarga
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Descargar log CSV",
            data=csv,
            file_name=f"sleepguard_sesion_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
            mime="text/csv"
        )

# ─── AUTO REFRESH ─────────────────────────────────────────────────────────────
if auto_refresh:
    time.sleep(5)
    st.rerun()

# ─── FOOTER ───────────────────────────────────────────────────────────────────
st.divider()
st.markdown(
    "<p style='text-align:center; color:#999; font-size:0.8rem;'>"
    "SleepGuard © 2026 | Universidad de Lima | Inteligencia Artificial Aplicada | "
    "ODS 3 & ODS 8</p>",
    unsafe_allow_html=True
)
