# -*- coding: utf-8 -*-
"""
(15)(16) 姿态/高度/空速控制：内环俯仰，外环高度与空速。
简化：输出目标俯仰角 theta_ref 和油门指令 (0~1)，供动力学与电机使用。
"""
import math
from dataclasses import dataclass
from typing import Tuple


@dataclass
class GNCParams:
    kp_altitude: float = 0.05
    ki_altitude: float = 0.01
    kp_airspeed: float = 2.0
    theta_climb_max_rad: float = 0.3
    theta_descend_max_rad: float = -0.2


def altitude_hold(h_m: float, h_ref_m: float, v_mps: float,
                  params: GNCParams, dt_s: float,
                  integral: float = 0.0) -> Tuple[float, float]:
    """
    高度保持：输出目标俯仰角 (rad) 与油门修正 (0~1)。
    简化：theta_ref = Kp*(h_ref - h)，限幅；油门由空速环或固定。
    """
    err = h_ref_m - h_m
    integral_new = integral + err * dt_s
    theta_ref = params.kp_altitude * err + params.ki_altitude * integral_new
    theta_ref = max(params.theta_descend_max_rad, min(params.theta_climb_max_rad, theta_ref))
    # 油门粗调：爬升略增、下降略减
    throttle_bias = 0.6 + 0.2 * math.tanh(err / 20.0)
    throttle_bias = max(0.2, min(1.0, throttle_bias))
    return theta_ref, throttle_bias


def airspeed_hold(v_mps: float, v_ref_mps: float, params: GNCParams) -> float:
    """空速保持：输出油门修正 (0~1)。"""
    err = v_ref_mps - v_mps
    throttle = 0.6 + params.kp_airspeed * err * 0.02
    return max(0.0, min(1.0, throttle))


def combined_gnc(h_m: float, h_ref_m: float, v_mps: float, v_ref_mps: float,
                 params: GNCParams, dt_s: float, integral: float = 0.0) -> Tuple[float, float]:
    """联合：目标俯仰角 (rad)、油门 (0~1)。"""
    theta_ref, th_alt = altitude_hold(h_m, h_ref_m, v_mps, params, dt_s, integral)
    th_spd = airspeed_hold(v_mps, v_ref_mps, params)
    throttle = 0.5 * th_alt + 0.5 * th_spd
    return theta_ref, max(0.0, min(1.0, throttle))
