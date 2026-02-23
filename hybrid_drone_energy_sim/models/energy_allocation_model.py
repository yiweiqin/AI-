#!/usr/bin/python3
 
# -*- coding: utf-8 -*-
"""
Spyder Editor

This is a temporary script file.
"""

# 导入可视化库并配置中文
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['SimHei']  # 解决中文乱码
plt.rcParams['axes.unicode_minus'] = False    # 解决负号显示问题
plt.rcParams['figure.facecolor'] = 'white'    # 适配深色主题

class EnergyAllocationModel:
    """太阳能-氢能-电池能量分配模型（带可视化）"""
    def __init__(self, 
                 solar_generation, load_demand, battery_capacity,
                 battery_soc_initial, battery_charge_eff, battery_discharge_eff,
                 battery_soc_min, hydrogen_prod_eff, hydrogen_gen_eff, hydrogen_storage_cap
                 ):
        # 初始化参数（已修复属性名）
        self.solar = solar_generation
        self.load = load_demand
        self.bat_cap = battery_capacity
        self.bat_soc_init = battery_soc_initial  # 正确属性名
        self.bat_charge_eff = battery_charge_eff
        self.bat_discharge_eff = battery_discharge_eff
        self.bat_soc_min = battery_soc_min
        self.h2_prod_eff = hydrogen_prod_eff
        self.h2_gen_eff = hydrogen_gen_eff
        self.h2_storage_cap = hydrogen_storage_cap
        
        # 初始化结果字典
        self.results = {
            "solar_to_load": 0, "solar_to_battery": 0, "solar_to_hydrogen": 0,
            "battery_to_load": 0, "hydrogen_to_load": 0, "battery_soc_final": 0,
            "hydrogen_storage_change": 0, "energy_loss": 0, "unmet_load": 0
        }

    def calculate_allocation(self):
        """核心能量分配计算"""
        # 1. 太阳能直供负载
        self.results["solar_to_load"] = min(self.solar, self.load)
        remaining_solar = self.solar - self.results["solar_to_load"]
        remaining_load = self.load - self.results["solar_to_load"]

        # 2. 太阳能富余：先充电池，再制氢
        if remaining_solar > 0:
            bat_available = self.bat_cap * (1 - self.bat_soc_init)
            charge_energy = min(remaining_solar, bat_available / self.bat_charge_eff)
            self.results["solar_to_battery"] = charge_energy
            remaining_solar -= charge_energy

            h2_prod_energy = min(remaining_solar, self.h2_storage_cap / self.h2_prod_eff)
            self.results["solar_to_hydrogen"] = h2_prod_energy
            remaining_solar -= h2_prod_energy

            self.results["battery_soc_final"] = self.bat_soc_init + (charge_energy * self.bat_charge_eff) / self.bat_cap
            self.results["hydrogen_storage_change"] = h2_prod_energy * self.h2_prod_eff
            self.results["energy_loss"] = 0

        # 3. 太阳能不足：先电池放电，再氢能补能
        elif remaining_load > 0:
            bat_dischargeable = self.bat_cap * (self.bat_soc_init - self.bat_soc_min)
            discharge_energy = min(remaining_load / self.bat_discharge_eff, bat_dischargeable)
            self.results["battery_to_load"] = discharge_energy * self.bat_discharge_eff
            remaining_load -= self.results["battery_to_load"]

            h2_gen_energy = min(remaining_load / self.h2_gen_eff, self.h2_storage_cap)
            self.results["hydrogen_to_load"] = h2_gen_energy * self.h2_gen_eff
            remaining_load -= self.results["hydrogen_to_load"]

            self.results["battery_soc_final"] = self.bat_soc_init - discharge_energy / self.bat_cap
            self.results["hydrogen_storage_change"] = -h2_gen_energy
            self.results["energy_loss"] = (discharge_energy * (1 - self.bat_discharge_eff)) + (h2_gen_energy * (1 - self.h2_gen_eff))
            self.results["unmet_load"] = remaining_load

        # SOC边界限制
        self.results["battery_soc_final"] = max(self.bat_soc_min, min(1.0, self.results["battery_soc_final"]))

    def print_results(self):
        """格式化输出数值结果"""
        print("="*60)
        print("📊 太阳能-氢能-电池 能量分配模型计算结果")
        print("="*60)
        print(f"☀️  太阳能分配（总发电：{self.solar:.2f}kWh）：")
        print(f"   直供负载：{self.results['solar_to_load']:.2f}kWh | 充入电池：{self.results['solar_to_battery']:.2f}kWh | 用于制氢：{self.results['solar_to_hydrogen']:.2f}kWh")
        print(f"🔋 电池分配（容量：{self.bat_cap:.2f}kWh）：")
        print(f"   放电供负载：{self.results['battery_to_load']:.2f}kWh | 初始SOC：{self.bat_soc_init:.2f} → 最终SOC：{self.results['battery_soc_final']:.2f}")
        print(f"⚡ 氢能分配（存储容量：{self.h2_storage_cap:.2f}kWh）：")
        print(f"   发电供负载：{self.results['hydrogen_to_load']:.2f}kWh | 存储变化：{self.results['hydrogen_storage_change']:.2f}kWh")
        print(f"💧 能量损耗：{self.results['energy_loss']:.2f}kWh | 🚫 未满足负载：{self.results['unmet_load']:.2f}kWh")
        print("="*60)
    
    def plot_model(self, show=True, save_path=None):
        """可视化模型：生成饼图+柱状图。show=False 时不弹窗，save_path 指定时保存图片。"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6), dpi=100)
        fig.suptitle(f'能量分配模型可视化\n负载需求：{self.load:.2f}kWh | 太阳能发电：{self.solar:.2f}kWh', fontsize=14, fontweight='bold')

        # 子图1：太阳能分配饼图
        solar_data = [self.results['solar_to_load'], self.results['solar_to_battery'], self.results['solar_to_hydrogen']]
        solar_labels = ['直供负载', '充入电池', '用于制氢']
        solar_data_filter = [v for v in solar_data if v > 0.01]
        solar_labels_filter = [solar_labels[i] for i, v in enumerate(solar_data) if v > 0.01]
        ax1.pie(solar_data_filter, labels=solar_labels_filter, autopct='%1.1f%%', 
                startangle=90, colors=['#ffd700', '#1e90ff', '#32cd32'],
                textprops={'fontsize': 10, 'color': 'white', 'fontweight': 'bold'})
        ax1.set_title('太阳能能量分配比例', fontsize=12, fontweight='bold')

        # 子图2：负载供给柱状图
        load_sources = [self.results['solar_to_load'], self.results['battery_to_load'], self.results['hydrogen_to_load']]
        load_labels = ['太阳能直供', '电池放电', '氢能发电']
        colors = ['#ffd700', '#1e90ff', '#32cd32']
        bars = ax2.bar(load_labels, load_sources, color=colors, width=0.6, edgecolor='black')
        for bar in bars:
            height = bar.get_height()
            if height > 0.01:
                ax2.text(bar.get_x() + bar.get_width()/2, height + 0.5, f'{height:.2f}kWh', 
                         ha='center', va='bottom', fontweight='bold')
        ax2.set_ylabel('供能 (kWh)', fontsize=11)
        ax2.set_title('负载供给来源分布', fontsize=12, fontweight='bold')
        ax2.grid(axis='y', alpha=0.3)

        plt.tight_layout()
        if save_path:
            plt.savefig(save_path, dpi=100, bbox_inches='tight')
        if show:
            plt.show()
        else:
            plt.close(fig)

# ---------------------- 测试参数区 ----------------------
if __name__ == "__main__":
    model = EnergyAllocationModel(
        solar_generation=100, load_demand=60, battery_capacity=50,
        battery_soc_initial=0.4, battery_charge_eff=0.95, battery_discharge_eff=0.92,
        battery_soc_min=0.2, hydrogen_prod_eff=0.75, hydrogen_gen_eff=0.8, hydrogen_storage_cap=100
    )
    model.calculate_allocation()
    model.print_results()
    model.plot_model()  # 调用可视化方法
