# -*- coding: utf-8 -*-
"""
(8) 质量与重心：结构、电池、氢罐、燃料电池、太阳能、载荷的质量与重心。
供动力学与配平用。
"""
from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class Component:
    name: str
    mass_kg: float
    x_cg_m: float
    y_cg_m: float
    z_cg_m: float


def total_mass_cg(components: List[Component]) -> Tuple[float, float, float, float]:
    """总质量 (kg) 与重心 (x,y,z) m。"""
    m_tot = 0.0
    mx, my, mz = 0.0, 0.0, 0.0
    for c in components:
        m_tot += c.mass_kg
        mx += c.mass_kg * c.x_cg_m
        my += c.mass_kg * c.y_cg_m
        mz += c.mass_kg * c.z_cg_m
    if m_tot <= 0:
        return 0.0, 0.0, 0.0, 0.0
    return m_tot, mx / m_tot, my / m_tot, mz / m_tot


def default_aircraft_components() -> List[Component]:
    """默认光氢复合机组分（示例）。"""
    return [
        Component("structure", 2.0, 0.2, 0.0, 0.0),
        Component("battery", 1.2, 0.15, 0.0, 0.0),
        Component("fuel_cell", 0.8, 0.25, 0.0, 0.0),
        Component("h2_tank", 0.3, 0.3, 0.0, 0.0),
        Component("solar_wing", 0.5, 0.2, 0.0, 0.05),
        Component("payload", 0.2, 0.1, 0.0, 0.0),
    ]


if __name__ == "__main__":
    comps = default_aircraft_components()
    m, x, y, z = total_mass_cg(comps)
    print(f"Total mass: {m} kg, CG: ({x:.3f}, {y:.3f}, {z:.3f}) m")
