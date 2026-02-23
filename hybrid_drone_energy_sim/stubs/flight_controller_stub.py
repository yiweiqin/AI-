# -*- coding: utf-8 -*-
"""
(22) 飞控程序雏形（仿真侧）：与实飞飞控相同的控制律，输出油门/舵量指令。
实飞飞控为 C/C++ 嵌入式，本脚本为 Python 等价逻辑，便于仿真-实飞一致。
"""
import sys
import os
# 项目根目录加入 path，便于从任意位置运行
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from control.gnc_controller import combined_gnc, GNCParams
from control.takeoff_landing import throttle_pitch_for_phase, FlightPhaseEnum, update_phase


def flight_controller_step(h_m: float, h_ref_m: float, v_mps: float, v_ref_mps: float,
                           phase: str, dt_s: float, integral: float = 0.0) -> dict:
    """
    单步飞控：输入状态与目标，输出指令（油门 0~1，目标俯仰角 rad）。
    与嵌入式飞控接口一致：state_in -> commands_out.
    """
    params = GNCParams()
    try:
        ph = FlightPhaseEnum(phase)
    except ValueError:
        ph = FlightPhaseEnum.CRUISE
    theta_ref, throttle = combined_gnc(h_m, h_ref_m, v_mps, v_ref_mps, params, dt_s, integral)
    return {"throttle": max(0.0, min(1.0, throttle)), "theta_ref_rad": theta_ref}
