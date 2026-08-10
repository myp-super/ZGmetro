#!/bin/bash
# scripts/setup_device.sh

echo "🚀 开始设置英伟达Orin Nano设备..."
echo "=========================================="

# 检查系统信息
echo "📋 系统信息:"
cat /etc/nv_tegra_release
echo ""

# 更新系统
echo "🔄 更新系统包..."
sudo apt update && sudo apt upgrade -y

# 安装Docker
echo "🐳 安装Docker..."
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# 添加用户到docker组
sudo usermod -aG docker $USER
newgrp docker

# 安装NVIDIA容器工具包
echo "🔧 安装NVIDIA容器工具包..."
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt-get update
sudo apt-get install -y nvidia-docker2
sudo systemctl restart docker

# 测试NVIDIA Docker
echo "🧪 测试NVIDIA Docker..."
docker run --rm --gpus all nvidia/cuda:11.0-base nvidia-smi

# 设置摄像头权限
echo "📷 设置摄像头权限..."
sudo usermod -a -G video $USER

# 创建项目目录
echo "📁 创建项目目录..."
mkdir -p ~/projects/emergency_system
cd ~/projects/emergency_system

echo ""
echo "✅ 设备设置完成！"
echo "=========================================="
echo "下一步:"
echo "1. 将项目文件复制到 ~/projects/emergency_system/"
echo "2. 运行: cd ~/projects/emergency_system"
echo "3. 运行: chmod +x scripts/*.sh"
echo "4. 运行: ./scripts/start_system.sh"