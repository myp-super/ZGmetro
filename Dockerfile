# 使用Python 3.9基础镜像（兼容PyTorch 1.12.0，x86_64架构）
FROM python:3.9-slim

WORKDIR /app

# 步骤1：配置国内Debian镜像源（解决apt-get下载超时）
RUN echo "deb https://mirrors.aliyun.com/debian/ bullseye main" > /etc/apt/sources.list && \
    echo "deb https://mirrors.aliyun.com/debian-security bullseye-security main" >> /etc/apt/sources.list && \
    echo "deb https://mirrors.aliyun.com/debian/ bullseye-updates main" >> /etc/apt/sources.list && \
    apt-get update

# 步骤2：安装系统依赖（OpenCV等需要）
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        libgl1-mesa-glx \
        libglib2.0-0 \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# 步骤3：配置pip使用国内镜像源（加速Python包下载）
RUN pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/ && \
    pip config set install.trusted-host mirrors.aliyun.com

# 步骤4：先复制requirements.txt（利用Docker缓存层）
COPY requirements.txt .

# 步骤5：安装Python依赖（重要：确保这一步成功）
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 步骤6：复制项目文件
COPY . .

# 步骤7：创建必要目录
RUN mkdir -p /app/data/simulation_logs

# 步骤8：设置环境变量
ENV PYTHONPATH=/app/src
ENV DISPLAY=:0

# 步骤9：验证安装（如果失败，构建会停止）
RUN python scripts/check_versions.py

CMD ["python", "src/main.py"]
