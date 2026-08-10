YOLOv11 模型训练全流程（5090 显卡适配版）​

一、前置环境检查（关键：确保显卡能被调用）​

5090 显卡为 Ada Lovelace 架构，需满足 GPU 驱动≥525.60.13、CUDA 版本≥12.1（推荐 12.1/12.2/12.4，稳定性最佳），先通过 VSCode 终端执行以下命令验证：​

1. 检查显卡驱动：nvidia-smi​

- 输出结果中 “Driver Version” 需≥525.60.13，“CUDA Version” 显示支持的最高 CUDA 版本（如 12.4）。​

2. 检查 CUDA 是否安装：nvcc --version​

- 若输出 “nvcc: NVIDIA (R) Cuda compiler driver”，且 “release” 后版本≥12.1，直接进入第二步；​

- 若未安装 / 版本过低，需先安装对应 CUDA（参考附录 1，5090 推荐装 CUDA 12.1）。​

二、安装 Anaconda（环境隔离工具）​

服务器若未预装 conda，执行以下命令手动安装（以 Linux x86_64 为例）：​

1. 下载 Anaconda 安装包（Python 3.10 版，兼容性最佳）：​

`wget [https://repo.anaconda.com/archive/Anaconda3-2023.09-0-Linux-x86_64.sh](https://repo.anaconda.com/archive/Anaconda3-2023.09-0-Linux-x86_64.sh)`​

2. 执行安装脚本，按提示操作（默认回车，最后输入yes确认）：​

`bash [Anaconda3-2023.09-0-Linux-x86_64.sh](http://anaconda3-2023.09-0-linux-x86_64.sh/)`​

3. 激活 conda 环境（无需重启，立即生效）：​

`source ~/.bashrc​`

4. 验证安装：conda --version，输出 “conda 23.9.0”（或类似版本）即成功。​

三、创建并激活 YOLOv11 专属虚拟环境​

用 conda 创建独立环境，避免依赖冲突，指定 Python 3.10（ultralytics 库官方推荐版本）：​

1. 创建环境（环境名设为 yolov11，可自定义）：​

`conda create -n yolov11 python=3.10 -y​`

2. 激活环境（后续所有操作均在此环境下执行）：​

`conda activate yolov11​`

- 终端前缀显示 “(yolov11)” 即激活成功。​

四、安装 PyTorch（GPU 版，核心适配 5090）​

关键版本适配：5090 需 PyTorch 支持 CUDA 12.1+，推荐安装 PyTorch 2.1.0+cu121（稳定性 & 性能平衡），用 pip 安装（比 conda 更易匹配 CUDA）：​

1. 先升级 pip（避免安装失败）：​

`pip install --upgrade pip​`

2. 安装 PyTorch+TorchVision+TorchAudio（对应 CUDA 12.1）：​

`pip3 install torch==2.1.0 torchvision==0.16.0 torchaudio==2.1.0 --index-url [https://download.pytorch.org/whl/cu121](https://download.pytorch.org/whl/cu121)`​

3. 验证 GPU 是否可用（必须执行，排除后续训练踩坑）：​

输入python进入 Python 交互环境，执行以下代码：​

​

python取消自动换行复制

`import torch​`

`print(torch.cuda.is_available())` # 输出True则GPU可用​

`print(torch.cuda.get_device_name(0))` # 输出NVIDIA GeForce RTX 5090即正确​

`exit()` # 退出Python交互环境​

​

五、安装 YOLOv11 依赖库（核心为 ultralytics）​

YOLOv11 由 ultralytics 官方开发，直接安装最新版 ultralytics 库即可，会自动安装所有依赖（如 opencv-python、numpy 等）：​

1. 安装 ultralytics（支持 YOLOv11 的最低版本为 8.1.0）：​

`pip install ultralytics==8.2.28`（指定版本，避免最新版兼容性问题）​

2. 验证安装：`yolo version`，输出 “ultralytics 8.2.28” 即成功。​

六、数据集准备（按 YOLO 格式整理）​

YOLOv11 训练需严格遵循 “images+labels” 目录结构，且需编写data.yaml配置文件（指定数据集路径和类别）：​

6.1 数据集目录结构​

建议在服务器上创建如下文件夹（以 “my_dataset” 为例）：​

​

plaintext取消自动换行复制

my_dataset/​

├─ images/ # 存放所有图片​

│ ├─ train/ # 训练集图片（占总数据70-80%）​

│ │ ├─ img1.jpg​

│ │ └─ img2.jpg​

│ └─ val/ # 验证集图片（占总数据20-30%）​

│ ├─ img3.jpg​

│ └─ img4.jpg​

└─ labels/ # 存放所有标签（与images目录结构完全对应）​

├─ train/ # 训练集标签（.txt格式，每张图对应1个标签文件）​

│ ├─ img1.txt​

│ └─ img2.txt​

└─ val/ # 验证集标签​

├─ img3.txt​

└─ img4.txt​

​

6.2 标签文件格式（YOLO 格式）​

每个.txt标签文件内容为：类别ID 中心点x 中心点y 宽 高（均为归一化值，范围 0-1），示例（若为 “猫” 类，ID 设为 0）：​

0 0.5 0.4 0.8 0.6​

6.3 编写 data.yaml 配置文件​

在my_dataset目录下创建data.yaml，内容如下（需根据自己的数据集修改路径和类别）：​

​

yaml取消自动换行复制

​

七、YOLOv11 模型配置与训练​

7.1 选择预训练权重（推荐从官方权重微调）​

YOLOv11 提供 5 种预训练模型（按性能 & 速度排序：n < s < m < l < x），5090 显卡建议选[yolov11m.p](http://yolov11m.pt/)[t](http://yolov11m.pt/)或[yolov11l.pt](http://yolov11l.pt/)（平衡速度和精度），官方会自动下载，无需手动下载。​

7.2 执行训练命令（核心参数说明）​

在 VSCode 终端（已激活 yolov11 环境）中，执行以下命令（根据需求调整参数）：​

​

bash取消自动换行复制

​

7.3 训练过程监控​

- 训练日志会实时输出在终端，包含 “epoch”“train loss”“val loss”“mAP50”（关键指标，越高精度越好）；​

- 训练结果默认保存在runs/detect/train（或自定义的yolov11_train/exp1），包含：​

- weights/[best.pt](http://best.pt/)：验证集精度最高的模型（后续预测优先用这个）；​

- weights/[last.pt](http://last.pt/)：最后一轮训练的模型；​

- results.csv：所有训练指标的详细数据；​

- confusion_matrix.png：混淆矩阵（查看类别预测准确率）。​

八、训练后验证与预测​

8.1 验证模型精度（用验证集评估）​

​

bash取消自动换行复制

​

- 输出结果会显示 “mAP50”“mAP50-95” 等指标，确认模型精度是否满足需求。​

8.2 单张图片预测（测试模型效果）​

​

bash取消自动换行复制

​

附录 1：若服务器未装 CUDA 12.1，手动安装步骤​

1. 下载 CUDA 12.1 安装包（Linux x86_64）：​

`wget [https://developer.download.nvidia.com/compute/cuda/12.1.0/local_installers/cuda_12.1.0_530.30.02_linux.run](https://developer.download.nvidia.com/compute/cuda/12.1.0/local_installers/cuda_12.1.0_530.30.02_linux.run)`​

2. 赋予执行权限：chmod +x cuda_12.1.0_530.30.02_linux.run​

3. 执行安装（仅装 CUDA Toolkit，不重装驱动，避免冲突）：​

`sudo ./cuda_12.1.0_530.30.02_linux.run --toolkit --override​`

4. 配置 CUDA 环境变量（添加到～/.bashrc）：​

`echo -e "export PATH=/usr/local/cuda-12.1/bin:\$PATH\nexport LD_LIBRARY_PATH=/usr/local/cuda-12.1/lib64:\$LD_LIBRARY_PATH" >> ~/.bashrc​`

5. 生效环境变量：source ~/.bashrc​ 

6. 验证：nvcc --version，输出 “release 12.1” 即成功。​

我可以帮你生成一份 可直接复制执行的脚本文件（包含 conda 环境创建、依赖安装、训练命令模板），你只需替换数据集路径即可使用，需要吗？
(yolo_test1) xiaxia@xiaxia-desktop:~$ pip3 install torch==2.1.0 torchvision==0.16.0 torchaudio==2.1.0 --index-url [https://download.pytorch.org/whl/cu121](https://download.pytorch.org/whl/cu121)
bash: 未预期的记号 "(" 附近有语法错误
