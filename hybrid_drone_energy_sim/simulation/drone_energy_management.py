import time
import random
import logging
from dataclasses import dataclass
from typing import Dict, Tuple, Optional, List
from enum import Enum
import matplotlib.pyplot as plt
import matplotlib.animation as animation

# ===================== 1. 配置与常量 =====================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("DroneEnergyManager")

# 电量阈值（%）
SOCL = 20    # 低电量阈值
SOCmL = 25   # 低电量回滞上限
SOCmH = 75   # 高电量回滞下限
SOCm = 80    # 高电量阈值
SOC_MIN = 5  # 电池最低保护电量
SOC_MAX = 95 # 电池最高保护电量

# 能量模块参数（W）
SOLAR_MAX_POWER = 150  # 太阳能板最大输出功率
FUEL_CELL_MAX_POWER = 500  # 燃料电池最大输出功率
FUEL_CELL_MIN_POWER = 50   # 燃料电池最低输出功率
BATTERY_CAPACITY = 2000    # 电池容量（Wh）
BATTERY_CHARGE_RATE = 0.3  # 最大充电倍率（C）
BATTERY_DISCHARGE_RATE = 0.5  # 最大放电倍率（C）

# 燃料电池温度参数（℃）
FUEL_CELL_NORMAL_TEMP = 45   # 正常工作温度
FUEL_CELL_WARN_TEMP = 55     # 高温预警温度
FUEL_CELL_SHUTDOWN_TEMP = 65 # 超温停机温度
TEMP_COEFFICIENT = 0.02      # 温度降功率系数

# 飞行模式枚举
class FlightMode(Enum):
    CRUISE = "cruise"
    HOVER = "hover"
    CLIMB = "climb"
    DESCEND = "descend"

FLIGHT_MODE_LOAD: Dict[FlightMode, float] = {
    FlightMode.CRUISE: 300,
    FlightMode.HOVER: 450,
    FlightMode.CLIMB: 480,
    FlightMode.DESCEND: 200
}

# 天气模式枚举
class WeatherMode(Enum):
    SUNNY = "sunny"
    CLOUDY = "cloudy"
    OVERCAST = "overcast"

WEATHER_IRRADIANCE: Dict[WeatherMode, Tuple[float, float]] = {
    WeatherMode.SUNNY: (0.8, 1.0),
    WeatherMode.CLOUDY: (0.4, 0.7),
    WeatherMode.OVERCAST: (0.1, 0.3)
}

# ===================== 2. 数据结构定义 =====================
@dataclass
class SensorData:
    """传感器采集的数据结构"""
    soc: float = 50.0
    flight_mode: FlightMode = FlightMode.CRUISE
    solar_irradiance: float = 0.8
    fuel_cell_temp: float = 45.0
    fuel_cell_voltage: float = 24.0
    battery_current: float = 0.0
    timestamp: float = 0.0
    weather_mode: WeatherMode = WeatherMode.SUNNY

@dataclass
class EnergyAction:
    """能量分配指令"""
    fuel_cell_power: float
    fuel_cell_status: str
    solar_mode: str
    battery_mode: str
    battery_limit: float
    alert_level: str
    alert_msg: str

# ===================== 3. 传感器模拟类 =====================
class DroneSensor:
    """无人机传感器模拟类"""
    def __init__(self, initial_soc: float = 60.0):
        self.current_soc = max(SOC_MIN, min(SOC_MAX, initial_soc))
        self.current_flight_mode = FlightMode.CRUISE
        self.current_weather = WeatherMode.SUNNY
        self.last_collect_time = time.time()
        self.fuel_cell_temp = FUEL_CELL_NORMAL_TEMP
        self.fuel_cell_temp_trend = 0.1

    def _switch_weather(self):
        """随机切换天气"""
        if random.random() < 0.05:
            self.current_weather = random.choice(list(WeatherMode))
            logger.info(f"天气切换：{self.current_weather.value}")

    def _calculate_battery_current(self, power: float, voltage: float = 24.0) -> float:
        """根据功率计算电池充放电电流"""
        return power / voltage

    def collect_data(self) -> Optional[SensorData]:
        """模拟传感器实时采集数据"""
        # 模拟传感器故障（1%概率）
        if random.random() < 0.01:
            logger.error("传感器采集故障！")
            return None

        current_time = time.time()
        time_delta = current_time - self.last_collect_time
        self.last_collect_time = current_time

        # 1. 随机切换飞行模式和天气
        if random.random() < 0.1:
            self.current_flight_mode = random.choice(list(FlightMode))
            logger.debug(f"飞行模式切换：{self.current_flight_mode.value}")
        self._switch_weather()

        # 2. 计算当前负载功率
        current_load = FLIGHT_MODE_LOAD[self.current_flight_mode]

        # 3. 计算太阳能板实际输出功率
        irradiance_min, irradiance_max = WEATHER_IRRADIANCE[self.current_weather]
        solar_irradiance = random.uniform(irradiance_min, irradiance_max)
        solar_power = SOLAR_MAX_POWER * solar_irradiance

        # 4. 模拟燃料电池温度变化
        load_ratio = current_load / FUEL_CELL_MAX_POWER
        self.fuel_cell_temp_trend = random.uniform(0.05, 0.2) * load_ratio
        fuel_cell_temp = self.fuel_cell_temp + self.fuel_cell_temp_trend * time_delta
        fuel_cell_temp = min(fuel_cell_temp, FUEL_CELL_SHUTDOWN_TEMP + 5)
        self.fuel_cell_temp = fuel_cell_temp

        # 5. 计算燃料电池实际输出功率
        fuel_cell_power = self._get_fuel_cell_power()

        # 6. 动态更新SOC
        power_balance = solar_power + fuel_cell_power - current_load
        charge_limit = BATTERY_CAPACITY * BATTERY_CHARGE_RATE
        discharge_limit = BATTERY_CAPACITY * BATTERY_DISCHARGE_RATE
        if power_balance > 0:
            power_balance = min(power_balance, charge_limit)
            if self.current_soc >= SOC_MAX:
                power_balance = 0
        else:
            power_balance = max(power_balance, -discharge_limit)
            if self.current_soc <= SOC_MIN:
                power_balance = max(power_balance, 0)

        # 计算SOC变化
        power_balance_wh = power_balance * time_delta / 3600
        soc_delta = (power_balance_wh / BATTERY_CAPACITY) * 100
        self.current_soc = max(SOC_MIN, min(SOC_MAX, self.current_soc + soc_delta))

        # 7. 计算电池电流
        battery_current = self._calculate_battery_current(power_balance)

        # 8. 组装传感器数据
        return SensorData(
            soc=round(self.current_soc, 2),
            flight_mode=self.current_flight_mode,
            solar_irradiance=round(solar_irradiance, 2),
            fuel_cell_temp=round(fuel_cell_temp, 1),
            fuel_cell_voltage=round(random.uniform(23.5, 24.5), 1),
            battery_current=round(battery_current, 2),
            timestamp=current_time,
            weather_mode=self.current_weather
        )

    def _get_fuel_cell_power(self) -> float:
        """计算燃料电池实际输出功率"""
        # 基础功率（基于SOC）
        if self.current_soc <= SOCL:
            base_power = FUEL_CELL_MAX_POWER
        elif self.current_soc >= SOCm:
            base_power = 0
        else:
            base_power = 200

        # 温度降功率
        if self.fuel_cell_temp > FUEL_CELL_WARN_TEMP:
            temp_exceed = self.fuel_cell_temp - FUEL_CELL_WARN_TEMP
            power_reduction = temp_exceed * TEMP_COEFFICIENT * base_power
            base_power = max(FUEL_CELL_MIN_POWER, base_power - power_reduction)
            logger.warning(f"燃料电池高温({self.fuel_cell_temp}℃)，功率降为{base_power:.0f}W")

        # 超温停机
        if self.fuel_cell_temp >= FUEL_CELL_SHUTDOWN_TEMP:
            logger.error(f"燃料电池超温({self.fuel_cell_temp}℃)，紧急停机！")
            return 0

        return base_power

# ===================== 4. 能量管理核心逻辑 =====================
def energy_management(sensor_data: SensorData, last_state: str) -> Tuple[str, EnergyAction]:
    """实时能量管理策略"""
    current_state = last_state
    alert_level = "normal"
    alert_msg = "运行正常"

    # 1. 状态回滞判断
    if last_state == "middle":
        if sensor_data.soc <= SOCL:
            current_state = "low"
            alert_level = "warning"
            alert_msg = "低电量预警，燃料电池满功率运行"
        elif sensor_data.soc > SOCm:
            current_state = "high"
    elif last_state == "low":
        if sensor_data.soc > SOCmL:
            current_state = "middle"
            alert_level = "normal"
            alert_msg = "电量恢复正常"
    elif last_state == "high":
        if sensor_data.soc <= SOCmH:
            current_state = "middle"

    # 2. 电池充放电限制计算
    charge_limit = BATTERY_CAPACITY * BATTERY_CHARGE_RATE
    discharge_limit = BATTERY_CAPACITY * BATTERY_DISCHARGE_RATE
    battery_limit = charge_limit if sensor_data.soc < SOC_MAX else discharge_limit

    # 3. 生成能量分配指令
    if current_state == "low":
        fuel_cell_power = FUEL_CELL_MAX_POWER
        # 温度降功率修正
        if sensor_data.fuel_cell_temp > FUEL_CELL_WARN_TEMP:
            temp_exceed = sensor_data.fuel_cell_temp - FUEL_CELL_WARN_TEMP
            power_reduction = temp_exceed * TEMP_COEFFICIENT * fuel_cell_power
            fuel_cell_power = max(FUEL_CELL_MIN_POWER, fuel_cell_power - power_reduction)
        
        fuel_cell_status = "full_load" if fuel_cell_power > 0 else "shutdown"
        solar_mode = "charge_battery"
        battery_mode = "discharge" if sensor_data.soc > SOC_MIN else "protect"
        if sensor_data.soc <= SOC_MIN:
            alert_level = "emergency"
            alert_msg = "电池最低保护电量，禁止放电！"

    elif current_state == "middle":
        fuel_cell_power = 200
        fuel_cell_status = "optimized"
        solar_mode = "direct_supply"
        battery_mode = "float"

    elif current_state == "high":
        fuel_cell_power = 0
        fuel_cell_status = "idle"
        solar_mode = "charge_battery" if sensor_data.soc < SOC_MAX else "direct_supply"
        battery_mode = "supply" if sensor_data.soc > SOC_MIN else "protect"

    else:
        fuel_cell_power = FUEL_CELL_MIN_POWER
        fuel_cell_status = "safe_mode"
        solar_mode = "direct_supply"
        battery_mode = "protect"
        alert_level = "error"
        alert_msg = "未知能量状态，进入安全模式"

    # 4. 燃料电池超温特殊处理
    if sensor_data.fuel_cell_temp >= FUEL_CELL_SHUTDOWN_TEMP:
        fuel_cell_power = 0
        fuel_cell_status = "shutdown"
        alert_level = "emergency"
        alert_msg = f"燃料电池超温({sensor_data.fuel_cell_temp}℃)，紧急停机！"

    # 组装指令
    energy_action = EnergyAction(
        fuel_cell_power=round(fuel_cell_power, 1),
        fuel_cell_status=fuel_cell_status,
        solar_mode=solar_mode,
        battery_mode=battery_mode,
        battery_limit=round(battery_limit, 1),
        alert_level=alert_level,
        alert_msg=alert_msg
    )

    return current_state, energy_action

# ===================== 5. 可视化+飞行控制器 =====================
class DroneFlightControllerWithVisualization:
    def __init__(self, initial_soc: float = 60.0):
        # 基础参数初始化
        self.sensor = DroneSensor(initial_soc=initial_soc)
        self.last_energy_state = "middle"
        self.running = False
        self.flight_start_time = 0.0
        
        # 可视化数据缓存
        self.time_data: List[float] = []          # 时间轴
        self.soc_data: List[float] = []           # SOC数据
        self.temp_data: List[float] = []          # 燃料电池温度
        self.fc_power_data: List[float] = []      # 燃料电池功率
        self.battery_current_data: List[float] = [] # 电池电流
        
        # 初始化matplotlib可视化
        plt.ion()  # 开启交互模式
        # 修复：子图对象绑定到实例
        self.fig, ((self.ax1, self.ax2), (self.ax3, self.ax4)) = plt.subplots(2, 2, figsize=(12, 8))
        self.fig.suptitle('光氢复合无人机能量管理实时监控', fontsize=14, fontweight='bold')
        
        # 设置子图标题和标签
        # 子图1：SOC变化
        self.ax1.set_title('电池SOC (%)')
        self.ax1.set_xlabel('飞行时间 (s)')
        self.ax1.set_ylabel('SOC (%)')
        self.ax1.set_ylim(SOC_MIN - 5, SOC_MAX + 5)
        self.ax1.grid(True, alpha=0.3)
        self.line_soc, = self.ax1.plot([], [], 'b-', linewidth=2, label='SOC')
        self.ax1.axhline(y=SOCL, color='r', linestyle='--', alpha=0.5, label='低电量阈值(20%)')
        self.ax1.axhline(y=SOCm, color='g', linestyle='--', alpha=0.5, label='高电量阈值(80%)')
        self.ax1.legend()
        
        # 子图2：燃料电池温度
        self.ax2.set_title('燃料电池温度 (℃)')
        self.ax2.set_xlabel('飞行时间 (s)')
        self.ax2.set_ylabel('温度 (℃)')
        self.ax2.set_ylim(40, 70)
        self.ax2.grid(True, alpha=0.3)
        self.line_temp, = self.ax2.plot([], [], 'r-', linewidth=2, label='温度')
        self.ax2.axhline(y=FUEL_CELL_WARN_TEMP, color='orange', linestyle='--', alpha=0.5, label='预警温度(55℃)')
        self.ax2.axhline(y=FUEL_CELL_SHUTDOWN_TEMP, color='red', linestyle='--', alpha=0.5, label='停机温度(65℃)')
        self.ax2.legend()
        
        # 子图3：燃料电池功率
        self.ax3.set_title('燃料电池功率 (W)')
        self.ax3.set_xlabel('飞行时间 (s)')
        self.ax3.set_ylabel('功率 (W)')
        self.ax3.set_ylim(-10, FUEL_CELL_MAX_POWER + 50)
        self.ax3.grid(True, alpha=0.3)
        self.line_fc_power, = self.ax3.plot([], [], 'g-', linewidth=2, label='输出功率')
        self.ax3.legend()
        
        # 子图4：电池电流
        self.ax4.set_title('电池充放电电流 (A)')
        self.ax4.set_xlabel('飞行时间 (s)')
        self.ax4.set_ylabel('电流 (A)')
        self.ax4.set_ylim(-50, 30)  # 负为放电，正为充电
        self.ax4.grid(True, alpha=0.3)
        self.line_battery_current, = self.ax4.plot([], [], 'purple', linewidth=2, label='电流')
        self.ax4.axhline(y=0, color='black', linestyle='-', alpha=0.5)
        self.ax4.legend()

    def _update_visualization(self, elapsed_time: float, sensor_data: SensorData, action: EnergyAction):
        """更新实时可视化图表"""
        # 添加数据到缓存
        self.time_data.append(elapsed_time)
        self.soc_data.append(sensor_data.soc)
        self.temp_data.append(sensor_data.fuel_cell_temp)
        self.fc_power_data.append(action.fuel_cell_power)
        self.battery_current_data.append(sensor_data.battery_current)
        
        # 限制数据长度，避免图表卡顿（只保留最近60秒数据）
        max_points = 120  # 0.5秒采集一次，60秒共120个点
        if len(self.time_data) > max_points:
            self.time_data = self.time_data[-max_points:]
            self.soc_data = self.soc_data[-max_points:]
            self.temp_data = self.temp_data[-max_points:]
            self.fc_power_data = self.fc_power_data[-max_points:]
            self.battery_current_data = self.battery_current_data[-max_points:]
        
        # 更新各子图数据
        self.line_soc.set_data(self.time_data, self.soc_data)
        self.line_temp.set_data(self.time_data, self.temp_data)
        self.line_fc_power.set_data(self.time_data, self.fc_power_data)
        self.line_battery_current.set_data(self.time_data, self.battery_current_data)
        
        # 自动调整x轴范围
        for ax in [self.ax1, self.ax2, self.ax3, self.ax4]:
            ax.set_xlim(max(0, elapsed_time - 30), elapsed_time + 2)
            ax.relim()
            ax.autoscale_view()
        
        # 刷新图表
        self.fig.canvas.draw()
        self.fig.canvas.flush_events()

    def _print_status(self, elapsed_time: float, sensor_data: SensorData, action: EnergyAction):
        """格式化输出控制台状态"""
        status_color = {
            "normal": "\033[32m",
            "warning": "\033[33m",
            "error": "\033[31m",
            "emergency": "\033[41m"
        }
        reset_color = "\033[0m"

        print(f"\n{'='*80}")
        print(f"【无人机实时状态】 飞行时长：{elapsed_time:5.1f}s")
        print(f"天气：{sensor_data.weather_mode.value:10s} | 飞行模式：{sensor_data.flight_mode.value:10s}")
        print(f"SOC：{sensor_data.soc:6.2f}% | 燃料电池温度：{sensor_data.fuel_cell_temp:5.1f}℃")
        print(f"太阳能辐照度：{sensor_data.solar_irradiance:5.2f} | 电池电流：{sensor_data.battery_current:6.2f}A")
        print(f"{'='*80}")
        print(f"【能量管理指令】")
        print(f"燃料电池：{action.fuel_cell_power:6.1f}W ({action.fuel_cell_status})")
        print(f"太阳能板：{action.solar_mode:15s} | 电池模式：{action.battery_mode:10s}")
        print(f"电池功率限制：{action.battery_limit:6.1f}W")
        print(f"【告警信息】 {status_color[action.alert_level]}{action.alert_level.upper():10s} | {action.alert_msg}{reset_color}")
        print(f"{'='*80}")

    def start_flight(self, duration: int = 30, show_plot: bool = True):
        """启动无人机飞行+实时可视化。show_plot=False 时不弹窗、不长时间停留。"""
        self.running = True
        self.flight_start_time = time.time()
        logger.info("光氢复合无人机能量管理系统启动（带实时可视化）")

        while self.running:
            # 1. 采集传感器数据
            sensor_data = self.sensor.collect_data()
            if sensor_data is None:
                time.sleep(0.5)
                continue

            # 2. 执行能量管理策略
            self.last_energy_state, energy_action = energy_management(
                sensor_data, self.last_energy_state
            )

            # 3. 计算飞行时长
            elapsed_time = time.time() - self.flight_start_time

            # 4. 输出控制台状态（show_plot 为 False 时静默）
            if show_plot:
                self._print_status(elapsed_time, sensor_data, energy_action)

            # 5. 更新可视化图表
            self._update_visualization(elapsed_time, sensor_data, energy_action)

            # 6. 控制运行时长
            if elapsed_time >= duration:
                self.running = False
            time.sleep(0.5)

        # 飞行结束后保持图表或直接关闭
        logger.info("无人机飞行模拟结束" + ("，图表将保持10秒" if show_plot else ""))
        if show_plot:
            time.sleep(10)
        plt.close(self.fig)

# ===================== 6. 主程序入口 =====================
if __name__ == "__main__":
    try:
        # 初始化带可视化的控制器
        drone = DroneFlightControllerWithVisualization()
        # 启动飞行（模拟30秒）
        drone.start_flight(duration=30)
    except KeyboardInterrupt:
        logger.info("用户中断，无人机紧急返航")
        plt.close('all')
    except Exception as e:
        logger.error(f"系统异常：{str(e)}", exc_info=True)
        plt.close('all')
    finally:
        print("\n=== 飞行模拟结束 ===")
