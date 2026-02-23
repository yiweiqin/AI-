# -*- coding: utf-8 -*-
"""
确保 01_config/02_docs/03_output/04_missions 及代码包目录存在；目录带数字前缀便于按 README 顺序查看。
"""
import os
base = os.path.dirname(os.path.abspath(__file__))
os.chdir(base)
for d in ["01_config", "02_docs", "03_output", "04_missions", "models", "control", "mission", "simulation", "utils", "stubs"]:
    os.makedirs(d, exist_ok=True)
# 仅移动尚未归类的配置/文档/输出文件（代码模块已在对应子包中）
moves = [
    ("config.json", "01_config"),
    ("config_full.json", "01_config"),
    ("BOM_template.csv", "01_config"),
    ("参数与系统模型对齐说明.md", "02_docs"),
    ("整机飞行所需程序清单.md", "02_docs"),
    ("汇报用摘要.md", "02_docs"),
    ("算例结果.md", "02_docs"),
    ("能量管理模块说明.md", "02_docs"),
    ("output_sweep.csv", "03_output"),
    ("flight_log_full_sim.csv", "03_output"),
    ("output_allocation.png", "03_output"),
    ("mission_example.json", "04_missions"),
]
for src, folder in moves:
    p = os.path.join(base, src)
    if os.path.exists(p):
        os.rename(p, os.path.join(base, folder, os.path.basename(src)))
        print("Moved", src, "->", folder)
