#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
参数扫描：对多组参数跑「无人机飞行 → 迫降」，汇总结果到 CSV。
用法:
  python parameter_sweep.py                    # 使用默认扫描参数
  python parameter_sweep.py --config my.json   # 配置文件（含 sweep 段则用其作为网格）
  python parameter_sweep.py -o results.csv     # 指定输出 CSV
"""
import argparse
import csv
import itertools
import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)


def load_config(config_path=None):
    path = config_path or os.path.join(SCRIPT_DIR, "01_config", "config.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_sweep_grid(config):
    """从 config 的 sweep 段或默认值生成参数网格。"""
    sweep = config.get("sweep", {})
    if sweep:
        # 例如 sweep: { "drone.initial_soc": [40,50,60], "drone.duration_sec": [15,30] }
        keys = list(sweep.keys())
        value_lists = [sweep[k] for k in keys]
        grid = []
        for combo in itertools.product(*value_lists):
            grid.append(dict(zip(keys, combo)))
        return grid
    # 默认网格
    return [
        {"drone.initial_soc": 40, "drone.duration_sec": 15},
        {"drone.initial_soc": 40, "drone.duration_sec": 30},
        {"drone.initial_soc": 50, "drone.duration_sec": 15},
        {"drone.initial_soc": 50, "drone.duration_sec": 30},
        {"drone.initial_soc": 60, "drone.duration_sec": 15},
        {"drone.initial_soc": 60, "drone.duration_sec": 30},
    ]


def apply_variant(base_config, variant):
    """把 variant 的键（如 'drone.initial_soc'）写回 base_config 的嵌套字典。"""
    import copy
    cfg = copy.deepcopy(base_config)
    for key, value in variant.items():
        parts = key.split(".")
        d = cfg
        for p in parts[:-1]:
            if p not in d:
                d[p] = {}
            d = d[p]
        d[parts[-1]] = value
    return cfg


def run_one_sweep(cfg, headless=True):
    """跑一次：无人机 → 迫降（继承飞行结束 SOC），返回可写 CSV 的一行。"""
    from run_simulation import run_drone, run_force_land

    summary_drone = run_drone(cfg, headless=headless)
    drone_final_soc = summary_drone.get("final_soc")
    summary_fl = run_force_land(cfg, headless=headless, inherit_soc=drone_final_soc)

    row = {
        "initial_soc": cfg["drone"].get("initial_soc", ""),
        "duration_sec": cfg["drone"].get("duration_sec", ""),
        "drone_final_soc": round(drone_final_soc, 2) if drone_final_soc is not None else "",
        "force_land_triggered": summary_fl.get("triggered", False),
        "trigger_reasons": "|".join(summary_fl.get("trigger_reasons", [])),
        "force_land_final_soc": round(summary_fl.get("final_soc", 0), 2),
        "force_land_final_altitude": round(summary_fl.get("final_altitude", 0), 2),
        "landing_time_sec": summary_fl.get("landing_time_sec", 0),
    }
    return row


def main():
    import matplotlib
    matplotlib.use("Agg")  # 无界面后端，避免参数扫描时弹窗

    parser = argparse.ArgumentParser(description="参数扫描：无人机+迫降多组参数跑批")
    parser.add_argument("--config", "-c", default=None, help="配置文件路径")
    parser.add_argument("--output", "-o", default=None, help="输出 CSV 路径，默认 03_output/output_sweep.csv")
    parser.add_argument("--no-allocation", action="store_true", help="跳过能量分配阶段（仅扫 drone/force_land）")
    args = parser.parse_args()

    config = load_config(args.config)
    grid = build_sweep_grid(config)
    out_path = args.output or os.path.join(SCRIPT_DIR, "03_output", "output_sweep.csv")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    # 可选：先跑一次能量分配（用第一组参数生成的 config）
    if not args.no_allocation and grid:
        from run_simulation import run_allocation
        cfg0 = apply_variant(config, grid[0])
        print("运行一次能量分配模型（用于参考）…")
        run_allocation(cfg0, headless=True)

    rows = []
    for i, variant in enumerate(grid):
        cfg = apply_variant(config, variant)
        print(f"  [{i+1}/{len(grid)}] initial_soc={cfg['drone'].get('initial_soc')}, duration_sec={cfg['drone'].get('duration_sec')}")
        row = run_one_sweep(cfg, headless=True)
        row["run_id"] = i + 1
        rows.append(row)

    fieldnames = ["run_id", "initial_soc", "duration_sec", "drone_final_soc", "force_land_triggered",
                  "trigger_reasons", "force_land_final_soc", "force_land_final_altitude", "landing_time_sec"]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    print(f"\n结果已写入: {out_path}")
    print("前几行预览:")
    for r in rows[:5]:
        print(" ", r)
    if len(rows) > 5:
        print(" ...")
    return rows


if __name__ == "__main__":
    main()
