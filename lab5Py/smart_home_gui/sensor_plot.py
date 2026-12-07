"""
Лабораторна робота 05 -- модуль візуалізації.
Логіку взято з lab_04_plot_results.py (ЛР4, варіант 2): графіки температури
(з маркерами аномалій SmartAlertSensor), вологості, тиску та CO2.
Графік CO2 будується лише тоді, коли серед сенсорів є AirQualitySensor.
"""

import csv
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt

from sensor_simulation import DATA_DIR

CO2_THRESHOLD = 1000  # ppm
RESULTS_FILE = Path(__file__).resolve().parent / "results.png"


def load_sensor_data(data_dir: Path = DATA_DIR) -> dict[str, dict]:
    """Зчитує всі sensor_*.csv та повертає словник sensor_id -> ряди даних."""
    sensor_data = {}
    for file in sorted(data_dir.glob("sensor_*.csv")):
        sensor_id = file.stem.replace("sensor_", "")
        timestamps, temps, hums, presses, alerts, co2 = [], [], [], [], [], []

        with file.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            has_co2 = "co2" in (reader.fieldnames or [])
            for row in reader:
                timestamps.append(datetime.fromisoformat(row["timestamp"]))
                temps.append(float(row["temperature"]))
                hums.append(int(row["humidity"]))
                presses.append(int(row["pressure"]))
                alerts.append(row.get("alert", "NO") == "YES")
                if has_co2:
                    co2.append(int(row["co2"]))

        sensor_data[sensor_id] = {
            "time": timestamps, "temp": temps, "hum": hums,
            "press": presses, "alert": alerts,
            "co2": co2 if has_co2 else None,
        }
    return sensor_data


def plot_results(labels: dict[str, str] | None = None, show: bool = True) -> bool:
    """
    Будує графіки за CSV-файлами з директорії sensor_data.
    labels -- необов'язкова відповідність id -> назва сенсора для легенди.
    Повертає False, якщо даних немає.
    """
    sensor_data = load_sensor_data()
    if not sensor_data:
        return False

    labels = labels or {}

    def label_of(sid: str) -> str:
        return f"{labels[sid]} ({sid})" if sid in labels else sid

    has_co2 = any(d["co2"] is not None for d in sensor_data.values())
    n_plots = 4 if has_co2 else 3
    fig, axes = plt.subplots(n_plots, 1, figsize=(12, 3.2 * n_plots), sharex=True)
    ax1, ax2, ax3 = axes[0], axes[1], axes[2]

    # Температура + аномалії розумних сенсорів
    alert_legend_added = False
    for sid, d in sensor_data.items():
        ax1.plot(d["time"], d["temp"], label=label_of(sid), alpha=0.7)
        alert_times = [t for t, a in zip(d["time"], d["alert"]) if a]
        alert_temps = [v for v, a in zip(d["temp"], d["alert"]) if a]
        if alert_times:
            label = "Аномалія (Smart Alert)" if not alert_legend_added else None
            ax1.scatter(alert_times, alert_temps, color="red", marker="x", s=60,
                        zorder=5, label=label)
            alert_legend_added = True
    ax1.set_title("Температура, °C")

    for sid, d in sensor_data.items():
        ax2.plot(d["time"], d["hum"], label=label_of(sid), alpha=0.7)
    ax2.set_title("Вологість, %")

    for sid, d in sensor_data.items():
        ax3.plot(d["time"], d["press"], label=label_of(sid), alpha=0.7)
    ax3.set_title("Атмосферний тиск, Па")

    if has_co2:
        ax4 = axes[3]
        for sid, d in sensor_data.items():
            if d["co2"] is not None:
                ax4.plot(d["time"], d["co2"], label=label_of(sid), alpha=0.7,
                         marker="o", markersize=3)
        ax4.axhline(CO2_THRESHOLD, color="red", linestyle="--",
                    label=f"Поріг {CO2_THRESHOLD} ppm")
        ax4.set_title("Концентрація CO₂, ppm (AirQualitySensor)")

    for ax in axes:
        ax.grid(True)
        ax.legend(loc="center left", bbox_to_anchor=(1, 0.5), fontsize=8)

    plt.xlabel("Час")
    plt.tight_layout()
    fig.savefig(RESULTS_FILE, dpi=100)
    if show:
        plt.show()
    else:
        plt.close(fig)
    return True
