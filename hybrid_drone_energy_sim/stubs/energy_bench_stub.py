# -*- coding: utf-8 -*-
"""
(25) 能源系统台架测试程序雏形：燃料电池+电池+负载的功率分配与保护测试逻辑。
实台架需接硬件；此处为脚本接口与测试用例定义，可与现有能量管理逻辑对齐。
"""
import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def bench_test_profile() -> list:
    """台架测试功率曲线：时间(s), 负载功率(W)。"""
    return [
        (0, 0), (10, 100), (60, 300), (120, 300), (180, 500), (240, 200), (300, 0),
    ]


def run_bench_sim(profile: list) -> list:
    """按功率曲线仿真：调用能量分配/管理逻辑，返回每步 SOC、燃料电池功率等。"""
    from models.energy_allocation_model import EnergyAllocationModel
    results = []
    soc = 0.6
    for t, load_W in profile:
        load_kWh = load_W * 0.001  # 假设 1s 段
        solar = 50  # 假设 50W
        model = EnergyAllocationModel(
            solar_generation=solar * 0.001, load_demand=load_kWh, battery_capacity=2.0,
            battery_soc_initial=soc, battery_charge_eff=0.95, battery_discharge_eff=0.92,
            battery_soc_min=0.2, hydrogen_prod_eff=0.75, hydrogen_gen_eff=0.8, hydrogen_storage_cap=0.1,
        )
        model.calculate_allocation()
        soc = model.results["battery_soc_final"]
        results.append({"t_s": t, "load_W": load_W, "soc": soc, "solar_to_load": model.results["solar_to_load"]})
    return results


if __name__ == "__main__":
    profile = bench_test_profile()
    out = run_bench_sim(profile)
    print("Bench sim steps:", len(out))
    for r in out[:5]:
        print(r)
