#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一入口：按配置依次运行「能量分配 → 无人机飞行 → 迫降」仿真。
用法:
  python run_simulation.py                    # 使用 config.json，跑全流程、弹窗
  python run_simulation.py --config my.json   # 指定配置
  python run_simulation.py --stages drone      # 只跑无人机
  python run_simulation.py --headless         # 不弹窗（适合参数扫描调用）
"""
import argparse
import json
import os
import sys

# 保证从本目录可导入同目录模块
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)


def load_config(config_path=None):
    path = config_path or os.path.join(SCRIPT_DIR, "01_config", "config.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def run_allocation(config, headless):
    from models.energy_allocation_model import EnergyAllocationModel

    c = config["allocation"]
    model = EnergyAllocationModel(
        solar_generation=c["solar_generation"],
        load_demand=c["load_demand"],
        battery_capacity=c["battery_capacity"],
        battery_soc_initial=c["battery_soc_initial"],
        battery_charge_eff=c["battery_charge_eff"],
        battery_discharge_eff=c["battery_discharge_eff"],
        battery_soc_min=c["battery_soc_min"],
        hydrogen_prod_eff=c["hydrogen_prod_eff"],
        hydrogen_gen_eff=c["hydrogen_gen_eff"],
        hydrogen_storage_cap=c["hydrogen_storage_cap"],
    )
    model.calculate_allocation()
    if not headless:
        model.print_results()
    save_path = os.path.join(SCRIPT_DIR, "03_output", "output_allocation.png") if headless else None
    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
    model.plot_model(show=not headless, save_path=save_path)
    return {"allocation_results": model.results}


def run_drone(config, headless):
    from simulation.drone_energy_management import DroneFlightControllerWithVisualization

    c = config["drone"]
    initial_soc = c.get("initial_soc", 60.0)
    duration = c.get("duration_sec", 30)
    controller = DroneFlightControllerWithVisualization(initial_soc=initial_soc)
    controller.start_flight(duration=duration, show_plot=not headless)
    final_soc = controller.sensor.current_soc
    return {"final_soc": final_soc, "duration_sec": duration}


def run_force_land(config, headless, inherit_soc=None):
    from simulation.force_land_simulation import run_force_land_procedure

    fl_initial = dict(config.get("force_land_initial", {}))
    if inherit_soc is not None:
        fl_initial["battery_soc"] = round(inherit_soc, 2)
        fl_initial["battery_dod"] = round(100 - inherit_soc, 2)
    out = run_force_land_procedure(initial_status=fl_initial, silent=headless)
    trigger_reasons, time_records, height_records, wing_angle_records, soc_records, power_source_records, final_soc, final_altitude = out
    return {
        "trigger_reasons": trigger_reasons,
        "final_soc": final_soc,
        "final_altitude": final_altitude,
        "landing_time_sec": time_records[-1] if time_records else 0,
        "triggered": len(trigger_reasons) > 0,
    }


def main():
    parser = argparse.ArgumentParser(description="光氢复合无人机仿真统一入口")
    parser.add_argument("--config", "-c", default=None, help="配置文件路径，默认 config.json")
    parser.add_argument(
        "--stages",
        "-s",
        choices=["allocation", "drone", "force_land", "all"],
        default="all",
        help="运行阶段：allocation=能量分配, drone=飞行, force_land=迫降, all=全流程",
    )
    parser.add_argument("--headless", action="store_true", help="不弹窗、少打印，适合批量/参数扫描")
    args = parser.parse_args()

    config = load_config(args.config)
    stages = args.stages
    headless = args.headless

    if stages == "all":
        stages_list = ["allocation", "drone", "force_land"]
    else:
        stages_list = [stages]

    summary = {}
    drone_final_soc = None

    if "allocation" in stages_list:
        print("\n========== 阶段 1/3：能量分配模型 ==========")
        summary["allocation"] = run_allocation(config, headless)

    if "drone" in stages_list:
        print("\n========== 阶段 2/3：无人机飞行 ==========")
        summary["drone"] = run_drone(config, headless)
        drone_final_soc = summary["drone"].get("final_soc")

    if "force_land" in stages_list:
        print("\n========== 阶段 3/3：迫降仿真 ==========")
        summary["force_land"] = run_force_land(config, headless, inherit_soc=drone_final_soc)

    if headless:
        print("\n[Headless] 运行完成。摘要:", json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print("\n========== 全流程结束 ==========")
        if drone_final_soc is not None:
            print(f"  无人机飞行结束 SOC: {drone_final_soc:.2f}%")
        if "force_land" in summary and summary["force_land"].get("triggered"):
            print(f"  迫降触发原因: {summary['force_land'].get('trigger_reasons', [])}")
            print(f"  迫降结束 SOC: {summary['force_land'].get('final_soc'):.2f}%  高度: {summary['force_land'].get('final_altitude'):.1f}m")

    return summary


if __name__ == "__main__":
    main()
