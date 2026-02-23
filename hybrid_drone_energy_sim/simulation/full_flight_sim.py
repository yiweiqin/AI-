# -*- coding: utf-8 -*-
"""
(19) 全量飞行仿真闭环：动力学 → 气动 → 需用功率 → 能量管理 → 可用功率 → 电机推力 → 动力学。
将现有能量管理嵌进闭环，形成完整飞行仿真。
"""
import math
import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from dataclasses import dataclass, field
from typing import List, Dict, Any

from models.aero_model import AeroParams, rho_isa, required_power_W
from models.flight_dynamics import State3DOF, step_3dof, thrust_from_power_W
from models.mass_balance import default_aircraft_components, total_mass_cg
from models.motor_propeller_model import MotorPropParams, power_to_thrust_N
from mission.mission_planner import default_mission, get_current_phase_and_target
from control.gnc_controller import GNCParams, combined_gnc
from control.takeoff_landing import FlightPhaseEnum, update_phase, throttle_pitch_for_phase
from models.environment import rho_isa as env_rho


@dataclass
class SimState:
    t_s: float = 0.0
    state_3dof: State3DOF = field(default_factory=lambda: State3DOF(0, 0, 0, 0, 5.0))
    phase: FlightPhaseEnum = FlightPhaseEnum.GROUND
    soc: float = 0.6
    h2_mass_g: float = 50.0
    integral_alt: float = 0.0
    log: List[Dict[str, Any]] = field(default_factory=list)


def run_full_flight_sim(dt_s: float = 0.5, t_max_s: float = 300.0,
                        mission_waypoints=None) -> List[Dict[str, Any]]:
    """
    运行全量闭环仿真。不直接调用 drone_energy_management 的类（避免 matplotlib 等），
    用其逻辑的简化版：按 SOC 给可用功率，电机模型转推力，动力学步进。
    """
    comps = default_aircraft_components()
    mass_kg, _, _, _ = total_mass_cg(comps)
    aero = AeroParams()
    motor = MotorPropParams()
    gnc_params = GNCParams()
    waypoints = mission_waypoints or default_mission()

    state_3dof = State3DOF(0, 0, 15, 0.1, mass_kg)
    sim = SimState(state_3dof=state_3dof, soc=0.6, h2_mass_g=50.0, phase=FlightPhaseEnum.TAKEOFF)
    sim.phase = FlightPhaseEnum.CLIMB

    log = []
    for step in range(int(t_max_s / dt_s)):
        t = step * dt_s
        h, v = sim.state_3dof.h_m, sim.state_3dof.v_mps
        target = get_current_phase_and_target(t, waypoints)
        h_ref, v_ref = target["h_m"], target["v_mps"]

        # GNC
        theta_ref, throttle = combined_gnc(h, h_ref, v, v_ref, gnc_params, dt_s, sim.integral_alt)
        sim.integral_alt += (h_ref - h) * dt_s

        # 可用功率：简化能量管理——SOC 中高时给足，低时限功率
        if sim.soc < 0.2:
            available_power_W = 100.0
        elif sim.soc < 0.5:
            available_power_W = 250.0
        else:
            available_power_W = 400.0
        available_power_W *= throttle

        # 电机：功率 → 推力
        thrust = power_to_thrust_N(available_power_W, max(0.1, v), motor)

        # 动力学步进（用 GNC 给出的目标俯仰角更新状态）
        rho = env_rho(h)
        st = sim.state_3dof
        st_updated = State3DOF(st.x_m, st.h_m, st.v_mps, theta_rad=theta_ref, mass_kg=st.mass_kg)
        new_state = step_3dof(st_updated, thrust, dt_s)
        sim.state_3dof = new_state

        # 简单 SOC 消耗：与功率成正比
        sim.soc -= available_power_W * dt_s / 3600.0 / 2000.0 * 100  # 假设 2000Wh 电池
        sim.soc = max(0.05, min(1.0, sim.soc))

        sim.t_s = t + dt_s
        sim.phase = update_phase(new_state.h_m, new_state.v_mps, sim.phase, h_ref, False)

        log.append({
            "t_s": round(sim.t_s, 2),
            "x_m": round(new_state.x_m, 2),
            "h_m": round(new_state.h_m, 2),
            "v_mps": round(new_state.v_mps, 2),
            "soc": round(sim.soc, 4),
            "phase": sim.phase.value,
            "throttle": round(throttle, 3),
        })
        if new_state.h_m <= 0 and t > 10:
            break

    return log


if __name__ == "__main__":
    log = run_full_flight_sim(dt_s=1.0, t_max_s=120)
    print("Steps:", len(log))
    if log:
        print("First:", log[0])
        print("Last:", log[-1])
