# -*- coding: utf-8 -*-
"""
(7) 飞行力学/动力学：位置、速度、姿态随时间的演化。
简化 3DOF 纵向：x(水平), h(高度), V(空速)，俯仰角 theta。
"""
import math
from dataclasses import dataclass
from typing import Tuple


@dataclass
class State3DOF:
    x_m: float
    h_m: float
    v_mps: float
    theta_rad: float
    mass_kg: float


def step_3dof(state: State3DOF, thrust_N: float, dt_s: float,
              g: float = 9.81) -> State3DOF:
    """
    简化纵向 3DOF：只考虑俯仰角与重力、推力在航迹上的分量。
    dV/dt = (T - D)/m - g*sin(gamma), dh/dt = V*sin(gamma), dx/dt = V*cos(gamma).
    此处用 theta 近似 gamma（小角度），且忽略阻力随 V 的变化，仅用推力与重力。
    """
    m = state.mass_kg
    V = state.v_mps
    theta = state.theta_rad
    # 简化：轴向加速度 (T - mg*sin(theta))/m
    ax = (thrust_N - m * g * math.sin(theta)) / m
    V_new = V + ax * dt_s
    V_new = max(0.1, V_new)
    # 航迹角近似为 theta
    dh = V * math.sin(theta) * dt_s
    dx = V * math.cos(theta) * dt_s
    return State3DOF(
        x_m=state.x_m + dx,
        h_m=state.h_m + dh,
        v_mps=V_new,
        theta_rad=state.theta_rad,
        mass_kg=m,
    )


def thrust_from_power_W(power_W: float, v_mps: float, eta: float = 0.7) -> float:
    """由电机功率与空速估算推力 (N)：T = eta * P / V。"""
    if v_mps <= 0.01:
        return 0.0
    return eta * power_W / v_mps
