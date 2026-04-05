import subprocess
import sys
from pathlib import Path
def main():
    """运行其他三个程序"""
    # 获取当前脚本所在目录
    current_dir = Path(__file__).parent
    
    # 运行 yamlGUI.py
    print("正在运行参数配置界面...")
    subprocess.run([sys.executable, str(current_dir / "yamlGUI.py")])
    
    # 运行 Flight_profileGUI.py
    print("正在运行飞行剖面配置界面...")
    subprocess.run([sys.executable, str(current_dir / "Flight_profileGUI.py")])
    
    # 运行 AllmassCalc.py
    print("正在运行质量计算程序...")
    subprocess.run([sys.executable, str(current_dir / "AllmassCalc.py")])


if __name__ == '__main__':
    main()
