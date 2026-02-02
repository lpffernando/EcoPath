# EcoPath 代码框架结构 (Project Structure)

本文档详细说明了 EcoPath 的工程目录结构与各模块职责，供开发人员维护与二次开发参考。

## 1. 目录树概览

```text
EcoPath/
├── data/raw/              # [Data] 原始输入数据 (Landuse TIF, Resistance TIF)
├── output/                # [Data] 计算结果输出目录 (GeoJSON, PNG)
├── src/                   # [Source] 源代码主目录
│   ├── main.py            # [Entry]  程序主入口/调度器
│   ├── app.py             # [Entry]  FastAPI 接口服务 (可选 Web 服务层)
│   ├── modules/           # [Core]   核心算法模块包
│   │   ├── mspa_source.py # -> MSPA 核心区提取算法
│   │   ├── network.py     # -> 生态网络构建 (K-NN 配对)
│   │   ├── resistance.py  # -> 阻力面生成与重分类
│   │   └── pathfinder.py  # -> 最小成本路径 (LCP) 计算引擎
│   └── utils/             # [Common] 通用工具包
│       └── geo_io.py      # -> 栅格/矢量读写底层封装 (GDAL/Rasterio)
├── config_quick.json      # [Config] 快速启动配置示例
└── requirements.txt       # [Dep]    Python 依赖清单
```

## 2. 核心模块详解

### 2.1 主调度器 (`src/main.py`)
*   **职责**: 串联整个计算 Pipline。
*   **流程**:
    1.  调用 `geo_io` 读取 TIF。
    2.  调用 `mspa_source` 提取并筛选源地。
    3.  调用 `resistance` 准备阻力面。
    4.  调用 `network` 生成源地对 (Src-Dst Pairs)。
    5.  调用 `pathfinder` 进行并发路径计算。
    6.  将结果保存为 GeoJSON。

### 2.2 路径计算引擎 (`src/modules/pathfinder.py`)
*   **核心类/函数**: `calculate_path_lines`
*   **技术实现**:
    *   基于 `skimage.graph.MCP_Geometric` 实现最小成本路径算法 (Dijkstra 变体)。
    *   **性能优化**:
        *   **多线程 (Multithreading)**: 使用 `ThreadPoolExecutor` 并发计算多条路径。
        *   **动态裁剪 (BBox Cropping)**: 针对每一对点，只裁剪局部阻力面进行计算，极大降低内存与 CPU 消耗。
    *   **输出**: 包含 `geometry` (LineString) 和 `cost` (Float) 的字典列表。

### 2.3 空间 IO 工具 (`src/utils/geo_io.py`)
*   **职责**: 屏蔽 `rasterio` 和 `geopandas` 的底层复杂性。
*   **功能**:
    *   `load_raster`: 读取 TIF 数据，返回 Numpy 数组与仿射变换矩阵。
    *   `save_vector`: 将 Shapely 几何对象列表保存为 GeoJSON，支持属性挂接。
    *   `coord_to_pixel` / `pixel_to_coord`: 坐标系与像素坐标互转。

### 2.4 源地提取 (`src/modules/mspa_source.py`)
*   **职责**: 模拟 MSPA (Morphological Spatial Pattern Analysis) 逻辑。
*   **实现**: 使用形态学腐蚀 (Erosion) 算法识别核心区 (Core)，并依据 `min_area` 阈值过滤细小斑块。

## 3. 技术栈说明
*   **Python**: 3.10+
*   **GeoSpatial**: `rasterio` (栅格处理), `geopandas` (矢量处理), `shapely` (几何运算)
*   **Algorithmic**: `scikit-image` (图论/路径计算), `scipy` (KDTree 空间索引)
*   **Concurrency**: `concurrent.futures` (标准库并发)
