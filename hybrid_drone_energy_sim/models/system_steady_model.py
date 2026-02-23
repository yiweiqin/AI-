# -*- coding: utf-8 -*-
"""
(5) 系统整体稳态模型
给定飞行工况（阶段、高度、速度），计算功率需求、氢/电消耗、建议氢罐容量等，指导部件选型。
与能量管理模块共用参数，见 config 的 system_steady 段。
"""
from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class FlightPhase:
    name: str
    duration_s: float
    power_demand_W: float
    altitude_m: float
    tas_mps: float


def estimate_power_demand(phase: str, tas_mps: float, altitude_m: float,
                          cruise_power_W: float = 300,
                          climb_power_W: float = 480,
                          descend_power_W: float = 200,
                          hover_power_W: float = 450) -> float:
    """按阶段名估算功率需求（W）。"""
    p = phase.lower()
    if "climb" in p or "爬升" in p:
        return climb_power_W
    if "descend" in p or "下降" in p:
        return descend_power_W
    if "hover" in p or "悬停" in p:
        return hover_power_W
    return cruise_power_W


def system_steady_sizing(phases: List[FlightPhase],
                        battery_capacity_Wh: float,
                        battery_soc_min: float,
                        fuel_cell_eff: float = 0.5,
                        h2_lhv_Wh_per_g: float = 33.3) -> Dict:
    """
    稳态 sizing：总耗能、建议氢耗、电池可放能量等。
    h2_lhv_Wh_per_g: 氢低热值约 33.3 Wh/g (120 MJ/kg)。
    """
    total_energy_Wh = 0.0
    for p in phases:
        total_energy_Wh += p.power_demand_W * p.duration_s / 3600.0

    # 假设燃料电池承担一部分，电池承担一部分（简化：按比例）
    battery_usable_Wh = battery_capacity_Wh * (1 - battery_soc_min)
    h2_energy_if_fc_Wh = max(0, total_energy_Wh - battery_usable_Wh * 0.5)
    h2_mass_g = h2_energy_if_fc_Wh / (fuel_cell_eff * h2_lhv_Wh_per_g)

    return {
        "total_mission_energy_Wh": round(total_energy_Wh, 2),
        "battery_usable_Wh": round(battery_usable_Wh, 2),
        "suggested_h2_mass_g": round(h2_mass_g, 2),
        "suggested_h2_energy_equiv_Wh": round(h2_mass_g * h2_lhv_Wh_per_g * fuel_cell_eff, 2),
        "phases": [(p.name, p.duration_s, p.power_demand_W) for p in phases],
    }


if __name__ == "__main__":
    phases = [
        FlightPhase("climb", 120, 480, 50, 15),
        FlightPhase("cruise", 600, 300, 100, 25),
        FlightPhase("descend", 60, 200, 20, 20),
    ]
    out = system_steady_sizing(phases, battery_capacity_Wh=2000, battery_soc_min=0.2)
    print("系统稳态 sizing:", out)
