# EcoPath (Ecological Corridor Simulation MVP)

EcoPath 是一个基于 Python 的高性能生态廊道模拟引擎，结合了 MSPA 形态学分析与电路理论 (Circuit Theory) 最小成本路径算法。

## 🌟 核心特性
*   **高效计算**: 采用并行计算与动态裁切技术，支持千万级像素的快速模拟。
*   **真实模拟**: 引入生境阻力加权，生成带“宽度权重”的矢量廊道。
*   **易于集成**: 提供标准 Python API 和 CLI 接口，无缝对接现有平台。

## 📁 文档索引 (Docs)
详细文档请见 `docs/` 目录：
*   [**开发调用指南 (API Usage)**](docs/api_usage.md): 接口定义、输入输出参数说明。
*   [**代码框架结构 (Project Structure)**](docs/project_structure.md): 系统架构与核心模块说明。

## 🚀 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 运行示例 (使用内置测试配置)
python src/main.py --config config_demo_small.json

# 3. 查看结果
# 结果将生成在 output/ 目录下 (Geosjon + PNG)
```

## 🛠️ 目录说明
*   `src/`: 源代码
*   `data/`: 输入数据 (Landuse/Resistance)
*   `output/`: 计算结果
*   `tests/`: 测试与绘图脚本
