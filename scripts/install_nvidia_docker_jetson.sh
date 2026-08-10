#!/bin/bash
# 开启严格模式：错误立即退出、未定义变量报错
set -euo pipefail

# 颜色输出定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # 重置颜色

# 日志函数
info() { echo -e "${YELLOW}ℹ️ $1${NC}"; }
success() { echo -e "${GREEN}✅ $1${NC}"; }
error() { echo -e "${RED}❌ $1${NC}"; exit 1; }

# 检测是否为Jetson设备（通过硬件标识文件）
if [ ! -f /proc/device-tree/model ] || ! grep -qi "jetson" /proc/device-tree/model; then
    error "此脚本仅适用于NVIDIA Jetson设备（Orin/Xavier/TX2），非Jetson设备请退出！"
fi

info "🚀 开始为Jetson设备配置Docker + NVIDIA Docker Runtime..."

# 更新软件源
info "更新系统软件源..."
sudo apt update -y || error "软件源更新失败，请检查网络或JetPack源配置！"

# 安装Docker和nvidia-docker2
info "安装docker.io和nvidia-docker2..."
sudo apt install -y docker.io nvidia-docker2 || error "安装失败！请检查JetPack是否已安装（需包含NVIDIA容器运行时）"

# 配置daemon.json：合并NVIDIA运行时和镜像加速器（避免覆盖原有配置）
DAEMON_FILE="/etc/docker/daemon.json"
BACKUP_FILE="/etc/docker/daemon.json.bak"

# 备份原有配置（如果存在）
if [ -f "$DAEMON_FILE" ]; then
    sudo cp "$DAEMON_FILE" "$BACKUP_FILE"
    info "已备份原有daemon.json到 $BACKUP_FILE"
fi

# 生成新的配置：包含NVIDIA运行时 + 国内镜像加速器（中科大）
info "配置Docker daemon.json（NVIDIA运行时 + 镜像加速器）..."
sudo tee "$DAEMON_FILE" <<EOF
{
    "registry-mirrors": ["https://docker.mirrors.ustc.edu.cn"],
    "runtimes": {
        "nvidia": {
            "path": "nvidia-container-runtime",
            "runtimeArgs": []
        }
    },
    "log-driver": "json-file",
    "log-opts": {
        "max-size": "100m",
        "max-file": "3"
    }
}
EOF

# 重新加载配置并重启Docker
info "重新加载Docker配置并重启服务..."
sudo systemctl daemon-reload || error "daemon-reload失败！"
sudo systemctl restart docker || error "Docker服务重启失败，请检查daemon.json语法！"

# 将当前用户加入docker组（避免每次执行docker需sudo）
info "将当前用户($USER)添加到docker组..."
sudo usermod -aG docker $USER || error "用户组添加失败！"

success "🎉 Jetson设备的Docker + NVIDIA Docker配置完成！"
success "📌 生效方式：执行 newgrp docker 或重新登录用户"
success "🔍 验证命令：docker info | grep -E 'Runtimes|Registry Mirrors' 或 docker run --runtime=nvidia --rm nvidia/cuda:11.4.1-base-arm64v8 nvidia-smi"
