# src/main.py
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import time
import threading
import yaml
import json
import logging
from datetime import datetime

# 导入自定义模块
from detection.crowd_detector import CrowdDetector
from detection.camera_simulator import CameraSimulator
from services.data_aggregator import DataAggregator
from services.emergency_notifier import EmergencyNotifier
from models.emergency_planner import EmergencyPlanner
from models.station_simulator import StationSimulator
from web.dashboard import start_web_server

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data/simulation_logs/system.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class EmergencySystem:
    def __init__(self):
        logger.info("🚇 初始化地铁应急疏散系统...")
        
        # 加载配置
        self.load_config()
        
        # 初始化组件
        self.init_components()
        
        # 系统状态
        self.running = True
        self.emergency_mode = False
        self.current_emergency = None
        
    def load_config(self):
        """加载所有配置文件"""
        try:
            with open('config/cameras.yaml', 'r') as f:
                self.camera_config = yaml.safe_load(f)
            
            with open('config/station_layout.json', 'r') as f:
                self.station_layout = json.load(f)
                
            with open('config/simulation_config.yaml', 'r') as f:
                self.simulation_config = yaml.safe_load(f)
                
            logger.info("✅ 配置文件加载成功")
            
        except Exception as e:
            logger.error(f"❌ 配置文件加载失败: {e}")
            raise
    
    def init_components(self):
        """初始化系统组件"""
        try:
            # 核心组件
            self.detector = CrowdDetector('weights/best.pt', self.camera_config)
            self.camera_simulator = CameraSimulator(self.camera_config)
            self.station_simulator = StationSimulator(self.station_layout, self.simulation_config)
            self.data_aggregator = DataAggregator()
            self.emergency_planner = EmergencyPlanner(self.station_layout)
            self.emergency_notifier = EmergencyNotifier()
            
            logger.info("✅ 所有系统组件初始化完成")
            
        except Exception as e:
            logger.error(f"❌ 组件初始化失败: {e}")
            raise
    
    def start_system(self):
        """启动系统"""
        logger.info("🚀 启动地铁应急疏散系统...")
        
        # 启动Web服务器（后台线程）
        web_thread = threading.Thread(target=start_web_server, daemon=True)
        web_thread.start()
        logger.info("🌐 Web服务器已启动")
        
        # 启动数据聚合器
        self.data_aggregator.start()
        logger.info("📊 数据聚合器已启动")
        
        # 启动应急场景测试（如果启用）
        if self.simulation_config['simulation']['test_mode']['auto_trigger_emergency']:
            test_thread = threading.Thread(target=self.emergency_test_loop, daemon=True)
            test_thread.start()
            logger.info("🧪 应急测试模式已启用")
        
        # 主处理循环
        self.main_loop()
    
    def main_loop(self):
        """主处理循环"""
        logger.info("🔁 进入主处理循环...")
        cycle_count = 0
        
        try:
            while self.running:
                cycle_start = time.time()
                cycle_count += 1
                
                # 1. 生成模拟摄像头数据
                camera_data = self.camera_simulator.generate_frame()
                
                # 2. 人群检测和分析
                detection_results = self.detector.process_frame(camera_data)
                
                # 3. 更新车站状态
                station_state = self.station_simulator.update_state(detection_results)
                
                # 4. 检查是否需要应急响应
                emergency_status = self.emergency_planner.check_emergency(station_state)
                
                # 5. 处理应急事件
                if emergency_status['is_emergency']:
                    self.handle_emergency(emergency_status, station_state)
                else:
                    # 正常状态监控
                    if cycle_count % 30 == 0:  # 每30周期记录一次
                        logger.info(f"📊 系统正常 - 总人数: {sum(s['current_people'] for s in station_state.values())}")
                
                # 控制循环频率
                cycle_time = time.time() - cycle_start
                sleep_time = max(0.1, self.camera_config['simulation']['update_interval'] - cycle_time)
                time.sleep(sleep_time)
                
        except KeyboardInterrupt:
            logger.info("🛑 用户中断系统")
        except Exception as e:
            logger.error(f"💥 系统运行错误: {e}")
            raise
        finally:
            self.shutdown_system()
    
    def handle_emergency(self, emergency_status, station_state):
        """处理应急事件"""
        if not self.emergency_mode or emergency_status != self.current_emergency:
            self.emergency_mode = True
            self.current_emergency = emergency_status
            
            logger.warning(f"🚨 检测到应急事件: {emergency_status['type']} at {emergency_status['locations']}")
            
            # 生成疏散计划
            evacuation_plan = self.emergency_planner.generate_plan(emergency_status, station_state)
            
            # 发布应急通知
            self.emergency_notifier.notify_emergency(emergency_status, evacuation_plan)
            
            # 记录应急事件
            self.log_emergency_event(emergency_status, evacuation_plan)
        
        # 持续监控应急状态
        logger.info(f"🔍 应急监控 - 影响区域: {len(emergency_status['locations'])}")
    
    def emergency_test_loop(self):
        """应急测试循环"""
        from scripts.emergency_scenarios import EmergencyScenarioTester
        
        tester = EmergencyScenarioTester(self.station_simulator, self.simulation_config)
        
        while self.running:
            try:
                # 等待指定间隔
                time.sleep(self.simulation_config['simulation']['test_mode']['emergency_interval'])
                
                # 触发测试应急
                if self.simulation_config['simulation']['test_mode']['random_emergencies']:
                    tester.trigger_random_emergency()
                    logger.info("🧪 触发随机应急测试场景")
                    
            except Exception as e:
                logger.error(f"❌ 应急测试错误: {e}")
    
    def log_emergency_event(self, emergency_status, evacuation_plan):
        """记录应急事件"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'emergency_type': emergency_status['type'],
            'locations': emergency_status['locations'],
            'evacuation_routes': len(evacuation_plan['evacuation_routes']),
            'plan_details': evacuation_plan
        }
        
        # 写入日志文件
        with open('data/simulation_logs/emergency_events.log', 'a') as f:
            f.write(json.dumps(log_entry) + '\n')
    
    def shutdown_system(self):
        """关闭系统"""
        logger.info("🔴 正在关闭系统...")
        self.running = False
        self.data_aggregator.stop()
        logger.info("✅ 系统关闭完成")

if __name__ == "__main__":
    # 设置日志文件
    import os
    os.makedirs('data/simulation_logs', exist_ok=True)
    
    # 启动系统
    system = EmergencySystem()
    system.start_system()
