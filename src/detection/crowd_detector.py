# src/detection/crowd_detector.py
import time
import cv2
import numpy as np
from ultralytics import YOLO
import logging

logger = logging.getLogger(__name__)

class CrowdDetector:
    def __init__(self, weights_path, config):
        self.config = config
        self.weights_path = weights_path
        
        logger.info(f"🔧 初始化人群检测器，权重: {weights_path}")
        self.model = self._load_model()
        self.detection_count = 0
        
    def _load_model(self):
        """加载YOLO模型"""
        try:
            model = YOLO(self.weights_path)
            logger.info("✅ YOLO模型加载成功")
            
            # 优化推理速度
            model.override = {'imgsz': 640, 'batch': 1}
            model.fuse()
            
            # 测试模型
            self._test_model(model)
            
            return model
        except Exception as e:
            logger.error(f"❌ 模型加载失败: {e}")
            raise
    
    def _test_model(self, model):
        """测试模型功能"""
        test_img = np.random.randint(0, 255, (640, 640, 3), dtype=np.uint8)
        results = model(test_img, verbose=False)
        logger.info(f"🧪 模型测试通过 - 输入尺寸: {results[0].orig_shape}")
    
    def process_frame(self, frame):
        """处理视频帧进行人群检测"""
        self.detection_count += 1
        
        try:
            # 使用模型进行检测和跟踪
            results = self.model.track(
                frame,
                persist=True,
                conf=self.config['model']['confidence_threshold'],
                iou=self.config['model']['iou_threshold'],
                classes=self.config['model']['classes'],
                verbose=False
            )
            
            # 分析检测结果
            analysis = self._analyze_results(results)
            analysis['detection_id'] = self.detection_count
            
            return analysis
            
        except Exception as e:
            logger.error(f"❌ 帧处理失败: {e}")
            return self._get_empty_analysis()
    
    def _analyze_results(self, results):
        """分析检测结果"""
        if len(results) == 0 or results[0].boxes is None:
            return self._get_empty_analysis()
        
        boxes = results[0].boxes
        people_count = len(boxes)
        
        # 计算基础指标
        confidences = boxes.conf.float().cpu().tolist() if boxes.conf is not None else []
        avg_confidence = np.mean(confidences) if confidences else 0
        
        # 计算密度和拥堵级别
        density = self._calculate_density(people_count)
        congestion_level = self._assess_congestion(density)
        
        return {
            'people_count': people_count,
            'density': density,
            'congestion_level': congestion_level,
            'average_confidence': avg_confidence,
            'tracking_ids': boxes.id.tolist() if boxes.id is not None else [],
            'timestamp': time.time(),
            'detection_quality': 'high' if avg_confidence > 0.7 else 'medium'
        }
    
    def _calculate_density(self, people_count):
        """计算人群密度"""
        # 基于模拟区域面积计算
        base_area = 100.0  # 平方米
        return min(1.0, people_count / base_area)
    
    def _assess_congestion(self, density):
        """评估拥堵级别"""
        thresholds = self.config.get('emergency_thresholds', {
            'low_congestion': 0.3,
            'medium_congestion': 0.6, 
            'high_congestion': 0.8
        })
        
        if density >= thresholds.get('high_congestion', 0.8):
            return 'high'
        elif density >= thresholds.get('medium_congestion', 0.6):
            return 'medium'
        elif density >= thresholds.get('low_congestion', 0.3):
            return 'low'
        else:
            return 'very_low'
    
    def _get_empty_analysis(self):
        """返回空的检测结果"""
        return {
            'people_count': 0,
            'density': 0,
            'congestion_level': 'very_low',
            'average_confidence': 0,
            'tracking_ids': [],
            'timestamp': time.time(),
            'detection_quality': 'unknown'
        }