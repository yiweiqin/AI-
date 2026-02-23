# -*- coding: utf-8 -*-
"""
(13) 氢罐/供氢模型：压力、温度、容积 → 可用氢量、流量上限。
理想气体近似：n = pV/(RT)，质量 = n*M。高压氢用实际状态方程更准，此处简化。
"""
import math
from dataclasses import dataclass
from typing import Tuple

R = 8.314  # J/(mol·K)
M_H2 = 2.016e-3  # kg/mol


@dataclass
class TankParams:
    volume_L: float = 5.0
    max_pressure_MPa: float = 35.0
    min_pressure_MPa: float = 0.5
    max_flow_g_per_s: float = 0.5


def pressure_to_mass_g(p_MPa: float, V_L: float, T_K: float = 298.15) -> float:
    """压力 (MPa)、容积 (L)、温度 (K) → 氢质量 (g)。pV = nRT, m = n*M."""
    p_Pa = p_MPa * 1e6
    V_m3 = V_L * 1e-3
    n = p_Pa * V_m3 / (R * T_K)
    return n * M_H2 * 1000.0  # g


def mass_to_pressure_MPa(mass_g: float, V_L: float, T_K: float = 298.15) -> float:
    """氢质量 (g) → 压力 (MPa)。"""
    n = (mass_g / 1000.0) / M_H2
    V_m3 = V_L * 1e-3
    p_Pa = n * R * T_K / V_m3
    return p_Pa / 1e6


def consume_h2(mass_g: float, flow_g_per_s: float, dt_s: float,
               params: TankParams) -> Tuple[float, float]:
    """当前质量 (g)，流量 (g/s)，dt → 剩余质量 (g)，实际消耗 (g)。"""
    consumed = min(mass_g, flow_g_per_s * dt_s, params.max_flow_g_per_s * dt_s)
    return mass_g - consumed, consumed


if __name__ == "__main__":
    m = pressure_to_mass_g(35.0, 5.0)
    print(f"35 MPa, 5 L -> {m:.2f} g H2")
    p = mass_to_pressure_MPa(m * 0.5, 5.0)
    print(f"Half mass -> {p:.2f} MPa")
