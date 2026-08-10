#!/bin/bash
# 1. 先卸载可能不兼容的旧版本（若有）
sudo apt remove -y nvidia-docker2 nvidia-container-runtime
# 2. 更新APT索引，确保拉取R36.4.3的最新包
sudo apt update
# 3. 重新安装Jetson专属的nvidia-docker2（自动匹配L4T R36.4.3）
sudo apt install -y nvidia-docker2 nvidia-container-runtime
# 4. 恢复Jetson的docker服务配置（关键，R36.4.3依赖此配置）
sudo mv /etc/systemd/system/docker.service.d/jetson-docker.conf.bak /etc/systemd/system/docker.service.d/jetson-docker.conf 2>/dev/null
# 5. 重新加载systemd和Docker配置
sudo systemctl daemon-reload
sudo systemctl restart docker
