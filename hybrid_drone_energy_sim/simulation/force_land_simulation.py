import time
import random
import matplotlib.pyplot as plt

# ===================== 显示屏模拟模块 =====================
class DisplayScreen:
    """模拟飞行器显示屏，负责迫降程序的显示与交互"""
    def __init__(self):
        self.is_force_land_active = False  # 迫降程序是否激活
        self.screen_content = {
            "title": "正常飞行状态",
            "trigger_reason": "",
            "current_step": "",
            "key_status": {}  # 关键状态（高度/SOC/迎角等）
        }
    
    def activate_force_land_program(self, trigger_reasons):
        """激活显示屏迫降程序，显示启动界面"""
        self.is_force_land_active = True
        self.screen_content["title"] = "⚠️ 紧急迫降程序已启动 ⚠️"
        self.screen_content["trigger_reason"] = " | ".join(trigger_reasons)
        self.screen_content["current_step"] = "步骤1：启动应急供电，切换至锂电池"
        self.refresh_screen()
        if not _silent_mode:
            print("\n" + "="*50 + "【显示屏输出】" + "="*50 + "\n")
    
    def update_force_land_step(self, step, key_status):
        """更新显示屏迫降步骤和关键状态"""
        if not self.is_force_land_active:
            return
        self.screen_content["current_step"] = step
        self.screen_content["key_status"] = key_status
        self.refresh_screen()
    
    def refresh_screen(self):
        """刷新显示屏内容（修复f-string语法错误）"""
        if _silent_mode:
            return
        screen_output = f"""
┌─────────────────────────────────────────────────────┐
│ {self.screen_content['title']:<50} │
├─────────────────────────────────────────────────────┤
│ 触发原因：{self.screen_content['trigger_reason']:<38} │
├─────────────────────────────────────────────────────┤
│ 当前步骤：{self.screen_content['current_step']:<38} │
├─────────────────────────────────────────────────────┤
│ 关键状态：                                          │
"""
        # 填充关键状态（修复核心语法错误：补全f-string的双引号）
        for k, v in self.screen_content["key_status"].items():
            screen_output += f"│ {k}: {v:<45} │\n"
        screen_output += "└─────────────────────────────────────────────────────┘"
        print(screen_output)
    
    def shutdown_screen(self):
        """应急关机后，显示屏仅保留监控电路信息"""
        self.screen_content["title"] = "🛑 系统已关机，仅保留1W监控电路"
        self.screen_content["current_step"] = "步骤终：迫降完成，等待人工接管"
        self.screen_content["key_status"] = {"剩余电量": f"{aircraft_status['battery_soc']:.1f}%", "监控功率": "1W"}
        self.refresh_screen()

# 初始化显示屏（模拟硬件屏）
display = DisplayScreen()
# 静默模式（参数扫描时不打印）
_silent_mode = False

# ===================== 飞行器状态初始化 =====================
aircraft_status = {
    # 基础飞行状态
    "position": (116.40, 39.90),  # 经纬度
    "altitude": 100,              # 高度（米）
    "horizontal_speed": 30,       # 水平速度（米/秒）
    "vertical_speed": 0,          # 垂直速度（米/秒，负为下降）
    "wing_angle": -1,             # 初始迎角<0，触发报警（测试用）
    "is_stable": True,
    # 能量管理参数
    "battery_soc": 18,            # 初始SOC<20%，触发低电量
    "battery_dod": 82,
    "soc_levels": {"SOCL": 20, "SOCML": 25, "SOCMH": 75, "SOCM": 80},
    # 氢燃料系统
    "h2_tank_pressure": 1.2,
    "p_warning": 0.8,
    "h2_power_supply": True,
    # 光湿发电
    "ps_current": 45,
    "ps_low": 30,
    "ps_available": True,
    # 功率控制
    "engine_power": 80,
    "power_distribution": {"engine": 70, "flight_control": 15, "non_core": 15},
    "emergency_shutdown": False,
    "monitor_power_reserved": 1
}

# ===================== 核心逻辑函数 =====================
# 1. 触发条件判断
def check_trigger_conditions(status):
    """检查所有触发条件（能量+迎角），返回触发原因列表"""
    trigger_reasons = []
    # 能量触发条件
    if status["battery_soc"] < status["soc_levels"]["SOCL"]:
        trigger_reasons.append(f"SOC={status['battery_soc']}%<20%")
    if status["h2_tank_pressure"] <= status["p_warning"]:
        trigger_reasons.append(f"氢压={status['h2_tank_pressure']}MPa≤0.8MPa")
    if status["ps_current"] < status["ps_low"] and status["ps_available"]:
        trigger_reasons.append(f"光湿功率={status['ps_current']}W<30W")
    # 迎角触发条件（迎角<0）
    if status["wing_angle"] < 0:
        trigger_reasons.append(f"迎角={status['wing_angle']}°<0°")
    return trigger_reasons

# 2. 能源切换（同步更新显示屏）
def switch_energy_source(status):
    """切换能源并更新显示屏状态"""
    if status["h2_power_supply"]:
        status["h2_power_supply"] = False
        status["power_distribution"]["non_core"] = 5
        status["power_distribution"]["flight_control"] = 20
        # 更新显示屏步骤
        display.update_force_land_step(
            step="步骤2：关闭氢燃料，切换至锂电池供电",
            key_status={
                "供电模式": "锂电池",
                "功率分配": f"发动机{status['power_distribution']['engine']}% | 飞控{status['power_distribution']['flight_control']}%",
                "剩余SOC": f"{status['battery_soc']:.1f}%"
            }
        )
    # SOC消耗
    if not status["h2_power_supply"] and status["battery_soc"] > 0:
        status["battery_soc"] -= 0.5
        status["battery_dod"] = 100 - status["battery_soc"]

# 3. 迎角修正（同步更新显示屏）
def correct_wing_angle(status):
    """修正迎角并更新显示屏"""
    if status["wing_angle"] < 0:
        status["wing_angle"] = min(0, status["wing_angle"] + 1)
        display.update_force_land_step(
            step="步骤3：迎角异常，紧急减速+修正迎角",
            key_status={
                "迎角": f"{status['wing_angle']}°（目标≥0°）",
                "水平速度": f"{status['horizontal_speed']}m/s",
                "高度": f"{status['altitude']:.1f}m"
            }
        )
    # 减速
    if status["horizontal_speed"] > 20:
        status["horizontal_speed"] = max(10, status["horizontal_speed"] - 5)

# 4. 应急关机（同步更新显示屏）
def emergency_shutdown_system(status):
    """执行应急关机并更新显示屏"""
    if not status["emergency_shutdown"] and (status["battery_soc"] < 3 or status["altitude"] <= 0):
        status["emergency_shutdown"] = True
        status["engine_power"] = 0
        status["power_distribution"] = {"engine": 0, "flight_control": 0, "non_core": 0}
        if not _silent_mode:
            display.shutdown_screen()
        return True
    return False

# ===================== 图像绘制函数（完整恢复） =====================
def plot_force_land_data(time_list, height_list, wing_angle_list, soc_list, power_source_list):
    """绘制高度、迎角、SOC、能源模式的四维度曲线"""
    fig, (ax1, ax2, ax3, ax4) = plt.subplots(4, 1, figsize=(14, 12), sharex=True)
    
    # 子图1：高度变化（含阶段标注）
    ax1.plot(time_list, height_list, color='#d62728', linewidth=2.5, marker='.', markersize=5)
    ax1.axvline(x=10, color='#2ca02c', linestyle='--', alpha=0.7, label='稳定下降阶段（10秒）')
    ax1.axhline(y=10, color='#ff7f0e', linestyle='--', alpha=0.7, label='软着陆阶段（10米）')
    ax1.set_ylabel("高度（米）", fontsize=11)
    ax1.set_title("固定翼迫降过程 - 高度变化", fontsize=12, fontweight='bold')
    ax1.legend(loc='upper right', fontsize=9)
    ax1.grid(True, linestyle='--', alpha=0.6)
    
    # 子图2：机翼仰角变化（含0°安全线）
    ax2.plot(time_list, wing_angle_list, color='#1f77b4', linewidth=2.5, marker='.', markersize=5)
    ax2.axhline(y=0, color='#ff4444', linestyle='-', alpha=0.8, label='迎角安全阈值（0°）')
    ax2.fill_between(time_list, -5, 0, color='#ffeeee', alpha=0.3, label='迎角异常区域（<0°）')
    ax2.set_ylabel("机翼仰角（°）", fontsize=11)
    ax2.set_title("固定翼迫降过程 - 机翼仰角变化", fontsize=12, fontweight='bold')
    ax2.legend(loc='upper right', fontsize=9)
    ax2.grid(True, linestyle='--', alpha=0.6)
    
    # 子图3：锂电池SOC变化（含SOCL阈值线）
    ax3.plot(time_list, soc_list, color='#2ecc71', linewidth=2.5, marker='.', markersize=5)
    ax3.axhline(y=20, color='#f39c12', linestyle='--', alpha=0.8, label='SOCL低电量阈值（20%）')
    ax3.fill_between(time_list, 0, 20, color='#fef4e9', alpha=0.3, label='低电量区域（<20%）')
    ax3.set_ylabel("锂电池SOC（%）", fontsize=11)
    ax3.set_title("固定翼迫降过程 - 锂电池SOC变化", fontsize=12, fontweight='bold')
    ax3.legend(loc='upper right', fontsize=9)
    ax3.grid(True, linestyle='--', alpha=0.6)
    
    # 子图4：能源供应模式变化（离散值标注）
    power_source_code = [1 if p == "氢燃料" else 0 for p in power_source_list]  # 氢燃料=1，锂电池=0
    ax4.step(time_list, power_source_code, color='#9b59b6', linewidth=2.5, where='mid')
    ax4.set_yticks([0, 1])
    ax4.set_yticklabels(["锂电池供电", "氢燃料供电"])
    ax4.set_xlabel("时间（秒）", fontsize=11)
    ax4.set_ylabel("能源供应模式", fontsize=11)
    ax4.set_title("固定翼迫降过程 - 能源供应模式切换", fontsize=12, fontweight='bold')
    ax4.grid(True, linestyle='--', alpha=0.6)
    
    plt.tight_layout()
    plt.show()  # 强制显示图像

# ===================== 主程序（显示屏+图像双输出） =====================
def run_force_land_procedure(initial_status=None, silent=False):
    """
    执行迫降逻辑。供统一入口或参数扫描调用。
    initial_status: 覆盖 aircraft_status 的键（如 battery_soc, altitude 等），不传则用默认。
    silent: True 时不打印、不弹窗，仅返回数据。
    返回: (trigger_reasons, time_records, height_records, wing_angle_records, soc_records, power_source_records, final_soc, final_altitude)
    """
    global _silent_mode
    _silent_mode = silent
    if initial_status:
        for k, v in initial_status.items():
            aircraft_status[k] = v
        aircraft_status["emergency_shutdown"] = False
        aircraft_status["battery_dod"] = 100 - aircraft_status["battery_soc"]

    time_records = []
    height_records = []
    wing_angle_records = []
    soc_records = []
    power_source_records = []

    trigger_reasons = check_trigger_conditions(aircraft_status)
    if not trigger_reasons:
        if not silent:
            print("✅ 无触发条件，显示屏显示正常飞行状态")
            display.refresh_screen()
        return ([], [], [], [], [], [], aircraft_status["battery_soc"], aircraft_status["altitude"])

    if not silent:
        print("\n🚨 检测到触发条件，立即启动显示屏迫降程序！")
        display.activate_force_land_program(trigger_reasons)
        time.sleep(2)

    start_time = time.time()
    while not aircraft_status["emergency_shutdown"]:
        current_time = round(time.time() - start_time, 1)
        switch_energy_source(aircraft_status)
        if not silent:
            time.sleep(1)
        correct_wing_angle(aircraft_status)
        if not silent:
            time.sleep(1)
        aircraft_status["vertical_speed"] = -2.0
        aircraft_status["altitude"] = max(0, aircraft_status["altitude"] + aircraft_status["vertical_speed"] + random.uniform(-0.2, 0.2))

        time_records.append(current_time)
        height_records.append(aircraft_status["altitude"])
        wing_angle_records.append(aircraft_status["wing_angle"])
        soc_records.append(aircraft_status["battery_soc"])
        power_source_records.append("氢燃料" if aircraft_status["h2_power_supply"] else "锂电池")

        if not silent:
            display.update_force_land_step(
                step="步骤4：稳定下降，高度逐步降低",
                key_status={
                    "当前高度": f"{aircraft_status['altitude']:.1f}m",
                    "垂直速度": f"{aircraft_status['vertical_speed']}m/s",
                    "剩余SOC": f"{aircraft_status['battery_soc']:.1f}%"
                }
            )
            time.sleep(1)
        if emergency_shutdown_system(aircraft_status):
            break

    final_soc = aircraft_status["battery_soc"]
    final_altitude = aircraft_status["altitude"]

    if not silent:
        print("\n" + "="*50 + "【迫降完成 - 生成数据图像】" + "="*50 + "\n")
        if time_records:
            plot_force_land_data(time_records, height_records, wing_angle_records, soc_records, power_source_records)
        print("✅ 显示屏迫降程序执行完成 + 数据图像生成完毕！")
    if silent:
        globals()["_silent_mode"] = False
    return (trigger_reasons, time_records, height_records, wing_angle_records, soc_records, power_source_records, final_soc, final_altitude)


def force_land_main_with_display_and_plot(initial_status=None):
    """主程序：条件满足→触发显示屏迫降程序+最终绘制数据图像。initial_status 可覆盖飞行器初始状态。"""
    run_force_land_procedure(initial_status=initial_status, silent=False)

# 启动主程序
if __name__ == "__main__":
    force_land_main_with_display_and_plot()
