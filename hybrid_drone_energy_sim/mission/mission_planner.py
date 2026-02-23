# -*- coding: utf-8 -*-
"""
(14) 航迹/任务规划：航点、高度层、阶段（爬升/巡航/下降）。
输出期望轨迹供控制律跟踪。
"""
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Waypoint:
    x_m: float
    h_m: float
    v_mps: float
    phase: str  # climb, cruise, descend, loiter


def parse_mission_phases(waypoints: List[Waypoint]) -> List[dict]:
    """将航点序列转为阶段列表：每段 (phase, duration_est, target_h, target_v)。"""
    out = []
    for i, wp in enumerate(waypoints):
        out.append({
            "phase": wp.phase,
            "x_m": wp.x_m,
            "h_m": wp.h_m,
            "v_mps": wp.v_mps,
        })
    return out


def default_mission() -> List[Waypoint]:
    """默认任务：起飞→爬升→巡航→下降→结束。"""
    return [
        Waypoint(0, 0, 10, "climb"),
        Waypoint(200, 50, 15, "climb"),
        Waypoint(500, 100, 25, "cruise"),
        Waypoint(2000, 100, 25, "cruise"),
        Waypoint(2200, 50, 20, "descend"),
        Waypoint(2400, 0, 10, "descend"),
    ]


def get_current_phase_and_target(t: float, waypoints: List[Waypoint],
                                 segment_durations_s: Optional[List[float]] = None) -> dict:
    """根据时间 t 返回当前阶段与目标高度、速度。segment_durations_s 若为 None 则按距离与速度粗估。"""
    if not waypoints:
        return {"phase": "cruise", "h_m": 50, "v_mps": 20}
    # 简化：按航点线性插值，每段假设 60s
    if segment_durations_s is None:
        segment_durations_s = [60] * (len(waypoints) - 1)
    t_acc = 0.0
    for i in range(len(waypoints) - 1):
        dt = segment_durations_s[i] if i < len(segment_durations_s) else 60
        if t <= t_acc + dt:
            w0, w1 = waypoints[i], waypoints[i + 1]
            s = (t - t_acc) / dt
            return {
                "phase": w1.phase,
                "h_m": w0.h_m + s * (w1.h_m - w0.h_m),
                "v_mps": w0.v_mps + s * (w1.v_mps - w0.v_mps),
                "x_m": w0.x_m + s * (w1.x_m - w0.x_m),
            }
        t_acc += dt
    w = waypoints[-1]
    return {"phase": w.phase, "h_m": w.h_m, "v_mps": w.v_mps, "x_m": w.x_m}
