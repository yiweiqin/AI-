# -*- coding: utf-8 -*-
"""
(9) 燃料电池详细模型：给定功率求耗氢，或给定氢流量求功率；效率、发热。
基于电化学反应，效率随功率变化（部分负荷效率略高）。
"""
import math
from dataclasses import dataclass
from typing import Tuple


# 氢低热值 LHV ≈ 120 MJ/kg = 33.33 Wh/g
H2_LHV_WH_PER_G = 33.33


@dataclass
class FuelCellParams:
    max_power_W: float = 500.0
    min_power_W: float = 50.0
    eff_nominal: float = 0.5
    eff_at_partial: float = 0.55  # 部分负荷略高
    partial_ratio: float = 0.4


def power_to_h2_flow_g_per_s(power_W: float, params: FuelCellParams) -> float:
    """给定输出功率 (W)，返回耗氢流量 (g/s)。"""
    if power_W <= 0:
        return 0.0
    eff = params.eff_nominal
    if power_W < params.max_power_W * params.partial_ratio:
        eff = params.eff_at_partial
    # P = eta * m_dot_kg_s * LHV_J_kg => m_dot_kg_s = P/(eta*LHV)
    LHV_J_per_kg = 120e6
    m_dot_kg_s = power_W / (eff * LHV_J_per_kg)
    return m_dot_kg_s * 1000.0  # g/s


def h2_flow_to_power_W(h2_flow_g_per_s: float, params: FuelCellParams) -> float:
    """给定氢流量 (g/s)，求最大可输出功率 (W)。"""
    if h2_flow_g_per_s <= 0:
        return 0.0
    LHV_J_per_kg = 120e6
    energy_W = h2_flow_g_per_s / 1000.0 * LHV_J_per_kg * params.eff_nominal
    return min(params.max_power_W, max(0.0, energy_W))


def fuel_cell_temperature_dot(T_C: float, power_W: float, ambient_C: float = 25.0,
                              cooling_coeff: float = 0.01) -> float:
    """温度变化率 dT/dt 简化：发热与散热。"""
    heat_in = power_W * 0.3  # 约 30% 发热
    heat_out = cooling_coeff * (T_C - ambient_C)
    return (heat_in - heat_out) / 50.0  # 热容近似
