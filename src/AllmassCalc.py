import yaml
from math import exp
import matplotlib.pyplot as plt

# 加载配置文件
with open('config/user_params.yaml', 'r', encoding='utf-8') as f:
    config_params = yaml.safe_load(f)

with open('config/user_FlightProfile.yaml', 'r', encoding='utf-8') as f:
    config_flight_profile = yaml.safe_load(f)

def convert_to_float(value):
    """安全地将值转换为浮点数"""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            # 处理科学计数法字符串，如 "3.493e4"
            return float(value)
        except ValueError:
            return None
    return None

def CruseRate(R, V, C=None, LiftDrag_Ratio=None):
    """
    计算巡航燃油消耗率
    参数：
        R: 巡航里程 (km)
        V: 速度 (km/h)
        C: 燃油消耗系数 (s-1)
        LiftDrag_Ratio: 升阻比
    """
    # 从扁平化的 YAML 中读取参数
    if C is None:
        C = convert_to_float(config_params.get('C'))
    if LiftDrag_Ratio is None:
        LiftDrag_Ratio = convert_to_float(config_params.get('LiftDrag_Ratio'))
    
    # 确保参数是数字类型
    if C is None or LiftDrag_Ratio is None:
        raise ValueError("C 或 LiftDrag_Ratio 无效")
    
    V = V / 3.6  # 转换为 m/s
    R = R * 1000  # 转换为 m
    
    return exp(-(R * C) / (V * LiftDrag_Ratio))

def CircleRate(E, C=None, LiftDrag_Ratio=None):   
    """
    计算盘旋燃油消耗率
    参数：
        E: 盘旋时间 (min)
        C: 燃油消耗系数 (s-1)
        LiftDrag_Ratio: 升阻比
    """
    # 从扁平化的 YAML 中读取参数
    if C is None:
        C = convert_to_float(config_params.get('C'))
    if LiftDrag_Ratio is None:
        LiftDrag_Ratio = convert_to_float(config_params.get('LiftDrag_Ratio'))
    
    # 确保参数是数字类型
    if C is None or LiftDrag_Ratio is None:
        raise ValueError("C 或 LiftDrag_Ratio 无效")
    
    E = E * 60  # 转换为秒
    return exp(-(E * C) / (LiftDrag_Ratio))

def HoverRate(E, k=None):
    """
    计算悬停燃油消耗率
    参数：
        E: 悬停时间 (min)
        k: 悬停系数 (s)
    """
    # 从扁平化的 YAML 中读取参数
    if k is None:
        k = convert_to_float(config_params.get('k'))
    
    # 确保参数是数字类型
    if k is None:
        raise ValueError("k 值无效")
    
    E = E * 60  # 转换为秒
    return exp(-E / k)

def allfuelrate():
    """
    计算总燃油消耗率
    """
    total_profile = config_flight_profile.get('flight_profile', [])
    total_rate = 1.0
    for phase in total_profile:
        phase_type = phase.get('type')
        
        if phase_type == 'climb':
            rate = convert_to_float(phase.get('fuelrate'))
            total_rate *= rate
        elif phase_type == 'cruise':
            distance = convert_to_float(phase.get('distance'))
            speed = convert_to_float(phase.get('speed'))
            if distance and speed:
                rate = CruseRate(R=distance, V=speed)
                total_rate *= rate
        elif phase_type == 'hover':
            rate = HoverRate(E=convert_to_float(phase.get('duration')))
            total_rate *= rate
        elif phase_type == 'circle':
            rate = CircleRate(E=convert_to_float(phase.get('duration')))
            total_rate *= rate
        elif phase_type == 'descent':
            rate = convert_to_float(phase.get('fuelrate'))
            total_rate *= rate
    fuel_rate = 1.06 * (1-total_rate)           #考虑6%的死油
    return fuel_rate    

def EmptyMass():
    """
    计算最大起飞重量
    """
    fuel_rate = allfuelrate()
    # 迭代参数
    W_0=20
    tol=1e-3
    max_iter=30
    A=convert_to_float(config_params.get('A'))
    c=convert_to_float(config_params.get('c'))
    k_vs=convert_to_float(config_params.get('k_vs'))
    crew_mass=convert_to_float(config_params.get('crewmass'))
    payload_mass=convert_to_float(config_params.get('payloadmass'))
    # 迭代计算空重量
    for i in range(max_iter):
        W_new = (crew_mass + payload_mass) / (1-fuel_rate-A * k_vs * W_0**c)
        if abs(W_new - W_0) < tol:
            break
        W_0 = W_new
    return W_0      

def PaintPieChart():
    """
    绘制饼图，展示不同重量的占比
    """
    empty_mass = EmptyMass()
    crew_mass = convert_to_float(config_params.get('crewmass'))
    payload_mass = convert_to_float(config_params.get('payloadmass'))
    
    total_mass = empty_mass + crew_mass + payload_mass
    fuel_mass = total_mass * allfuelrate()
    structure_mass = empty_mass - fuel_mass
    
    # 准备数据：名称、数值、占比
    data = [
        {'name': 'fuel', 'mass': fuel_mass},
        {'name': 'crew', 'mass': crew_mass},
        {'name': 'payload', 'mass': payload_mass},
        {'name': 'structure', 'mass': structure_mass}
    ]
    
    # 过滤掉质量为0的项
    filtered_data = [item for item in data if item['mass'] > 0]
    
    # 如果没有数据，直接返回
    if not filtered_data:
        print("没有有效数据可以绘制饼图")
        return
    
    # 提取过滤后的名称和数值
    labels = [item['name'] for item in filtered_data]
    masses = [item['mass'] for item in filtered_data]
    ratios = [mass / total_mass for mass in masses]
    
    # 创建自定义的 autopct 函数，显示质量和百分比
    def make_autopct(masses, total):
        def autopct(pct):
            # 计算对应的质量
            for mass, ratio in zip(masses, ratios):
                if abs(pct/100 - ratio) < 0.001:  # 找到对应的质量
                    return f'{pct:.1f}%\n({mass:.2f} kg)'
            return f'{pct:.1f}%'
        return autopct
    
    # 绘制饼图
    plt.pie(ratios, 
            labels=labels, 
            autopct=make_autopct(masses, total_mass),
            textprops={'fontsize': 10})
    
    # 在图表上显示总质量
    plt.title(f'Different quality proportions\nTotal Mass: {total_mass:.2f} kg', 
              fontsize=12)
    
    # 确保饼图是圆形
    plt.axis('equal')
    
    plt.show()
# 示例使用
if __name__ == "__main__":
    PaintPieChart()

