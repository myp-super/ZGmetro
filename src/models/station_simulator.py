# src/models/station_simulator.py
import random
import time
import networkx as nx
import json
import redis
import numpy as np
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class StationSimulator:
    def __init__(self, station_layout, simulation_config):
        self.station_layout = station_layout
        self.simulation_config = simulation_config
        self.graph = self._build_graph()
        self.current_state = self._initialize_state()
        self.redis_client = redis.Redis(host='redis', port=6379, decode_responses=True)
        self.emergency_active = False
        self.current_emergency = None
        
        logger.info("🏗️ 车站模拟器初始化完成")
    
    def _build_graph(self):
        """构建车站图结构"""
        G = nx.Graph()
        
        # 添加所有节点
        for level in self.station_layout['levels']:
            for node in level['nodes']:
                G.add_node(
                    node['id'],
                    type=node['type'],
                    capacity=node['capacity'],
                    location=node['location'],
                    level=level['level']
                )
        
        # 添加所有边
        for level in self.station_layout['levels']:
            for edge in level['edges']:
                G.add_edge(
                    edge['from'],
                    edge['to'],
                    distance=edge['distance'],
                    capacity=edge['capacity'],
                    base_weight=edge['distance']
                )
        
        logger.info(f"📊 车站图构建完成 - 节点: {G.number_of_nodes()}, 边: {G.number_of_edges()}")
        return G
    
    def _initialize_state(self):
        """初始化车站状态"""
        state = {}
        
        for level in self.station_layout['levels']:
            for node in level['nodes']:
                # 初始人数基于节点容量
                initial_people = random.randint(5, node['capacity'] // 4)
                state[node['id']] = {
                    'current_people': initial_people,
                    'capacity': node['capacity'],
                    'congestion': initial_people / node['capacity'],
                    'trend': random.choice(['increasing', 'decreasing', 'stable']),
                    'last_update': time.time(),
                    'emergency_affected': False
                }
        
        logger.info(f"🎯 车站状态初始化完成 - 总节点: {len(state)}")
        return state
    
    def update_state(self, detection_data):
        """更新车站状态"""
        # 模拟人群自然流动
        self._simulate_natural_movement()
        
        # 应用检测数据的影响
        self._apply_detection_data(detection_data)
        
        # 处理应急状态
        if self.emergency_active:
            self._simulate_emergency_effects()
        
        # 发布状态到Redis
        self._publish_state()
        
        return self.current_state
    
    def _simulate_natural_movement(self):
        """模拟人群自然流动"""
        for node_id, state in self.current_state.items():
            # 基于趋势变化
            if state['trend'] == 'increasing':
                change = random.randint(0, 3)
            elif state['trend'] == 'decreasing':
                change = random.randint(-3, 0)
            else:  # stable
                change = random.randint(-1, 1)
            
            new_count = state['current_people'] + change
            new_count = max(0, min(new_count, state['capacity']))
            
            state['current_people'] = new_count
            state['congestion'] = new_count / state['capacity']
            state['last_update'] = time.time()
            
            # 偶尔改变趋势
            if random.random() < 0.05:  # 5%概率改变趋势
                state['trend'] = random.choice(['increasing', 'decreasing', 'stable'])
    
    def _apply_detection_data(self, detection_data):
        """应用检测数据到相关区域"""
        # 这里可以将摄像头检测结果映射到具体车站节点
        # 简化处理：随机选择节点应用检测数据
        if detection_data['people_count'] > 0 and random.random() < 0.3:
            random_node = random.choice(list(self.current_state.keys()))
            influence = detection_data['people_count'] / 10  # 缩放影响
            self.current_state[random_node]['current_people'] = min(
                self.current_state[random_node]['capacity'],
                self.current_state[random_node]['current_people'] + influence
            )
    
    def _simulate_emergency_effects(self):
        """模拟应急事件影响"""
        if not self.current_emergency:
            return
            
        emergency_type = self.current_emergency['type']
        affected_nodes = self.current_emergency.get('affected_nodes', [])
        
        for node_id in affected_nodes:
            if node_id in self.current_state:
                state = self.current_state[node_id]
                
                if emergency_type == "fire":
                    # 火灾导致人群逃离或聚集
                    if random.random() < 0.7:  # 70%概率人群减少
                        state['current_people'] = max(0, state['current_people'] - random.randint(5, 15))
                    else:  # 30%概率人群聚集（恐慌）
                        state['current_people'] = min(state['capacity'], state['current_people'] + random.randint(5, 10))
                
                elif emergency_type == "crowd_crush":
                    # 人群挤压导致某些节点拥堵
                    state['current_people'] = min(state['capacity'], state['current_people'] + random.randint(10, 20))
                
                state['congestion'] = state['current_people'] / state['capacity']
                state['emergency_affected'] = True
    
    def trigger_emergency(self, scenario_name, location):
        """触发指定的应急场景"""
        scenarios = self.simulation_config['simulation']['emergency_scenarios']
        scenario = next((s for s in scenarios if s['name'] == scenario_name), None)
        
        if scenario:
            self.emergency_active = True
            self.current_emergency = {
                'type': scenario_name,
                'location': location,
                'intensity': scenario['intensity'],
                'affected_nodes': scenario['affected_nodes'],
                'start_time': time.time(),
                'duration': scenario['duration']
            }
            
            logger.warning(f"🚨 触发应急场景: {scenario_name} at {location}")
            
            # 标记受影响节点
            for node_id in scenario['affected_nodes']:
                if node_id in self.current_state:
                    self.current_state[node_id]['emergency_affected'] = True
            
            return True
        else:
            logger.error(f"❌ 未知的应急场景: {scenario_name}")
            return False
    
    def end_emergency(self):
        """结束应急状态"""
        if self.emergency_active:
            self.emergency_active = False
            self.current_emergency = None
            
            # 重置应急影响标记
            for state in self.current_state.values():
                state['emergency_affected'] = False
            
            logger.info("✅ 应急状态结束")
    
    def _publish_state(self):
        """发布状态到Redis"""
        try:
            # 发布完整状态
            self.redis_client.set('station:status', json.dumps(self.current_state))
            self.redis_client.publish('station:status', json.dumps(self.current_state))
            
            # 发布摘要信息
            summary = {
                'total_people': sum(s['current_people'] for s in self.current_state.values()),
                'average_congestion': np.mean([s['congestion'] for s in self.current_state.values()]),
                'emergency_active': self.emergency_active,
                'timestamp': time.time()
            }
            self.redis_client.set('station:summary', json.dumps(summary))
            
        except Exception as e:
            logger.error(f"❌ 状态发布失败: {e}")
    
    def get_emergency_status(self):
        """获取当前应急状态"""
        return {
            'active': self.emergency_active,
            'current_emergency': self.current_emergency,
            'affected_nodes': [n for n, s in self.current_state.items() if s['emergency_affected']]
        }
