# src/models/emergency_planner.py
import networkx as nx
import numpy as np
import logging
import time
import json
import redis
from typing import Dict, List, Any

logger = logging.getLogger(__name__)

class EmergencyPlanner:
    def __init__(self, station_layout):
        self.station_layout = station_layout
        self.graph = self._build_graph()
        self.safe_exits = self._identify_safe_exits()
        self.redis_client = redis.Redis(host='redis', port=6379, decode_responses=True)
        self.emergency_history = []
        
        logger.info("🗺️ 应急规划器初始化完成")
    
    def _build_graph(self):
        """构建带权重的车站图"""
        G = nx.Graph()
        
        for level in self.station_layout['levels']:
            for node in level['nodes']:
                G.add_node(
                    node['id'],
                    type=node['type'],
                    capacity=node['capacity'],
                    location=node['location'],
                    level=level['level']
                )
            
            for edge in level['edges']:
                G.add_edge(
                    edge['from'],
                    edge['to'],
                    distance=edge['distance'],
                    base_capacity=edge['capacity'],
                    current_cost=edge['distance']  # 初始成本为距离
                )
        
        return G
    
    def _identify_safe_exits(self):
        """识别安全出口"""
        exits = []
        for level in self.station_layout['levels']:
            for node in level['nodes']:
                if node['type'] in ['exit', 'emergency_exit']:
                    exits.append(node['id'])
        return exits
    
    def check_emergency(self, station_state):
        """检查是否需要应急响应"""
        emergency_nodes = []
        critical_nodes = []
        
        thresholds = self.station_layout.get('emergency_thresholds', {
            'high_congestion': 0.8,
            'critical_congestion': 0.9
        })
        
        for node_id, state in station_state.items():
            congestion = state['congestion']
            
            if congestion >= thresholds.get('critical_congestion', 0.9):
                critical_nodes.append(node_id)
                emergency_nodes.append(node_id)
            elif congestion >= thresholds.get('high_congestion', 0.8):
                emergency_nodes.append(node_id)
        
        if critical_nodes:
            return {
                'is_emergency': True,
                'type': 'critical_congestion',
                'level': 'critical',
                'locations': critical_nodes,
                'timestamp': time.time()
            }
        elif emergency_nodes:
            return {
                'is_emergency': True,
                'type': 'high_congestion', 
                'level': 'high',
                'locations': emergency_nodes,
                'timestamp': time.time()
            }
        else:
            return {'is_emergency': False}
    
    def generate_plan(self, emergency_status, station_state):
        """生成疏散计划"""
        logger.info(f"🔄 为 {emergency_status['type']} 生成疏散计划...")
        
        # 更新图权重（基于实时状态）
        self._update_graph_weights(station_state, emergency_status)
        
        evacuation_plan = {}
        
        # 为每个受影响位置生成疏散路线
        for location in emergency_status['locations']:
            best_route = self._find_optimal_route(location, station_state)
            if best_route:
                evacuation_plan[location] = best_route
        
        plan_data = {
            'emergency_type': emergency_status['type'],
            'emergency_level': emergency_status['level'],
            'timestamp': time.time(),
            'evacuation_routes': evacuation_plan,
            'safe_exits': self.safe_exits,
            'total_routes': len(evacuation_plan)
        }
        
        # 发布疏散计划
        self._publish_evacuation_plan(plan_data)
        
        # 记录到历史
        self.emergency_history.append(plan_data)
        
        logger.info(f"✅ 疏散计划生成完成: {len(evacuation_plan)} 条路线")
        return plan_data
    
    def _update_graph_weights(self, station_state, emergency_status):
        """基于实时状态更新图权重"""
        for u, v, data in self.graph.edges(data=True):
            base_cost = data['distance']
            
            # 获取节点拥堵信息
            u_congestion = station_state.get(u, {}).get('congestion', 0)
            v_congestion = station_state.get(v, {}).get('congestion', 0)
            max_congestion = max(u_congestion, v_congestion)
            
            # 计算拥堵成本
            congestion_multiplier = 1 + (max_congestion * 3)  # 拥堵时成本大幅增加
            
            # 应急状态额外成本
            emergency_multiplier = 1.0
            if emergency_status['is_emergency']:
                if u in emergency_status['locations'] or v in emergency_status['locations']:
                    emergency_multiplier = 2.0  # 应急区域路径成本加倍
            
            # 最终成本
            total_cost = base_cost * congestion_multiplier * emergency_multiplier
            
            # 更新当前成本
            self.graph[u][v]['current_cost'] = total_cost
            self.graph[u][v]['congestion_level'] = max_congestion
    
    def _find_optimal_route(self, start_node, station_state):
        """找到最优疏散路线"""
        if start_node not in self.graph:
            return None
        
        best_route = None
        best_score = float('inf')
        
        for exit_node in self.safe_exits:
            try:
                # 计算最短路径（考虑当前成本）
                path = nx.shortest_path(
                    self.graph, 
                    start_node, 
                    exit_node, 
                    weight='current_cost'
                )
                
                # 评估路径质量
                score = self._evaluate_route(path, station_state)
                
                if score < best_score:
                    best_score = score
                    best_route = {
                        'path': path,
                        'exit': exit_node,
                        'distance': self._calculate_path_distance(path),
                        'estimated_time': self._estimate_evacuation_time(path, station_state),
                        'safety_score': self._calculate_safety_score(path, station_state),
                        'congestion_score': self._calculate_congestion_score(path, station_state),
                        'overall_score': score
                    }
                    
            except nx.NetworkXNoPath:
                continue
        
        return best_route
    
    def _evaluate_route(self, path, station_state):
        """综合评估路径质量"""
        distance_score = self._calculate_path_distance(path)
        congestion_score = self._calculate_congestion_score(path, station_state) * 100  # 加权
        safety_score = (1 - self._calculate_safety_score(path, station_state)) * 50  # 加权
        
        return distance_score + congestion_score + safety_score
    
    def _calculate_path_distance(self, path):
        """计算路径总距离"""
        total_distance = 0
        for i in range(len(path) - 1):
            u, v = path[i], path[i + 1]
            total_distance += self.graph[u][v]['distance']
        return total_distance
    
    def _estimate_evacuation_time(self, path, station_state):
        """估计疏散时间"""
        distance = self._calculate_path_distance(path)
        
        # 考虑拥堵影响的步行速度
        avg_congestion = np.mean([
            station_state.get(node, {}).get('congestion', 0) 
            for node in path if node in station_state
        ])
        
        # 基础速度 + 拥堵影响
        base_speed = 1.4  # m/s
        congestion_impact = 0.6  # 拥堵时速度降低60%
        walking_speed = base_speed * (1 - avg_congestion * congestion_impact)
        
        return distance / max(walking_speed, 0.1)  # 防止除零
    
    def _calculate_safety_score(self, path, station_state):
        """计算路径安全分数（越低越好）"""
        safety_issues = 0
        
        for node in path:
            node_state = station_state.get(node, {})
            if node_state.get('emergency_affected', False):
                safety_issues += 1
            if node_state.get('congestion', 0) > 0.8:
                safety_issues += 0.5
        
        return safety_issues / len(path) if path else 1.0
    
    def _calculate_congestion_score(self, path, station_state):
        """计算路径拥堵分数"""
        if not path:
            return 1.0
        
        congestion_levels = [
            station_state.get(node, {}).get('congestion', 0)
            for node in path if node in station_state
        ]
        
        return np.mean(congestion_levels) if congestion_levels else 1.0
    
    def _publish_evacuation_plan(self, plan_data):
        """发布疏散计划到Redis"""
        try:
            self.redis_client.set('emergency:current', json.dumps(plan_data))
            self.redis_client.publish('emergency:plan', json.dumps(plan_data))
            
            logger.info(f"📢 疏散计划已发布: {plan_data['total_routes']} 条路线")
            
        except Exception as e:
            logger.error(f"❌ 疏散计划发布失败: {e}")
    
    def get_plan_history(self):
        """获取应急计划历史"""
        return self.emergency_history
