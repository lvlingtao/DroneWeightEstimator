import yaml
import tkinter as tk
from tkinter import messagebox
from pathlib import Path
import math

# ---------- 配置 ----------
DEFAULT_YAML = "config/default_params.yaml"
OUTPUT_YAML = "config/user_params.yaml"

# 中文标签映射
CHINESE_LABELS = {
    "crewmass": "乘员质量 (kg)",
    "payloadmass": "有效载荷质量 (kg)",
    "LiftDrag_Ratio": "升阻比",
    "A": "重量系数 A",
    "c": "重量系数 c",
    "C": "燃油消耗系数 (1/s)",
    "k": "悬停系数 (s)",
    "composite_material": "是否使用复合材料",
    "n": "工程余量 (1.0 表示无余量)"
}

# 需要参与计算的参数键名
CALC_KEYS = ["aspect_ratio", "wetted_area_ratio", "K_LD"]
LIFT_DRAG_KEY = "LiftDrag_Ratio"

# ---------- 辅助函数 ----------
def load_default_params(yaml_path):
    with open(yaml_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

def save_params_to_yaml(params_dict, yaml_path):
    Path(yaml_path).parent.mkdir(parents=True, exist_ok=True)
    with open(yaml_path, 'w', encoding='utf-8') as f:
        yaml.dump(params_dict, f, allow_unicode=True, sort_keys=False)

def is_valid_number(value):
    """检查值是否为有效数字（非空且能转为float）"""
    if value is None or value == "":
        return False
    try:
        float(value)
        return True
    except (ValueError, TypeError):
        return False

# ---------- 升阻比计算器窗口 ----------
class LiftDragCalculator:
    def __init__(self, parent, entries_dict):
        """
        升阻比计算器窗口
        parent: 父窗口（主窗口）
        entries_dict: 主窗口中输入框的字典引用，用于读取和更新数值
        """
        self.parent = parent
        self.main_entries = entries_dict
        
        # 创建新窗口
        self.window = tk.Toplevel(parent)
        self.window.title("升阻比计算器")
        self.window.geometry("450x300")
        self.window.resizable(False, False)
        
        # 设置窗口模态
        self.window.transient(parent)
        self.window.grab_set()
        
        # 存储计算器中的输入框
        self.calc_entries = {}
        
        # 创建界面
        self.create_widgets()
        
        # 窗口关闭时的回调
        self.window.protocol("WM_DELETE_WINDOW", self.window.destroy)
    
    def create_widgets(self):
        """创建计算器窗口的控件"""
        info_label = tk.Label(
            self.window, 
            text="请输入以下三个参数，点击计算按钮：", 
            font=("Arial", 10)
        )
        info_label.pack(pady=15)
        
        frame = tk.Frame(self.window)
        frame.pack(pady=10)
        
        # 展弦比
        tk.Label(frame, text="展弦比：", width=12, anchor="e").grid(row=0, column=0, padx=10, pady=10)
        entry_ar = tk.Entry(frame, width=20)
        entry_ar.grid(row=0, column=1, padx=10, pady=10)
        self.calc_entries["aspect_ratio"] = entry_ar
        
        # 浸湿面积比
        tk.Label(frame, text="浸湿面积比：", width=12, anchor="e").grid(row=1, column=0, padx=10, pady=10)
        entry_war = tk.Entry(frame, width=20)
        entry_war.grid(row=1, column=1, padx=10, pady=10)
        self.calc_entries["wetted_area_ratio"] = entry_war
        
        # 升阻系数
        tk.Label(frame, text="升阻系数：", width=12, anchor="e").grid(row=2, column=0, padx=10, pady=10)
        entry_kld = tk.Entry(frame, width=20)
        entry_kld.grid(row=2, column=1, padx=10, pady=10)
        self.calc_entries["K_LD"] = entry_kld
        
        # 按钮框架
        button_frame = tk.Frame(self.window)
        button_frame.pack(pady=20)

        # 计算并应用按钮
        calc_btn = tk.Button(
            button_frame,
            text="计算并应用", 
            command=self.calculate_and_apply, 
            width=15,
            height=1,
            font=("Arial", 10, "bold")
        )
        calc_btn.pack(side=tk.LEFT, padx=10)

        # 取消按钮
        cancel_btn = tk.Button(
            button_frame,
            text="取消", 
            command=self.window.destroy, 
            width=10,
            height=1
        )
        cancel_btn.pack(side=tk.LEFT, padx=10)
    
    def calculate_and_apply(self):
        """计算升阻比并直接应用到主界面"""
        try:
            ar = float(self.calc_entries["aspect_ratio"].get().strip())
            war = float(self.calc_entries["wetted_area_ratio"].get().strip())
            k_ld = float(self.calc_entries["K_LD"].get().strip())
            
            if war == 0:
                messagebox.showerror("计算错误", "浸湿面积比不能为零！", parent=self.window)
                return
            
            if ar <= 0 or war <= 0 or k_ld <= 0:
                messagebox.showwarning("输入警告", "参数应为正数！", parent=self.window)
                return
            
            wetted_aspect = ar / war
            ld = k_ld * math.sqrt(wetted_aspect)
            
            self.main_entries[LIFT_DRAG_KEY].delete(0, tk.END)
            self.main_entries[LIFT_DRAG_KEY].insert(0, f"{ld:.6g}")
            
            self.window.destroy()
            
        except ValueError:
            messagebox.showerror("输入错误", "请输入有效的数字！", parent=self.window)
        except Exception as e:
            messagebox.showerror("计算错误", f"计算失败：{e}", parent=self.window)

# ---------- 主窗口类 ----------
class ParamsEditor:
    def __init__(self, default_yaml_path, output_yaml_path):
        self.default_yaml_path = Path(default_yaml_path)
        self.output_yaml_path = Path(output_yaml_path)
        
        # 加载默认参数
        self.default_params = load_default_params(self.default_yaml_path)
        self.entries = {}          # 键名 -> Entry控件
        self.checkbox_var = None   # 复合材料复选框变量
        self.save_button = None    # 保存按钮
        
        # 创建GUI
        self.root = tk.Tk()
        self.root.title("参数配置编辑器")
        self.root.geometry("500x300")
        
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
        
        # 生成表单
        self.create_form(scrollable_frame)
        
        # 按钮区域
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=10)

        # 升阻比计算器按钮
        calculator_btn = tk.Button(
            button_frame, 
            text="升阻比计算器", 
            command=self.open_calculator, 
            width=15
        )
        calculator_btn.pack(pady=5)

        # 保存参数按钮
        self.save_button = tk.Button(
            button_frame, 
            text="保存参数", 
            command=self.save_params, 
            state=tk.DISABLED, 
            width=15
        )
        self.save_button.pack(pady=5)
        
        # 绑定输入变化事件，实时更新保存按钮状态
        self.update_save_button_state()
        for key, entry in self.entries.items():
            entry.bind("<KeyRelease>", lambda e: self.update_save_button_state())
            entry.bind("<FocusOut>", lambda e: self.update_save_button_state())
        
        self.root.mainloop()
    
    def create_form(self, parent):
        """创建标签和输入框"""
        # 定义需要显示的参数顺序
        param_order = ["crewmass", "payloadmass", "LiftDrag_Ratio", "A", "c", "C", "k", "composite_material"]
        
        row = 0
        for key in param_order:
            if key == "composite_material":
                # 复合材料选项（复选框）
                label_text = CHINESE_LABELS.get(key, key)
                label = tk.Label(parent, text=label_text, anchor="w", width=35)
                label.grid(row=row, column=0, padx=5, pady=2, sticky="w")
                
                # 创建复选框变量
                self.checkbox_var = tk.BooleanVar()
                self.checkbox_var.set(False)  # 默认不勾选
                
                checkbox = tk.Checkbutton(parent, variable=self.checkbox_var, text="")
                checkbox.grid(row=row, column=1, padx=5, pady=2, sticky="w")
                
                
            else:
                # 普通输入框
                default_value = self.default_params.get(key)
                label_text = CHINESE_LABELS.get(key, key)
                label = tk.Label(parent, text=label_text, anchor="w", width=35)
                label.grid(row=row, column=0, padx=5, pady=2, sticky="w")
                
                entry = tk.Entry(parent, width=10)
                entry.grid(row=row, column=1, padx=5, pady=2, sticky="w")
                
                if default_value is not None:
                    entry.insert(0, str(default_value))
                else:
                    entry.insert(0, "")
                
                self.entries[key] = entry
            
            row += 1
    
    def update_save_button_state(self):
        """根据所有参数是否都有有效值来更新保存按钮状态"""
        all_valid = True
        for key, entry in self.entries.items():
            value = entry.get().strip()
            if not is_valid_number(value):
                all_valid = False
                break
        
        self.save_button.config(state=tk.NORMAL if all_valid else tk.DISABLED)
    
    def open_calculator(self):
        """打开升阻比计算器窗口"""
        LiftDragCalculator(self.root, self.entries)
        self.update_save_button_state()
    
    def save_params(self):
        """收集所有输入值，保存到 YAML 文件"""
        user_params = {}
        
        # 获取所有输入框的值
        for key, entry in self.entries.items():
            value_str = entry.get().strip()
            default_value = self.default_params.get(key)
            
            if value_str == "":
                user_params[key] = None
            else:
                # 类型转换
                if default_value is None:
                    try:
                        if '.' in value_str:
                            user_params[key] = float(value_str)
                        else:
                            user_params[key] = int(value_str)
                    except ValueError:
                        user_params[key] = value_str
                elif isinstance(default_value, bool):
                    user_params[key] = value_str.lower() in ('true', '1', 'yes')
                elif isinstance(default_value, int):
                    try:
                        user_params[key] = int(value_str)
                    except ValueError:
                        user_params[key] = float(value_str) if '.' in value_str else value_str
                elif isinstance(default_value, float):
                    try:
                        user_params[key] = float(value_str)
                    except ValueError:
                        user_params[key] = value_str
                else:
                    user_params[key] = value_str
        
        # 根据复合材料选项计算 k_vs
        if self.checkbox_var.get():
            user_params["k_vs"] = 0.95
        else:
            user_params["k_vs"] = 1.0
        
        # 检查所有必要参数是否都有有效值
        required_params = ["crewmass", "payloadmass", "LiftDrag_Ratio", "A", "c", "C", "k"]
        missing_params = []
        for key in required_params:
            value = user_params.get(key)
            if not is_valid_number(value):
                missing_params.append(CHINESE_LABELS.get(key, key))
        
        if missing_params:
            messagebox.showwarning(
                "保存失败", 
                f"以下参数无效或为空，请填写有效数值：\n{', '.join(missing_params)}"
            )
            return
        
        try:
            save_params_to_yaml(user_params, self.output_yaml_path)
            
            
            
            # 保存成功后关闭窗口
            self.root.destroy()
        except Exception as e:
            messagebox.showerror("保存失败", f"写入文件时出错：{e}")

# ---------- 程序入口 ----------
if __name__ == "__main__":
    if not Path(DEFAULT_YAML).exists():
        sample_default = {
            "crewmass": 0,
            "payloadmass": 5.0,
            "LiftDrag_Ratio": None,
            "A": 0.86,
            "c": -0.06,
            "k_vs": 1.0,
            "C": 1.862e-4,
            "k": 3.493e4,
        }
        Path(DEFAULT_YAML).parent.mkdir(parents=True, exist_ok=True)
        with open(DEFAULT_YAML, 'w', encoding='utf-8') as f:
            yaml.dump(sample_default, f, allow_unicode=True)
        print(f"已自动创建示例默认文件：{DEFAULT_YAML}")
    
    ParamsEditor(DEFAULT_YAML, OUTPUT_YAML)