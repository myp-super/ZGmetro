# scripts/emergency_scenarios.py
import random
import time
import logging
import json
import threading

logger = logging.getLogger(__name__)

class EmergencyScenarioTester:
    def __init__(self, station_simulator, simulation_config):
        self.station_simulator = station_simulator
        self.simulation_config = simulation_config
        self.scenarios = simulation_config['simulation']['emergency_scenarios']
        self.test_count = 0
        
        logger.info("🧪 应急场景测试器初始化完成")
    
    def trigger_random_emergency(self):
        """触发随机应急场景"""
        if not self.scenarios:
            logger.error("❌ 没有可用的测试场景")
            return False
        
        scenario = random.choice(self.scenarios)
        location = scenario['trigger_node']
        
        success = self.station_simulator.trigger_emergency(scenario['name'], location)
        
        if success:
            self.test_count += 1
            logger.info(f"🧪 触发测试场景 #{self.test_count}: {scenario['name']} at {location}")
            
            # 设置场景结束计时器
            duration = scenario['duration']
            threading.Timer(duration, self._end_scenario, [scenario['name']]).start()
            
            return True
        else:
            return False
    
    def trigger_specific_emergency(self, scenario_name):
        """触发特定应急场景"""
        scenario = next((s for s in self.scenarios if s['name'] == scenario_name), None)
        
        if scenario:
            location = scenario['trigger_node']
            success = self.station_simulator.trigger_emergency(scenario_name, location)
            
            if success:
                self.test_count += 1
                logger.info(f"🧪 触发指定场景: {scenario_name} at {location}")
                
                # 设置场景结束计时器
                duration = scenario['duration']
                threading.Timer(duration, self._end_scenario, [scenario_name]).start()
                
                return True
        
        logger.error(f"❌ 未知的场景: {scenario_name}")
        return False
    
    def _end_scenario(self, scenario_name):
        """结束应急场景"""
        self.station_simulator.end_emergency()
        logger.info(f"🧪 测试场景结束: {scenario_name}")
    
    def get_test_statistics(self):
        """获取测试统计"""
        return {
            'total_tests': self.test_count,
            'available_scenarios': [s['name'] for s in self.scenarios],
            'last_test_time': getattr(self, 'last_test_time', None)
        }

# 独立测试函数
def run_emergency_test():
    """运行应急测试（独立函数）"""
    import yaml
    import json
    from src.models.station_simulator import StationSimulator
    
    # 加载配置
    with open('config/station_layout.json', 'r') as f:
        station_layout = json.load(f)
    
    with open('config/simulation_config.yaml', 'r') as f:
        simulation_config = yaml.safe_load(f)
    
    # 创建模拟器
    simulator = StationSimulator(station_layout, simulation_config)
    tester = EmergencyScenarioTester(simulator, simulation_config)
    
    print("🚀 开始应急场景测试...")
    
    # 测试所有场景
    for scenario in simulation_config['simulation']['emergency_scenarios']:
        print(f"测试场景: {scenario['name']}")
        success = tester.trigger_specific_emergency(scenario['name'])
        
        if success:
            print(f"  ✅ 场景触发成功")
            time.sleep(2)  # 等待2秒
        else:
            print(f"  ❌ 场景触发失败")
        
        time.sleep(5)  # 场景间间隔
    
    print("🎉 所有测试场景完成")

if __name__ == "__main__":
    run_emergency_test()
