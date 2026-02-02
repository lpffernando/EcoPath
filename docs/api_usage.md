# EcoPath 开发调用指南 (API Usage)

本文档专注于 **如何调用** EcoPath 核心模块进行生态廊道计算。

## 1. 核心接口定义

EcoPath 的核心入口位于 `src/main.py` 中的 `run_ecopath_pipeline` 函数。

### 函数签名
```python
def run_ecopath_pipeline(config: dict) -> None:
    ...
```

### 调用方式

#### 方式 A: Python 进程内调用 (推荐)
适用于 Django/FastAPI 等 Python 后端服务。

```python
import sys
# 将 EcoPath 源码目录加入环境变量
sys.path.append("/abs/path/to/EcoPath/src")

from main import run_ecopath_pipeline

# 1. 准备配置参数
job_config = {
    "project_id": "job_001",
    "output_dir": "/data/outputs/job_001",
    "landuse_path": "/data/inputs/landuse_2024.tif",
    
    # 核心参数
    "min_area": 20000000,    # 最小源地面积 (m2)
    "connect_neighbors": 3,  # 每个源地连接最近的3个邻居
    "limit_pairs": 0         # 0=跑全量, >0=仅跑前N对(用于测试)
}

# 2. 执行计算 (属于 CPU 密集型/耗时操作，务必在异步任务中执行)
try:
    run_ecopath_pipeline(job_config)
    print("计算完成")
except Exception as e:
    print(f"计算失败: {e}")
```

#### 方式 B: 命令行调用 (CLI)
适用于 Node.js/Java/Go 等非 Python 后端，或定时任务脚本。

```bash
# 语法
python src/main.py --config <path_to_config.json>

# 示例
python d:/MVP/EcoPath/src/main.py --config d:/tmp/job_config.json
```

---

## 2. 数据协议 (IO Schema)

### 2.1 输入配置 (JSON Dict)

| 参数名 | 类型 | 说明 | 默认值 |
| :--- | :--- | :--- | :--- |
| `landuse_path` | String (Path) | **[必填]** 土地利用栅格文件路径 (.tif) | - |
| `output_dir` | String (Path) | **[必填]** 结果输出目录 | `output/` |
| `resistance_path` | String (Path) | [选填] 阻力面栅格。若不填则由 landuse 自动转换 | - |
| `min_area` | Float | 源地筛选阈值 (平方米) | `50000` |
| `connect_neighbors` | Int | K-NN 配对数量 | `5` |
| `mspa_edge_width` | Float | MSPA 边缘宽度 (米) | `30` |

### 2.2 输出结果 (Files)

所有结果均生成在 `output_dir` 目录下：

1.  **`green_sources_pts_select.geojson`** (生态源地)
    *   **类型**: 点要素 (Point)
    *   **描述**: 识别出的核心生态斑块的**质心**。
    *   **关键属性**: `id`, `area`。

2.  **`paths_all.geojson`** (生态廊道)
    *   **类型**: 线要素 (LineString) - ***带权重**的骨干网络*
    *   **描述**: 连接源地的最小成本路径。
    *   **关键可视化属性**:
        *   `cost`: 路径总累积阻力。
        *   `val`: 可视化推荐线宽 (1.0 - 5.0)，基于 cost 反比归一化计算，**越粗代表廊道质量越高/阻力越小**。

---

## 3. 异常处理规范

*   **路径错误**: 若 `landuse_path` 不存在，程序将抛出 `FileNotFoundError`。
*   **计算错误**: 若源地数量不足 2 个 (无法配对)，程序将打印 Warning 并直接返回，不生成 paths 文件。
*   **并发错误**: 内部使用了 `Concurrent.futures`。若子线程崩溃，主进程会捕获并打印 `Error in path: ...`，但不会中断整个 Pipeline（容错设计）。
