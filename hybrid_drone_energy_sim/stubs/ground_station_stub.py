# -*- coding: utf-8 -*-
"""
(24) 地面站雏形：读取飞行日志或仿真输出，显示遥测、可扩展为一键迫降等。
实飞时接串口/网络；此处仅文件输入。
"""
import os
import sys
import json

# 项目根目录（output/ 在根下）
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def load_telemetry_from_csv(path: str) -> list:
    """从 CSV 日志加载遥测。"""
    from utils.data_logger import read_flight_log_csv
    return read_flight_log_csv(path)


def display_telemetry_summary(log: list) -> None:
    """打印遥测摘要。"""
    if not log:
        print("No telemetry.")
        return
    last = log[-1]
    print("=== 地面站遥测摘要 ===")
    print(f"  最后时刻 t_s: {last.get('t_s')}")
    print(f"  位置 x_m: {last.get('x_m')}  高度 h_m: {last.get('h_m')}")
    print(f"  空速 v_mps: {last.get('v_mps')}  SOC: {last.get('soc')}")
    print(f"  阶段: {last.get('phase')}")
    print("======================")


if __name__ == "__main__":
    default_log = os.path.join(ROOT, "03_output", "flight_log_full_sim.csv")
    path = sys.argv[1] if len(sys.argv) > 1 else default_log
    if os.path.exists(path):
        log = load_telemetry_from_csv(path)
        display_telemetry_summary(log)
    else:
        print(f"File not found: {path}. Run run_mission.py first.")
