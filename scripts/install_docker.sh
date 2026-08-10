#!/bin/bash
# 开启严格模式：遇到错误立即退出、未定义变量报错、管道失败则整体失败
set -euo pipefail

# 定义颜色输出（增强可读性）
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # 重置颜色

# 函数：打印信息（带颜色）
info() { echo -e "${YELLOW}ℹ️ $1${NC}"; }
success() { echo -e "${GREEN}✅ $1${NC}"; }
error() { echo -e "${RED}❌ $1${NC}"; exit 1; }

# 检查是否为Ubuntu系统（可选，增加兼容性）
if [ ! -f /etc/os-release ] || ! grep -qi "ubuntu" /etc/os-release; then
    error "此脚本仅适用于Ubuntu系统，其他系统请手动安装Docker！"
fi

# 检查是否已安装Docker
if command -v docker &>/dev/null; then
    info "检测到Docker已安装，版本：$(docker --version | awk '{print $3}' | sed 's/,//g')"
    read -p "是否重新安装并覆盖配置？(y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        success "取消操作，脚本退出。"
        exit 0
    fi
fi

# 开始安装流程
info "🚀 开始安装Docker（Ubuntu版）..."

# 更新软件源
info "更新系统软件源..."
sudo apt update -y || error "软件源更新失败，请检查网络！"

# 安装Docker引擎
info "安装Docker.io包..."
sudo apt install -y docker.io || error "Docker安装失败！"

# 启动并设置开机自启
info "启动Docker服务并配置开机自启..."
sudo systemctl start docker || error "Docker服务启动失败！"
sudo systemctl enable docker &>/dev/null || error "Docker开机自启配置失败！"

# 添加当前用户到docker组（避免每次执行docker都要sudo）
info "将当前用户($USER)添加到docker组..."
sudo usermod -aG docker $USER || error "用户组添加失败！"

# 配置Docker镜像加速器（中科大源，国内更稳定）
info "配置Docker镜像加速器（中科大源）..."
sudo mkdir -p /etc/docker
# 覆盖写入daemon.json（如果已有配置，先备份）
if [ -f /etc/docker/daemon.json ]; then
    sudo cp /etc/docker/daemon.json /etc/docker/daemon.json.bak
    info "已备份原有daemon.json为daemon.json.bak"
fi
sudo tee /etc/docker/daemon.json <<EOF
{
  "registry-mirrors": ["https://docker.mirrors.ustc.edu.cn"],
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "100m",
    "max-file": "3"
  }
}
EOF

# 重新加载配置并重启Docker
info "重新加载Docker配置并重启服务..."
sudo systemctl daemon-reload
sudo systemctl restart docker || error "Docker服务重启失败！"

# 验证Docker是否正常运行
if sudo systemctl is-active --quiet docker; then
    success "Docker安装并配置完成！"
    success "📌 生效方式：请重新登录当前用户，或执行命令：newgrp docker"
    success "🔍 验证命令：docker --version 或 docker run hello-world"
else
    error "Docker安装完成，但服务未正常启动！"
fi
