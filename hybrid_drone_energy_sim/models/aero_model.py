# -*- coding: utf-8 -*-
"""
(6) 气动模型：升力/阻力随迎角、速度、高度变化。
固定翼简化：CL(alpha), CD(alpha)，需用推力 = 阻力，需用功率 = 推力 * 速度 / 推进效率。
"""
import math
from dataclasses import dataclass
from typing import Tuple


@dataclass
class AeroParams:
    wing_area_m2: float = 0.5
    ar: float = 8.0
    cd0: float = 0.02
    k: float = 0.0  # 1/(pi*e*AR), e 取 0.8 则 k≈0.05
    cl_alpha: float = 0.1  # 每度
    alpha_stall_deg: float = 15.0

    def __post_init__(self):
        if self.k == 0:
            self.k = 1.0 / (math.pi * 0.8 * self.ar)


def rho_isa(h_m: float) -> float:
    """ISA 大气密度 kg/m^3，简化指数模型。"""
    return 1.225 * (1 - 0.0065 * h_m / 288.15) ** 4.256


def cl_alpha_deg(alpha_deg: float, params: AeroParams) -> float:
    """升力系数，线性段 + 失速限制。"""
    cl = params.cl_alpha * alpha_deg * math.pi / 180.0
    cl = max(-1.2, min(1.2, cl))
    return cl


def cd_alpha_deg(alpha_deg: float, params: AeroParams) -> float:
    """阻力系数：CD = CD0 + k*CL^2。"""
    cl = cl_alpha_deg(alpha_deg, params)
    return params.cd0 + params.k * cl * cl


def lift_drag_N(rho: float, tas_mps: float, alpha_deg: float,
                params: AeroParams) -> Tuple[float, float]:
    """升力、阻力 (N)。"""
    q = 0.5 * rho * tas_mps * tas_mps * params.wing_area_m2
    cl = cl_alpha_deg(alpha_deg, params)
    cd = cd_alpha_deg(alpha_deg, params)
    L = q * cl
    D = q * cd
    return L, D


def required_thrust_N(rho: float, tas_mps: float, alpha_deg: float,
                     params: AeroParams, mass_kg: float, gamma_rad: float = 0.0) -> float:
    """需用推力 (N)：平衡阻力 + 重力分量（爬升为正）。"""
    L, D = lift_drag_N(rho, tas_mps, alpha_deg, params)
    g = 9.81
    # 简化：L = W*cos(gamma), T = D + W*sin(gamma)
    W = mass_kg * g
    return D + W * math.sin(gamma_rad)


def required_power_W(rho: float, tas_mps: float, alpha_deg: float,
                     params: AeroParams, mass_kg: float, gamma_rad: float = 0.0,
                     prop_eff: float = 0.7) -> float:
    """需用功率 (W)：T * V / prop_eff。"""
    T = required_thrust_N(rho, tas_mps, alpha_deg, params, mass_kg, gamma_rad)
    if prop_eff <= 0:
        prop_eff = 0.7
    return T * tas_mps / prop_eff
