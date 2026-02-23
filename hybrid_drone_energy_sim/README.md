# 光氢复合无人机能量仿真 + 整机仿真

本目录为**氢能无人机项目**的**能量管理模块**与**整机仿真链路**：含能量分配、飞行中能量管理、迫降仿真、统一入口与参数扫描；并已按《整机飞行所需程序清单》补充**系统稳态、气动、动力学、燃料电池/电机/氢罐、GNC、全量飞行闭环、任务脚本、数据记录、地面站雏形、BOM 模板**等，共 29 项程序均有对应文件或说明。关键参数与系统整体稳态模型一致，详见 **`02_docs/参数与系统模型对齐说明.md`**。

## 目录结构

*按逻辑顺序列出（配置 → 文档与输出 → 任务数据 → 代码包 → 根目录入口）。带数字前缀的目录（01_～04_）在资源管理器中会排在前列，便于与下文一致查看。*

```
hybrid_drone_energy_sim/
├── 01_config/            # 配置与 BOM 模板
│   ├── config.json       # 能量/无人机/迫降参数，参数扫描网格
│   ├── config_full.json  # 整机气动/质量/GNC/电机/氢罐等
│   └── BOM_template.csv  # 采购清单模板
├── 02_docs/               # 汇报与说明文档
├── 03_output/             # 运行生成的结果（CSV、图片）
├── 04_missions/           # 任务脚本
│   └── mission_example.json
├── models/                # 物理与系统模型
│   ├── aero_model.py, flight_dynamics.py, mass_balance.py, motor_propeller_model.py
│   ├── environment.py, fuel_cell_model.py, hydrogen_tank_model.py
│   ├── energy_allocation_model.py, system_steady_model.py
├── control/              # 控制与 GNC
│   ├── gnc_controller.py, takeoff_landing.py, state_estimator.py
├── mission/              # 任务规划
│   └── mission_planner.py
├── simulation/           # 仿真流程
│   ├── drone_energy_management.py, force_land_simulation.py, full_flight_sim.py
├── utils/                # 工具
│   ├── data_logger.py, read_docx.py
├── stubs/                # 桩/接口
│   ├── flight_controller_stub.py, ground_station_stub.py, energy_bench_stub.py
├── run_simulation.py     # 统一入口（根目录）
├── parameter_sweep.py    # 参数扫描（根目录）
├── run_mission.py        # 全量仿真任务（根目录）
└── README.md
```

## 文件说明（核心 + 整机扩展）

*以下按目录结构顺序列出，非字母序。*

| 路径 | 作用 |
|------|------|
| `01_config/` | 全局参数（config.json、config_full.json）、BOM 模板；**参数需与系统模型/导师确认** |
| `02_docs/` | 模块说明、汇报摘要、算例结果、参数对齐、整机清单等 |
| `03_output/` | 参数扫描 CSV、全量仿真日志、分配图（运行后生成） |
| `04_missions/` | 任务 JSON，供 `run_mission.py` 读取 |
| `models/` | 气动、动力学、质量、电机/氢罐/燃料电池、能量分配、系统稳态等 |
| `control/` | GNC、起飞着陆、状态估计 |
| `mission/` | 航点与任务规划 |
| `simulation/` | 能量管理可视化、迫降、全量飞行闭环 |
| `utils/` | 数据记录、文档读取 |
| `stubs/` | 飞控/地面站/台架占位实现 |
| `run_simulation.py` | **统一入口**：能量分配 → 无人机飞行 → 迫降 |
| `parameter_sweep.py` | **参数扫描**：结果默认写 `03_output/output_sweep.csv` |
| `run_mission.py` | 全量仿真任务入口 |
| `README.md` | 本说明 |

## 统一入口用法

```bash
# 全流程（弹窗、打印）
python run_simulation.py

# 指定配置文件
python run_simulation.py --config my_config.json

# 只跑某一阶段
python run_simulation.py --stages allocation
python run_simulation.py --stages drone
python run_simulation.py --stages force_land

# 不弹窗、少打印（适合批处理/参数扫描调用）
python run_simulation.py --headless
```

全流程时：先跑能量分配 → 再跑无人机飞行（时长由 `01_config/config.json` 的 `drone.duration_sec` 决定）→ 最后跑迫降，迫降的初始 SOC 会继承飞行结束值。配置文件默认从 `01_config/config.json` 读取。

## 参数扫描用法

```bash
# 使用 01_config/config.json 中的 sweep 网格，结果写入 03_output/output_sweep.csv
python parameter_sweep.py

# 指定输出文件
python parameter_sweep.py -o my_results.csv

# 不先跑能量分配
python parameter_sweep.py --no-allocation
```

在 `config.json` 中可配置扫描网格，例如：

```json
"sweep": {
  "drone.initial_soc": [40, 50, 60],
  "drone.duration_sec": [15, 30]
}
```

会跑 3×2=6 组参数，每组：无人机飞行 → 迫降（继承飞行结束 SOC），结果包含 `drone_final_soc`、`force_land_triggered`、`force_land_final_soc`、`landing_time_sec` 等，写入 CSV。

## 依赖

- Python 3.6+
- matplotlib

## 整机仿真运行

```bash
# 按任务 JSON 跑全量飞行闭环，输出 flight_log_full_sim.csv
python run_mission.py

# 读取该日志并显示遥测摘要
python ground_station_stub.py flight_log_full_sim.csv
```

整机参数见 `01_config/config_full.json`；任务航点可编辑 `04_missions/mission_example.json`。全量仿真日志输出到 `03_output/flight_log_full_sim.csv`。

## 参数与系统模型对齐

本模块所用电池容量、SOC 阈值、燃料电池功率、负载等应与**系统整体稳态模型**一致，便于指导实物设计与结果对比。请参见 **`02_docs/参数与系统模型对齐说明.md`**，并与导师确认后更新 `01_config/` 下配置与代码中的常量。

---

## 文件夹查看顺序

为与上文目录结构一致、方便查看，已使用**数字前缀**固定顺序：

- **01_config、02_docs、03_output、04_missions**：在 Cursor/资源管理器中按「名称」排序时会排在最前（与 README 顺序一致）。程序已改为使用这些路径。
- 若仍存在旧目录 **config、docs、output、missions**，可将其中内容并入对应的 01_～04_ 目录后删除旧目录，避免重复；**02_docs** 目前仅有说明文件，请把原 **docs** 下的 .md、.pdf 等移入 **02_docs**。
- **models、control、mission、simulation、utils、stubs** 因 Python 包名限制不能改为数字前缀，在资源管理器中可能显示为字母序（control → mission → models → simulation → stubs → utils），逻辑顺序仍以 README 为准。

**目录顺序说明**：`01_config`、`02_docs`、`03_output`、`04_missions` 使用数字前缀，在资源管理器按名称排序时会排在前面，与 README 顺序一致。若仍存在旧目录 `config`、`docs`、`output`、`missions`，可将其中内容并入对应 `01_`～`04_` 目录后删除旧目录；`03_output/output_allocation.png` 可运行 `python run_simulation.py --stages allocation` 生成。
