import time
import logging
import redis
from typing import Dict, Any

logger = logging.getLogger(__name__)

class EmergencyNotifier:
    def __init__(self):
        self.redis_client = redis.Redis(host='redis', port=6379, decode_responses=True)
        logger.info("🚨 应急通知器初始化完成")
    
    def notify_emergency(self, emergency_status: Dict[str, Any], evacuation_plan: Dict[str, Any]):
        """发送应急通知"""
        try:
            notification = {
                'type': 'emergency',
                'status': emergency_status,
                'plan': evacuation_plan,
                'timestamp': time.time()
            }
            
            # 发布到Redis频道
            self.redis_client.publish('emergency_notifications', str(notification))
            
            # 存储到Redis
            key = f"emergency:{time.time()}"
            self.redis_client.setex(key, 3600, str(notification))
            
            logger.warning(f"🚨 应急通知已发送: {emergency_status.get('type', 'unknown')}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 应急通知发送失败: {e}")
            return False
    
    def notify_normal(self, message: str):
        """发送正常状态通知"""
        try:
            notification = {
                'type': 'normal',
                'message': message,
                'timestamp': time.time()
            }
            self.redis_client.publish('system_notifications', str(notification))
            return True
        except Exception as e:
            logger.error(f"❌ 通知发送失败: {e}")
            return False
