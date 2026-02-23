# -*- coding: utf-8 -*-
"""
(10) 电机+螺旋桨模型：给定电功率/转速 → 推力；或给定目标推力求需用功率。
简化：T = eta * P / V（稳态），并限制最大推力。
"""
from dataclasses import dataclass
from typing import Tuple


@dataclass
class MotorPropParams:
    max_power_W: float = 800.0
    prop_efficiency: float = 0.7
    max_thrust_N: float = 50.0


def power_to_thrust_N(power_W: float, v_mps: float, params: MotorPropParams) -> float:
    """电功率 (W) 与空速 (m/s) → 推力 (N)。T = eta*P/V，V 过小则限推。"""
    if v_mps < 0.5:
        v_mps = 0.5
    T = params.prop_efficiency * power_W / v_mps
    return min(params.max_thrust_N, max(0.0, T))


def thrust_to_power_W(thrust_N: float, v_mps: float, params: MotorPropParams) -> float:
    """目标推力 (N) 与空速 → 需用电功率 (W)。"""
    if v_mps < 0.01:
        v_mps = 0.01
    P = thrust_N * v_mps / params.prop_efficiency
    return min(params.max_power_W, max(0.0, P))
