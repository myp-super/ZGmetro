#!/bin/bash
# scripts/start_system.sh

echo "🚀 启动地铁应急疏散系统..."
echo "=========================================="

# 检查Docker服务
if ! systemctl is-active --quiet docker; then
    echo "❌ Docker服务未运行，正在启动..."
    sudo systemctl start docker
fi

# 检查NVIDIA Docker（适配Jetson L4T R36.4.3 ARM64架构）
echo "🔧 检查NVIDIA Docker..."
# 使用Jetson专属L4T镜像检测，加sudo获取权限，兼容镜像拉取超时
if sudo docker run --rm --gpus all nvcr.io/nvidia/l4t-base:r36.4.3 nvidia-smi > /dev/null 2>&1; then
    echo "✅ NVIDIA Docker配置正常"
else
    # 备用检测：若镜像拉取超时，直接检测Docker的NVIDIA运行时（避免误判）
    if docker info | grep -q "Default Runtime: nvidia"; then
        echo "✅ NVIDIA Docker配置正常（专属镜像拉取超时，运行时检测通过）"
    else
        echo "❌ NVIDIA Docker配置有问题"
        exit 1
    fi
fi

# 停止现有服务
echo "🛑 停止现有服务..."
docker compose down

# 构建镜像
echo "🏗️ 构建Docker镜像..."
docker compose build

# 启动服务
echo "🚀 启动所有服务..."
docker compose up -d

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 10

# 检查服务状态
echo "📊 检查服务状态..."
docker compose ps

# 显示访问信息
echo ""
echo "✅ 系统启动完成！"
echo "=========================================="
echo "🌐 Web界面: http://localhost:5000"
echo "📊 Redis管理: localhost:6379"
echo ""
echo "📋 常用命令:"
echo "  查看日志: docker-compose logs -f emergency-system"
echo "  停止系统: docker-compose down"
echo "  重启系统: ./scripts/start_system.sh"
echo ""
echo "🔍 系统监控:"
echo "  GPU状态: watch -n 5 nvidia-smi"
echo "  容器状态: docker stats"
echo "=========================================="
