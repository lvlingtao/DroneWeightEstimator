import yaml
import tkinter as tk
from tkinter import messagebox, ttk
from pathlib import Path

# ---------- 配置 ----------
DEFAULT_YAML = "config/default_FlightProfile.yaml"
OUTPUT_YAML = "config/user_FlightProfile.yaml"

# 飞行阶段类型选项（中文显示，英文存储）
PHASE_TYPES = [
    ("爬升", "climb"),
    ("巡航", "cruise"),
    ("悬停", "hover"),
    ("盘旋", "circle"),
    ("降落", "descent")
]

# 中文到英文的映射
PHASE_TYPE_MAP = {cn: en for cn, en in PHASE_TYPES}
PHASE_TYPE_REVERSE_MAP = {en: cn for cn, en in PHASE_TYPES}

# 不同阶段类型的参数配置
PHASE_PARAMS = {
    "climb": [
        {"key": "duration", "label": "持续时间", "unit": "min", "default": 0},
        {"key": "fuelrate", "label": "燃油消耗率", "unit": "", "default": 0.97}
    ],
    "cruise": [
        {"key": "distance", "label": "距离", "unit": "km", "default": 0},
        {"key": "speed", "label": "速度", "unit": "km/h", "default": 0}
    ],
    "hover": [
        {"key": "duration", "label": "持续时间", "unit": "min", "default": 0}
    ],
    "circle": [
        {"key": "duration", "label": "持续时间", "unit": "min", "default": 0}
    ],
    "descent": [
        {"key": "duration", "label": "持续时间", "unit": "min", "default": 0},
        {"key": "fuelrate", "label": "燃油消耗率", "unit": "", "default": 0.995}
    ]
}

# ---------- 辅助函数 ----------
def load_default_profile(yaml_path):
    """加载默认飞行剖面"""
    with open(yaml_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

def save_profile_to_yaml(profile, yaml_path):
    """保存飞行剖面到 YAML 文件"""
    Path(yaml_path).parent.mkdir(parents=True, exist_ok=True)
    with open(yaml_path, 'w', encoding='utf-8') as f:
        yaml.dump(profile, f, allow_unicode=True, sort_keys=False)

def create_default_profile():
    """创建默认飞行剖面"""
    return {
        "units": {
            "altitude": "m",
            "distance": "km",
            "duration": "min",
            "speed": "km/h"
        },
        "flight_profile": [
            {"phase": 0, "name": "暖机及起飞", "type": "climb", "duration": 10, "fuelrate": 0.97},
            {"phase": 1, "name": "巡航", "type": "cruise", "distance": 75, "speed": 85},
            {"phase": 2, "name": "悬停检查", "type": "hover", "duration": 30},
            {"phase": 3, "name": "返程", "type": "cruise", "distance": 75, "speed": 85},
            {"phase": 4, "name": "盘旋", "type": "circle", "duration": 90},
            {"phase": 5, "name": "降落", "type": "descent", "duration": 10, "fuelrate": 0.995}
        ]
    }

# ---------- 飞行阶段编辑行 ----------
class PhaseRow:
    """单个飞行阶段的编辑行"""
    def __init__(self, parent, phase_data, row_num, on_delete_callback, is_last=False):
        self.parent = parent
        self.phase_data = phase_data.copy()
        self.row_num = row_num
        self.on_delete_callback = on_delete_callback
        self.is_last = is_last  # 是否为最后一个阶段（降落）
        self.param_entries = {}  # 存储参数输入框
        
        self.create_widgets()
        self.update_params_visibility()
    
    def create_widgets(self):
        """创建该行的控件"""
        # 阶段编号标签
        self.phase_label = tk.Label(self.parent, text=f"阶段 {self.phase_data['phase']}:", width=8, anchor="e")
        self.phase_label.grid(row=self.row_num, column=0, padx=5, pady=2, sticky="w")
        
        # 阶段名称输入框
        self.name_entry = tk.Entry(self.parent, width=15)
        self.name_entry.insert(0, self.phase_data.get("name", ""))
        self.name_entry.grid(row=self.row_num, column=1, padx=5, pady=2, sticky="w")
        
        # 阶段类型下拉选择（中文显示）
        current_type = self.phase_data.get("type", "cruise")
        current_type_cn = PHASE_TYPE_REVERSE_MAP.get(current_type, "巡航")
        self.type_var = tk.StringVar(value=current_type_cn)
        self.type_combo = ttk.Combobox(self.parent, textvariable=self.type_var, 
                                        values=[cn for cn, en in PHASE_TYPES], 
                                        width=8, state="readonly")
        self.type_combo.grid(row=self.row_num, column=2, padx=5, pady=2, sticky="w")
        self.type_combo.bind("<<ComboboxSelected>>", lambda e: self.update_params_visibility())
        
        # 如果是最后一个阶段且类型不是降落，强制设为降落
        if self.is_last:
            current_type_cn = PHASE_TYPE_REVERSE_MAP.get("descent", "降落")
            self.type_var.set(current_type_cn)
            self.type_combo.config(state="disabled")  # 最后一个阶段不能修改类型
        
        # 参数框架（动态显示）
        self.params_frame = tk.Frame(self.parent)
        self.params_frame.grid(row=self.row_num, column=3, padx=5, pady=2, sticky="w")
        
        # 删除按钮（最后一个阶段不能删除）
        if not self.is_last:
            self.delete_btn = tk.Button(self.parent, text="删除", command=self.delete, fg="red", width=6)
            self.delete_btn.grid(row=self.row_num, column=4, padx=5, pady=2, sticky="w")
    
    def update_params_visibility(self):
        """根据阶段类型更新参数输入框的显示"""
        # 清空原有的参数控件
        for widget in self.params_frame.winfo_children():
            widget.destroy()
        self.param_entries.clear()
        
        # 获取实际类型（如果是最后一个阶段，强制为降落）
        if self.is_last:
            phase_type = "descent"
        else:
            phase_type_cn = self.type_var.get()
            phase_type = PHASE_TYPE_MAP.get(phase_type_cn, "cruise")
        
        params_config = PHASE_PARAMS.get(phase_type, [])
        
        # 创建参数输入框
        for i, param in enumerate(params_config):
            key = param["key"]
            label_text = f"{param['label']}:"
            
            tk.Label(self.params_frame, text=label_text).grid(row=0, column=i*3, padx=(0, 5))
            
            entry = tk.Entry(self.params_frame, width=10)
            entry.grid(row=0, column=i*3+1, padx=(0, 5))
            
            # 填入默认值
            if key in self.phase_data and self.phase_data[key] is not None:
                entry.insert(0, str(self.phase_data[key]))
            elif "default" in param:
                entry.insert(0, str(param["default"]))
            
            # 添加单位标签
            if param["unit"]:
                tk.Label(self.params_frame, text=param["unit"]).grid(row=0, column=i*3+2, padx=(0, 10))
            
            self.param_entries[key] = entry
    
    def get_data(self):
        """获取该行的数据"""
        # 获取实际类型
        if self.is_last:
            phase_type = "descent"
        else:
            phase_type_cn = self.type_var.get()
            phase_type = PHASE_TYPE_MAP.get(phase_type_cn, "cruise")
        
        # 基础数据
        data = {
            "phase": self.phase_data["phase"],
            "name": self.name_entry.get().strip(),
            "type": phase_type
        }
        
        # 添加参数数据
        params_config = PHASE_PARAMS.get(phase_type, [])
        for param in params_config:
            key = param["key"]
            if key in self.param_entries:
                value_str = self.param_entries[key].get().strip()
                if value_str:
                    try:
                        # 尝试转换为数字
                        if '.' in value_str:
                            data[key] = float(value_str)
                        else:
                            data[key] = int(value_str)
                    except ValueError:
                        data[key] = value_str
                else:
                    # 如果用户清空了，使用默认值
                    data[key] = param.get("default")
        
        return data
    
    def delete(self):
        """删除该行"""
        self.on_delete_callback(self.row_num)
    
    def destroy(self):
        """销毁所有控件"""
        self.phase_label.destroy()
        self.name_entry.destroy()
        self.type_combo.destroy()
        self.params_frame.destroy()
        if hasattr(self, 'delete_btn'):
            self.delete_btn.destroy()

# ---------- 主窗口类 ----------
class FlightProfileEditor:
    def __init__(self, default_yaml_path, output_yaml_path):
        self.default_yaml_path = Path(default_yaml_path)
        self.output_yaml_path = Path(output_yaml_path)
        
        # 加载默认配置
        if self.default_yaml_path.exists():
            self.default_data = load_default_profile(self.default_yaml_path)
        else:
            self.default_data = create_default_profile()
        
        # 保存单位配置
        self.units = self.default_data.get("units", {})
        
        # 飞行阶段数据
        self.phases = self.default_data.get("flight_profile", []).copy()
        self.phase_rows = []  # 存储 PhaseRow 对象
        self.next_phase_id = max([p.get("phase", 0) for p in self.phases], default=0) + 1
        
        # 创建 GUI
        self.root = tk.Tk()
        self.root.title("飞行剖面编辑器")
        self.root.geometry("900x600")
        
        # 单位信息显示
        units_frame = tk.Frame(self.root)
        units_frame.pack(fill=tk.X, padx=10, pady=5)
        
        units_text = "单位设置: " + ", ".join([f"{k}={v}" for k, v in self.units.items()])
        tk.Label(units_frame, text=units_text, font=("Arial", 9), fg="gray").pack(side=tk.LEFT)
        
        # 表头
        header_frame = tk.Frame(self.root)
        header_frame.pack(fill=tk.X, padx=10, pady=5)
        
        headers = ["阶段", "名称", "类型", "参数", ""]
        header_widths = [8, 15, 8, 50, 6]
        for i, (header, width) in enumerate(zip(headers, header_widths)):
            tk.Label(header_frame, text=header, font=("Arial", 10, "bold"), width=width, anchor="w").grid(row=0, column=i, padx=5)
        
        # 滚动区域
        canvas = tk.Canvas(self.root)
        scrollbar = tk.Scrollbar(self.root, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.phases_frame = scrollable_frame
        
        # 创建现有阶段的编辑行
        for i, phase in enumerate(self.phases):
            is_last = (i == len(self.phases) - 1)
            self.add_phase_row(phase, i, is_last)
        
        # 按钮区域
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=10)

        add_btn = tk.Button(button_frame, text="添加阶段", command=self.add_new_phase,  width=20)
        add_btn.pack(pady=5)  # 不指定side，默认从上到下排列

        save_btn = tk.Button(button_frame, text="保存", command=self.save_profile, width=20)
        save_btn.pack(pady=5)  # 不指定side，默认从上到下排列
        
        self.root.mainloop()
    
    def add_phase_row(self, phase_data, row_index, is_last=False):
        """添加一行编辑控件"""
        row = PhaseRow(self.phases_frame, phase_data, row_index, self.delete_phase, is_last)
        self.phase_rows.append(row)
        self.reorder_rows()
    
    def add_new_phase(self):
        """添加新的飞行阶段（加在倒数第二个位置）"""
        # 新阶段的数据
        new_phase = {
            "phase": self.next_phase_id,
            "name": "新阶段",
            "type": "cruise",
            "distance": 0,
            "speed": 0
        }
        self.next_phase_id += 1
        
        # 找到倒数第二个位置（即 len(self.phases) - 1 的位置，在最后一个之前）
        insert_index = len(self.phases)  # 默认加到末尾
        if len(self.phases) > 0:
            insert_index = len(self.phases) - 1  # 在最后一个之前插入
        
        # 插入到数据列表
        self.phases.insert(insert_index, new_phase)
        
        # 重新构建所有行
        self.rebuild_all_rows()
    
    def delete_phase(self, row_index):
        """删除指定的飞行阶段"""
        # 找到并删除对应的数据
        if row_index < len(self.phase_rows):
            phase_row = self.phase_rows[row_index]
            phase_data = phase_row.get_data()
            
            # 从数据列表中删除
            for i, phase in enumerate(self.phases):
                if phase.get("phase") == phase_data.get("phase"):
                    self.phases.pop(i)
                    break
            
            # 重新构建所有行
            self.rebuild_all_rows()
    
    def rebuild_all_rows(self):
        """重新构建所有行（在增删后调用）"""
        # 销毁所有现有行
        for row in self.phase_rows:
            row.destroy()
        self.phase_rows.clear()
        
        # 重新创建行
        for i, phase in enumerate(self.phases):
            is_last = (i == len(self.phases) - 1)
            row = PhaseRow(self.phases_frame, phase, i, self.delete_phase, is_last)
            self.phase_rows.append(row)
        
        self.reorder_rows()
    
    def reorder_rows(self):
        """重新排列所有行的位置"""
        for i, row in enumerate(self.phase_rows):
            # 更新控件的 grid 位置
            row.phase_label.grid(row=i, column=0)
            row.name_entry.grid(row=i, column=1)
            row.type_combo.grid(row=i, column=2)
            row.params_frame.grid(row=i, column=3)
            if hasattr(row, 'delete_btn'):
                row.delete_btn.grid(row=i, column=4)
            
            # 更新阶段编号显示
            row.phase_label.config(text=f"阶段 {i}:")
    
    def collect_data(self):
        """收集所有编辑的数据"""
        flight_profile = []
        
        for i, row in enumerate(self.phase_rows):
            phase_data = row.get_data()
            # 确保阶段编号连续
            phase_data["phase"] = i
            flight_profile.append(phase_data)
        
        return {
            "units": self.units,
            "flight_profile": flight_profile
        }
    
    def save_profile(self):
        """保存飞行剖面到 YAML 文件"""
        try:
            data = self.collect_data()
            save_profile_to_yaml(data, self.output_yaml_path)
            self.root.destroy()
        except Exception as e:
            messagebox.showerror("保存失败", f"写入文件时出错：{e}")

# ---------- 程序入口 ----------
if __name__ == "__main__":
    # 确保默认文件存在
    if not Path(DEFAULT_YAML).exists():
        default_data = create_default_profile()
        Path(DEFAULT_YAML).parent.mkdir(parents=True, exist_ok=True)
        with open(DEFAULT_YAML, 'w', encoding='utf-8') as f:
            yaml.dump(default_data, f, allow_unicode=True, sort_keys=False)
        print(f"已自动创建示例默认文件：{DEFAULT_YAML}")
    
    FlightProfileEditor(DEFAULT_YAML, OUTPUT_YAML)