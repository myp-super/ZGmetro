# scripts/check_versions.py
import pkg_resources
import sys
import subprocess

REQUIRED_PACKAGES = {
    'torch': '1.12.0',
    'torchvision': '0.13.0',
    'ultralytics': '8.0.196',
    'opencv-python': '4.8.1.78',
    'numpy': '1.24.3',
    'redis': '5.0.1',
    'flask': '2.3.3',
    'flask-socketio': '5.3.6',
    'networkx': '3.1',
    'pyyaml': '6.0.1'
}

def check_versions():
    print("🔍 检查包版本兼容性...")
    print("=" * 50)
    
    all_ok = True
    missing_packages = []
    
    for package, required_version in REQUIRED_PACKAGES.items():
        try:
            installed_version = pkg_resources.get_distribution(package).version
            status = "✅" if installed_version == required_version else "⚠️ "
            print(f"{status} {package}: {installed_version} (需要: {required_version})")
            
            if installed_version != required_version:
                all_ok = False
                
        except pkg_resources.DistributionNotFound:
            print(f"❌ {package}: 未安装")
            missing_packages.append(package)
            all_ok = False
    
    print("=" * 50)
    
    # 检查CUDA可用性
    try:
        import torch
        cuda_available = torch.cuda.is_available()
        cuda_status = "✅" if cuda_available else "❌"
        print(f"{cuda_status} CUDA可用: {cuda_available}")
        
        if cuda_available:
            print(f"   GPU设备: {torch.cuda.get_device_name(0)}")
            print(f"   CUDA版本: {torch.version.cuda}")
    except ImportError:
        print("❌ PyTorch未正确安装")
        all_ok = False
    
    # 检查Redis连接
    try:
        import redis
        r = redis.Redis(host='localhost', port=6379)
        r.ping()
        print("✅ Redis连接正常")
    except:
        print("❌ Redis连接失败")
    
    if all_ok:
        print("\n🎉 所有依赖检查通过！系统可以正常运行。")
    else:
        print(f"\n⚠️  发现 {len(missing_packages)} 个问题需要解决")
        if missing_packages:
            print(f"   缺失包: {', '.join(missing_packages)}")
        sys.exit(1)

if __name__ == "__main__":
    check_versions()