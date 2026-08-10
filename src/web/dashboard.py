# src/web/dashboard.py
from flask import Flask, render_template, jsonify, send_file
from flask_socketio import SocketIO, emit
import redis
import json
import threading
import time
import os
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

# Redis客户端
redis_client = redis.Redis(host='redis', port=6379, decode_responses=True)

@app.route('/')
def index():
    """主页面"""
    return render_template('index.html')

@app.route('/api/status')
def get_status():
    """获取系统状态"""
    try:
        # 从Redis获取最新数据
        camera_data = {}
        for key in redis_client.keys('camera:*'):
            camera_id = key.split(':')[1]
            data = redis_client.get(key)
            if data:
                camera_data[camera_id] = json.loads(data)
        
        emergency_data = redis_client.get('emergency:current')
        station_status = redis_client.get('station:status')
        station_summary = redis_client.get('station:summary')
        
        return jsonify({
            'cameras': camera_data,
            'emergency': json.loads(emergency_data) if emergency_data else None,
            'station_status': json.loads(station_status) if station_status else None,
            'station_summary': json.loads(station_summary) if station_summary else None,
            'timestamp': time.time(),
            'system_uptime': time.time() - app_start_time
        })
    except Exception as e:
        logger.error(f"API错误: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/station-layout')
def get_station_layout():
    """获取车站布局数据"""
    try:
        with open('config/station_layout.json', 'r') as f:
            layout = json.load(f)
        return jsonify(layout)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/trigger-test/<scenario>')
def trigger_test_scenario(scenario):
    """触发测试应急场景"""
    try:
        # 发布测试场景到Redis
        test_event = {
            'type': 'test_scenario',
            'scenario': scenario,
            'timestamp': time.time()
        }
        redis_client.publish('system:test', json.dumps(test_event))
        
        return jsonify({'status': 'success', 'scenario': scenario})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/system-logs')
def get_system_logs():
    """获取系统日志"""
    try:
        log_file = 'data/simulation_logs/system.log'
        if os.path.exists(log_file):
            with open(log_file, 'r') as f:
                logs = f.readlines()[-100:]  # 最后100行
            return jsonify({'logs': logs})
        else:
            return jsonify({'logs': ['日志文件不存在']})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def start_web_server():
    """启动Web服务器"""
    global app_start_time
    app_start_time = time.time()
    
    logger.info("🌐 启动Web仪表板服务器...")
    socketio.run(app, host='0.0.0.0', port=5000, debug=False, allow_unsafe_werkzeug=True)

# WebSocket实时数据推送
def background_data_push():
    """后台数据推送线程"""
    pubsub = redis_client.pubsub()
    pubsub.psubscribe('emergency:*', 'camera:*', 'station:*', 'system:*')
    
    logger.info("📡 启动实时数据推送...")
    
    for message in pubsub.listen():
        if message['type'] == 'pmessage':
            try:
                channel = message['channel']
                data = message['data']
                
                if channel == 'emergency:plan':
                    # 疏散计划更新
                    socketio.emit('data_update', {
                        'channel': channel,
                        'type': 'evacuation_plan',
                        'plan': json.loads(data),
                        'timestamp': time.time()
                    })
                elif channel == 'station:status':
                    # 车站状态更新
                    socketio.emit('data_update', {
                        'channel': channel,
                        'type': 'station_status', 
                        'status': json.loads(data),
                        'timestamp': time.time()
                    })
                elif channel == 'system:test':
                    # 测试事件
                    socketio.emit('data_update', {
                        'channel': channel,
                        'type': 'test_event',
                        'event': json.loads(data),
                        'timestamp': time.time()
                    })
                else:
                    # 其他数据更新
                    socketio.emit('data_update', {
                        'channel': channel,
                        'data': data
                    })
                    
            except Exception as e:
                logger.error(f"WebSocket推送错误: {e}")

# 启动后台线程
data_thread = threading.Thread(target=background_data_push, daemon=True)
data_thread.start()
