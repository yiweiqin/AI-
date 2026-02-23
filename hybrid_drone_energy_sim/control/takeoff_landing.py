# -*- coding: utf-8 -*-
"""
(18) 起飞/着陆逻辑：起飞阶段油门与俯仰、着陆拉平与关油。可与迫降模块衔接。
"""
from enum import Enum
from typing import Tuple


class FlightPhaseEnum(Enum):
    GROUND = "ground"
    TAKEOFF = "takeoff"
    CLIMB = "climb"
    CRUISE = "cruise"
    DESCEND = "descend"
    APPROACH = "approach"
    LANDING = "landing"
    FORCE_LAND = "force_land"  # 异常迫降


def update_phase(h_m: float, v_mps: float, current_phase: FlightPhaseEnum,
                 h_ref_m: float, force_land_triggered: bool) -> FlightPhaseEnum:
    """根据高度、速度、目标高度与是否迫降，更新飞行阶段。"""
    if force_land_triggered:
        return FlightPhaseEnum.FORCE_LAND
    if current_phase == FlightPhaseEnum.GROUND and v_mps > 8 and h_m < 2:
        return FlightPhaseEnum.TAKEOFF
    if current_phase == FlightPhaseEnum.TAKEOFF and h_m >= 5:
        return FlightPhaseEnum.CLIMB
    if current_phase == FlightPhaseEnum.CLIMB and h_m >= h_ref_m * 0.9:
        return FlightPhaseEnum.CRUISE
    if current_phase == FlightPhaseEnum.CRUISE and h_ref_m < h_m * 0.9:
        return FlightPhaseEnum.DESCEND
    if current_phase == FlightPhaseEnum.DESCEND and h_m < 30:
        return FlightPhaseEnum.APPROACH
    if current_phase == FlightPhaseEnum.APPROACH and h_m < 2:
        return FlightPhaseEnum.LANDING
    if current_phase == FlightPhaseEnum.LANDING and h_m <= 0:
        return FlightPhaseEnum.GROUND
    return current_phase


def throttle_pitch_for_phase(phase: FlightPhaseEnum, h_m: float, h_ref_m: float,
                              v_mps: float) -> Tuple[float, float]:
    """各阶段建议油门 (0~1) 与俯仰角 (rad)。"""
    if phase == FlightPhaseEnum.GROUND:
        return 0.0, 0.0
    if phase == FlightPhaseEnum.TAKEOFF:
        return 0.9, 0.25
    if phase == FlightPhaseEnum.CLIMB:
        return 0.85, 0.2
    if phase == FlightPhaseEnum.CRUISE:
        return 0.6, 0.05
    if phase == FlightPhaseEnum.DESCEND:
        return 0.4, -0.1
    if phase == FlightPhaseEnum.APPROACH:
        return 0.35, -0.15
    if phase == FlightPhaseEnum.LANDING:
        return 0.1, -0.1
    if phase == FlightPhaseEnum.FORCE_LAND:
        return 0.3, -0.2
    return 0.5, 0.0
