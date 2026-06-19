"""
evaluate.py — Evaluación del rendimiento del sistema SleepGuard
Calcula Precisión, Recall y F1-Score usando un archivo de ground truth.

Uso:
    python evaluate.py --pred logs/sesion.csv --gt datos/ground_truth.csv

SleepGuard | Universidad de Lima | IAA 2026-1
"""

import argparse
import pandas as pd
import numpy as np
from pathlib import Path


def cargar_csv(ruta, nombre):
    ruta = Path(ruta)
    if not ruta.exists():
        raise FileNotFoundError(f"Archivo no encontrado: {ruta}")
    df = pd.read_csv(ruta, parse_dates=["timestamp"])
    print(f"[INFO] {nombre}: {len(df)} registros cargados.")
    return df


def calcular_metricas(tp, fp, fn):
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall    = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1        = (2 * precision * recall / (precision + recall)
                 if (precision + recall) > 0 else 0.0)
    return precision, recall, f1


def evaluar(pred_path, gt_path, ventana_seg=2.0):
    """
    Compara predicciones vs ground truth con una ventana de tolerancia.

    Parámetros
    ----------
    pred_path : str — CSV de predicciones del sistema
    gt_path   : str — CSV de ground truth anotado manualmente
    ventana_seg : float — tolerancia en segundos para match temporal
    """
    pred = cargar_csv(pred_path, "Predicciones")
    gt   = cargar_csv(gt_path,   "Ground Truth")

    tipos = ["FATIGA", "BOSTEZO", "DISTRACCION"]
    resultados = {}

    print("\n" + "=" * 55)
    print("  EVALUACIÓN DE RENDIMIENTO — SleepGuard")
    print("=" * 55)

    for tipo in tipos:
        pred_tipo = pred[pred["tipo_evento"] == tipo]["timestamp"].tolist()
        gt_tipo   = gt[gt["tipo_evento"]   == tipo]["timestamp"].tolist()

        tp, fp, fn = 0, 0, 0
        gt_usados = set()

        for p_ts in pred_tipo:
            match = False
            for i, g_ts in enumerate(gt_tipo):
                if i in gt_usados:
                    continue
                dif = abs((p_ts - g_ts).total_seconds())
                if dif <= ventana_seg:
                    tp += 1
                    gt_usados.add(i)
                    match = True
                    break
            if not match:
                fp += 1

        fn = len(gt_tipo) - len(gt_usados)

        precision, recall, f1 = calcular_metricas(tp, fp, fn)
        resultados[tipo] = {"TP": tp, "FP": fp, "FN": fn,
                             "Precisión": precision, "Recall": recall, "F1": f1}

        print(f"\n  [{tipo}]")
        print(f"    TP={tp}  FP={fp}  FN={fn}")
        print(f"    Precisión : {precision:.1%}")
        print(f"    Recall    : {recall:.1%}")
        print(f"    F1-Score  : {f1:.3f}")

    # Promedios macro
    prec_avg  = np.mean([v["Precisión"] for v in resultados.values()])
    rec_avg   = np.mean([v["Recall"]    for v in resultados.values()])
    f1_avg    = np.mean([v["F1"]        for v in resultados.values()])

    print("\n" + "-" * 55)
    print(f"  PROMEDIO MACRO:")
    print(f"    Precisión : {prec_avg:.1%}")
    print(f"    Recall    : {rec_avg:.1%}")
    print(f"    F1-Score  : {f1_avg:.3f}")
    print("=" * 55)

    # Exportar resultados
    out = Path("logs/evaluacion_resultados.csv")
    rows = []
    for tipo, v in resultados.items():
        rows.append({"Tipo": tipo, **v})
    rows.append({"Tipo": "PROMEDIO", "TP": "-", "FP": "-", "FN": "-",
                 "Precisión": prec_avg, "Recall": rec_avg, "F1": f1_avg})
    pd.DataFrame(rows).to_csv(out, index=False)
    print(f"\n[INFO] Resultados guardados en {out}")


def generar_gt_ejemplo():
    """Genera un CSV de ground truth de ejemplo para pruebas."""
    import random
    from datetime import datetime, timedelta

    base = datetime(2026, 7, 1, 10, 0, 0)
    registros = []
    tipos = ["FATIGA", "BOSTEZO", "DISTRACCION"]
    for i in range(30):
        tipo = random.choice(tipos)
        ts = base + timedelta(seconds=random.randint(0, 900))
        registros.append({"timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                           "tipo_evento": tipo})

    Path("datos").mkdir(exist_ok=True)
    df = pd.DataFrame(registros).sort_values("timestamp")
    df.to_csv("datos/ground_truth.csv", index=False)
    print("[INFO] Archivo datos/ground_truth.csv de ejemplo generado.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluador SleepGuard")
    parser.add_argument("--pred", default="logs/sesion.csv",
                        help="CSV de predicciones del sistema")
    parser.add_argument("--gt",   default="datos/ground_truth.csv",
                        help="CSV de ground truth anotado manualmente")
    parser.add_argument("--ventana", type=float, default=2.0,
                        help="Ventana de tolerancia temporal en segundos")
    parser.add_argument("--generar-gt", action="store_true",
                        help="Genera un archivo de ground truth de ejemplo")
    args = parser.parse_args()

    if args.generar_gt:
        generar_gt_ejemplo()
    else:
        evaluar(args.pred, args.gt, args.ventana)
