# -*- coding: utf-8 -*-
"""
(17) 导航/状态估计：仿真中可为真实值+噪声；实飞用 IMU+GPS 等。
"""
import math
import random
from dataclasses import dataclass
from typing import Tuple


@dataclass
class EstimatedState:
    x_m: float
    h_m: float
    v_mps: float
    theta_rad: float


def add_noise(x: float, std: float) -> float:
    if std <= 0:
        return x
    return x + random.gauss(0, std)


def estimate_state(true_x: float, true_h: float, true_v: float, true_theta: float,
                   noise_pos_m: float = 0.0, noise_vel_mps: float = 0.0,
                   noise_attitude_rad: float = 0.0) -> EstimatedState:
    """真实状态 + 高斯噪声 → 估计状态（仿真用）。"""
    return EstimatedState(
        x_m=add_noise(true_x, noise_pos_m),
        h_m=add_noise(true_h, noise_pos_m),
        v_mps=add_noise(true_v, noise_vel_mps),
        theta_rad=add_noise(true_theta, noise_attitude_rad),
    )


def perfect_estimate(true_x: float, true_h: float, true_v: float, true_theta: float) -> EstimatedState:
    """无噪声估计。"""
    return EstimatedState(x_m=true_x, h_m=true_h, v_mps=true_v, theta_rad=true_theta)
