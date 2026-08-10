# ZGmetro 地铁应急疏散系统

面向地铁车站的**应急疏散仿真与智能监控平台**：通过 YOLO 人群检测、车站拓扑建模与图论路径规划，实时监测车站人群状态，在检测到拥堵或突发事件时自动生成最优疏散路线，并通过 Web 仪表盘和 Redis 实时推送展示。

## 功能特性

- 🎥 **模拟摄像头数据源**：内置 3 路站台/大厅摄像头模拟器，可生成带人群分布、密度着色的合成帧
- 👥 **YOLO 人群检测**：基于 Ultralytics YOLO 对模拟帧进行人员检测与计数，评估密度与拥堵等级
- 🗺️ **车站拓扑建模**：站台层 / 大厅层双层级图结构（NetworkX），包含闸机、扶梯、楼梯、出口等节点
- 🚨 **应急智能规划**：检测高密度 / 临界密度事件，基于实时拥堵动态调整边权，求解最优疏散路线并评估安全分、预计疏散时间
- 📡 **实时数据总线**：Redis 发布 / 订阅 + 数据持久化，支撑多组件解耦通信
- 🌐 **Web 仪表盘**：Flask + Socket.IO 实时展示车站状态、应急事件与疏散计划（HTTP 5000 端口）
- 🐳 **多平台部署**：Docker Compose 一键部署，支持 x86_64 云服务器（ECS）与 NVIDIA Jetson（ARM64）设备
- 🧪 **应急场景测试**：内置火灾、扶梯故障、人群踩踏、医疗救助等测试场景，可自动或手动触发

## 系统架构

```
模拟摄像头 (CameraSimulator)
        │ 合成帧
        ▼
YOLO 人群检测 (CrowdDetector)
        │ 人数 / 密度 / 拥堵等级
        ▼
车站状态模拟 (StationSimulator)
        │ 各节点实时状态
        ▼
应急检测与疏散规划 (EmergencyPlanner)
        │ 疏散路线 / 安全出口 / 预计时间
        ▼
Redis 总线 ──► EmergencyNotifier ──► Web 仪表盘 (Flask + Socket.IO)
```

## 目录结构

```
ZGmetro/
├── src/                       # 系统核心源码
│   ├── main.py                # 主程序入口
│   ├── detection/             # 人群检测模块（YOLO + 模拟摄像头）
│   ├── models/                # 业务模型（车站模拟、应急规划）
│   ├── services/              # 服务层（数据聚合、应急通知、Redis）
│   └── web/                   # Flask Web 仪表盘（含前端模板）
├── config/                    # 配置文件
│   ├── cameras.yaml           # 摄像头与检测参数
│   ├── simulation_config.yaml # 人群行为与应急场景配置
│   └── station_layout.json    # 车站拓扑布局（节点 / 边 / 容量）
├── scripts/                   # 部署与运维脚本
├── weights/                   # YOLO 模型权重 (best.pt)
├── data/simulation_logs/      # 运行日志（已加入 .gitignore）
├── docs/                      # 部署与训练指南
│   ├── ECS部署指南.md          # 阿里云 ECS Docker 部署完整指南
│   └── YOLO环境部署与训练指南.md # YOLOv11 训练环境搭建与训练全流程
├── Dockerfile                 # 应用镜像构建
├── docker-compose.yml         # 一键编排（应用 + Redis）
└── requirements.txt           # Python 依赖
```

> 说明：`src/detection/yolo_integration.py`、`src/models/path_optimizer.py`、`src/services/redis_client.py`、`scripts/test_simulation.py` 为预留的待开发模块（空文件），不影响系统主体运行。

## 快速开始

### 方式一：Docker Compose（推荐）

需要 Docker 与 Docker Compose（如需 GPU / Jetson 支持，请先参考 `docs/ECS部署指南.md` 或 `scripts/setup_device.sh`）：

```bash
# 构建并启动（应用 + Redis）
docker compose up -d --build

# 查看日志
docker compose logs -f emergency-system

# 访问仪表盘
open http://localhost:5000

# 停止
docker compose down
```

### 方式二：本地运行

1. 创建虚拟环境并安装依赖：

   ```bash
   conda create -n zgmetro python=3.9 -y
   conda activate zgmetro
   pip install -r requirements.txt
   ```

2. 启动 Redis（本地运行时请将代码中 `host='redis'` 改为 `host='localhost'`，或使用 Docker 单独启动 Redis）：

   ```bash
   docker run -d --name redis -p 6379:6379 redis
   ```

3. 启动系统：

   ```bash
   python src/main.py
   ```

4. 打开 http://localhost:5000 查看仪表盘。

### 方式三：NVIDIA Jetson（ARM64）

参考 [scripts/setup_device.sh](scripts/setup_device.sh) 完成设备初始化，再按 `scripts/start_system.sh` 启动。

## 配置说明

- `config/cameras.yaml`：检测置信度 / IoU 阈值、检测类别（默认仅 person）、模拟摄像头参数与更新频率
- `config/simulation_config.yaml`：人群行为参数、应急场景定义（`platform_fire`、`escalator_failure`、`mass_panic`、`medical_emergency`）、自动测试模式
- `config/station_layout.json`：车站节点 / 通道 / 容量 / 应急阈值（低 0.3 / 中 0.6 / 高 0.8 / 临界 0.9）

## Web API

| 接口 | 说明 |
| --- | --- |
| `GET /` | 仪表盘页面 |
| `GET /api/status` | 系统实时状态（摄像头、车站、应急、汇总） |
| `GET /api/station-layout` | 车站拓扑布局 |
| `GET /api/trigger-test/<scenario>` | 手动触发应急测试场景 |
| `GET /api/system-logs` | 最近 100 行系统日志 |

## 部署文档

- [阿里云 ECS 部署完整指南](docs/ECS部署指南.md)：面向 x86_64 ECS 的 Docker 适配、GPU 配置、防火墙与开机自启
- [YOLO 环境部署与训练指南](docs/YOLO环境部署与训练指南.md)：YOLOv11 训练环境搭建（CUDA / conda / PyTorch）与数据集训练全流程

## 技术栈

Python 3.9 · PyTorch 1.12 · Ultralytics YOLO 8 · OpenCV · Flask 2.3 + Socket.IO · Redis · NetworkX · Docker Compose

## 许可证

本项目源码用于学习与研究用途；YOLO 模型能力基于 [Ultralytics](https://github.com/ultralytics/ultralytics)（AGPL-3.0），请遵循其相应许可。如需商业使用，请联系项目作者。
