# -*- coding: utf-8 -*-
"""
(20) 环境与场景：风、湍流、标准大气。与能量管理中的天气影响发电一致。
"""
import math
import random
from dataclasses import dataclass
from typing import Tuple


def rho_isa(h_m: float) -> float:
    """ISA 密度 kg/m^3。"""
    return 1.225 * (1 - 0.0065 * min(h_m, 11000) / 288.15) ** 4.256


def wind_model(h_m: float, t_s: float, wind_base_mps: float = 2.0,
               gust_mps: float = 0.5) -> Tuple[float, float]:
    """高度与时间 → 北向/东向风 (m/s)。简化：随高度略增 + 随机阵风。"""
    scale = 1.0 + 0.001 * h_m
    w_n = wind_base_mps * scale + gust_mps * (random.random() - 0.5) * 2
    w_e = gust_mps * (random.random() - 0.5) * 2
    return w_n, w_e


def solar_irradiance(weather: str, h_m: float) -> float:
    """天气与高度 → 辐照度 (0~1)。与 drone 中 WEATHER_IRRADIANCE 一致。"""
    base = {"sunny": 0.9, "cloudy": 0.55, "overcast": 0.2}.get(weather.lower(), 0.7)
    # 高度越高大气吸收越少，略增
    return min(1.0, base * (1.0 + 0.0001 * h_m))
