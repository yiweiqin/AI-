# -*- coding: utf-8 -*-
"""
(21) 任务/场景脚本：加载 mission_example.json 等，运行全量仿真并写日志。
"""
import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from mission.mission_planner import Waypoint, get_current_phase_and_target
from simulation.full_flight_sim import run_full_flight_sim
from utils.data_logger import write_flight_log_csv


def load_mission(path: str) -> list:
    """从 JSON 加载航点。"""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    wps = []
    for w in data.get("waypoints", []):
        wps.append(Waypoint(
            x_m=w["x_m"], h_m=w["h_m"], v_mps=w["v_mps"], phase=w.get("phase", "cruise")
        ))
    return wps


if __name__ == "__main__":
    mission_path = os.path.join(SCRIPT_DIR, "04_missions", "mission_example.json")
    waypoints = load_mission(mission_path) if os.path.exists(mission_path) else None
    log = run_full_flight_sim(dt_s=1.0, t_max_s=200.0, mission_waypoints=waypoints)
    out_path = os.path.join(SCRIPT_DIR, "03_output", "flight_log_full_sim.csv")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    write_flight_log_csv(log, out_path)
    print(f"Done. Logged {len(log)} rows to {out_path}")
