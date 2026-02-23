# -*- coding: utf-8 -*-
"""
(26) 数据记录与事后分析：飞行日志写 CSV、与仿真对比、绘图。
"""
import csv
import os
from typing import List, Dict, Any


def write_flight_log_csv(log: List[Dict[str, Any]], path: str) -> None:
    """将仿真/实飞日志写入 CSV。"""
    if not log:
        return
    keys = list(log[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(log)


def read_flight_log_csv(path: str) -> List[Dict[str, Any]]:
    """读取飞行日志 CSV。"""
    with open(path, "r", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return list(r)


def plot_log_summary(log: List[Dict[str, Any]], save_path: str = None) -> None:
    """简单绘图：t-h, t-v, t-soc。"""
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return
    t = [float(x["t_s"]) for x in log]
    h = [float(x.get("h_m", 0)) for x in log]
    v = [float(x.get("v_mps", 0)) for x in log]
    soc = [float(x.get("soc", 0)) * 100 for x in log]
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
    ax1.plot(t, h, "b-")
    ax1.set_ylabel("h (m)")
    ax1.set_title("Altitude")
    ax2.plot(t, v, "g-")
    ax2.set_ylabel("V (m/s)")
    ax2.set_title("Airspeed")
    ax3.plot(t, soc, "r-")
    ax3.set_ylabel("SOC (%)")
    ax3.set_xlabel("t (s)")
    ax3.set_title("Battery SOC")
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=100, bbox_inches="tight")
    plt.close()


if __name__ == "__main__":
    log = [{"t_s": i, "h_m": i * 2, "v_mps": 20, "soc": 0.6 - i * 0.001} for i in range(100)]
    write_flight_log_csv(log, os.path.join(os.path.dirname(__file__), "test_log.csv"))
    plot_log_summary(log, os.path.join(os.path.dirname(__file__), "test_log_plot.png"))
