import time
import threading
import logging
import redis
from typing import Dict, Any

logger = logging.getLogger(__name__)

class DataAggregator:
    def __init__(self):
        self.running = False
        self.thread = None
        self.redis_client = redis.Redis(host='redis', port=6379, decode_responses=True)
        logger.info("📊 数据聚合器初始化完成")
    
    def start(self):
        """启动数据聚合器"""
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._aggregate_loop, daemon=True)
            self.thread.start()
            logger.info("📊 数据聚合器已启动")
    
    def stop(self):
        """停止数据聚合器"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2)
        logger.info("📊 数据聚合器已停止")
    
    def _aggregate_loop(self):
        """数据聚合循环"""
        while self.running:
            try:
                # 这里可以添加数据聚合逻辑
                # 例如：从Redis读取数据，进行聚合处理
                time.sleep(1)
            except Exception as e:
                logger.error(f"❌ 数据聚合错误: {e}")
                time.sleep(1)
    
    def aggregate_data(self, data: Dict[str, Any]):
        """聚合数据并存储到Redis"""
        try:
            timestamp = time.time()
            key = f"aggregated:{timestamp}"
            self.redis_client.setex(key, 3600, str(data))  # 存储1小时
            return True
        except Exception as e:
            logger.error(f"❌ 数据聚合存储失败: {e}")
            return False
