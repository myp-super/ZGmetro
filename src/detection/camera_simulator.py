# src/detection/camera_simulator.py
import cv2
import numpy as np
import random
import time

class CameraSimulator:
    def __init__(self, config):
        self.config = config
        self.frame_count = 0
        self.camera_states = {}
        
        # 初始化摄像头状态
        for camera_id, camera_info in config['cameras'].items():
            self.camera_states[camera_id] = {
                'current_people': camera_info.get('base_traffic', 10),
                'trend': random.choice(['increasing', 'decreasing', 'stable']),
                'last_change': time.time()
            }
    
    def generate_frame(self):
        """生成模拟摄像头帧"""
        # 创建基础帧
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        frame[:] = (40, 40, 40)  # 深灰色背景
        
        # 模拟多个摄像头的合成视图
        for camera_id, camera_info in self.config['cameras'].items():
            if camera_info['type'] == 'simulation':
                self._render_camera_view(frame, camera_id, camera_info)
        
        self.frame_count += 1
        return frame
    
    def _render_camera_view(self, frame, camera_id, camera_info):
        """渲染单个摄像头视图"""
        # 更新摄像头状态
        self._update_camera_state(camera_id)
        
        # 获取当前人数
        current_people = self.camera_states[camera_id]['current_people']
        
        # 定义摄像头在合成视图中的位置
        camera_positions = {
            'entrance_north': (50, 50),
            'platform_center': (350, 50), 
            'escalator_area': (200, 250)
        }
        
        pos = camera_positions.get(camera_id, (100, 100))
        
        # 绘制摄像头区域边界
        cv2.rectangle(frame, (pos[0]-5, pos[1]-5), (pos[0]+295, pos[1]+145), (255, 255, 255), 2)
        cv2.putText(frame, camera_id, (pos[0], pos[1]-10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # 在区域内绘制人群
        for i in range(current_people):
            x = pos[0] + random.randint(10, 280)
            y = pos[1] + random.randint(10, 130)
            radius = random.randint(3, 6)
            
            # 根据密度改变颜色
            density = current_people / camera_info['area_sqm']
            color = self._get_density_color(density)
            
            cv2.circle(frame, (x, y), radius, color, -1)
        
        # 显示统计信息
        info_text = f"People: {current_people} Density: {density:.2f}"
        cv2.putText(frame, info_text, (pos[0], pos[1]+160), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
    
    def _update_camera_state(self, camera_id):
        """更新摄像头状态（模拟人群流动）"""
        state = self.camera_states[camera_id]
        camera_info = self.config['cameras'][camera_id]
        
        # 随机变化
        change = random.randint(-3, 5)
        new_count = state['current_people'] + change
        new_count = max(5, min(new_count, 100))  # 限制范围
        
        # 偶尔改变趋势
        if random.random() < 0.1:  # 10%概率改变趋势
            state['trend'] = random.choice(['increasing', 'decreasing', 'stable'])
        
        state['current_people'] = new_count
        state['last_change'] = time.time()
    
    def _get_density_color(self, density):
        """根据密度返回颜色"""
        if density > 0.7:
            return (0, 0, 255)    # 红色 - 高密度
        elif density > 0.4:
            return (0, 165, 255)  # 橙色 - 中密度
        elif density > 0.2:
            return (0, 255, 255)  # 黄色 - 低密度
        else:
            return (0, 255, 0)    # 绿色 - 很低密度
    
    def get_real_camera_frame(self):
        """获取真实摄像头帧（备用）"""
        try:
            cap = cv2.VideoCapture(0)
            if cap.isOpened():
                ret, frame = cap.read()
                cap.release()
                if ret:
                    return frame
            return self.generate_frame()
        except:
            return self.generate_frame()