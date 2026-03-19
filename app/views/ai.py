from flask import Blueprint, render_template, request, jsonify
from app.api.ai.deepseek_chat import DeepSeekChat
from app.api.ai.qwen import Qwen
from app.common.logger import logger
from datetime import datetime
from flask import Response

ai_bp = Blueprint('ai', __name__)

@ai_bp.route("/ai/deepseekchat")
def deepseek():
    '''主页'''
    return render_template('ai/deepseek.html')

@ai_bp.route("/ai/deepseekchat/chat", methods=['POST'])
def deepseek_chat():
    '''处理聊天消息'''
    data = request.get_json()
    message = data.get('message', '')
    logger.info('deepseek接口请求问题：'+str(message))

    # 这里可以调用 DeepSeekChat 类或其他逻辑来处理消息
    dsc = DeepSeekChat()
    response_content, error_message = dsc.process_message(message)  # 假设 DeepSeekChat 类有一个 process_message 方法
    print('接口：/stock/stocknews/query,返回response_content：'+str(response_content)+'返回error_message：'+str(error_message))
    logger.info('接口：/stock/stocknews/query,返回response_content：'+str(response_content)+'返回error_message：'+str(error_message))
    if error_message:
        return jsonify({
            'error': error_message
        }), 400  # 返回400状态码表示客户端错误

    return jsonify({
        'response': response_content
    })
def filterDoneData(data, start_time, end_time, title, content):
    # 将 start_time 和 end_time 转换为 datetime 对象
    start_time_dt = datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S') if start_time else None
    end_time_dt = datetime.strptime(end_time, '%Y-%m-%d %H:%M:%S') if end_time else None

    # 根据查询条件进行模糊匹配
    filtered_data = []
    for item in data:
        item_show_time = datetime.strptime(item[0], '%Y-%m-%d %H:%M:%S')
        if (not start_time_dt or start_time_dt <= item_show_time) and (not end_time_dt or item_show_time <= end_time_dt) and \
           (not title or title.lower() in item[1].lower()) and (not content or content.lower() in item[2].lower()):
            filtered_data.append(item)
    return filtered_data



@ai_bp.route("/ai/qwenreasoning")
def qwen():
    '''主页'''
    return render_template('ai/qwen.html')

@ai_bp.route("/ai/qwenreasoning/chat", methods=['POST'])
def qwen_chat():
    data = request.get_json()
    message = data.get('message', '')
    logger.info(f'Qwen接口请求问题：{message}')
    print(f'Qwen接口请求问题：{message}')

    try:
        qw = Qwen()
        # 创建流式响应
        return Response(qw.qwen_reasoning(message),
                      mimetype='text/event-stream',
                      headers={'X-Accel-Buffering': 'no'})
    except Exception as e:
        logger.error(f"Qwen接口异常：{str(e)}")
        print(f"Qwen接口异常：{str(e)}")
        return jsonify({'error': str(e)}), 500
def filterDoneDataQwen(data, start_time, end_time, title, content):
    # 将 start_time 和 end_time 转换为 datetime 对象
    start_time_dt = datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S') if start_time else None
    end_time_dt = datetime.strptime(end_time, '%Y-%m-%d %H:%M:%S') if end_time else None

    # 根据查询条件进行模糊匹配
    filtered_data = []
    for item in data:
        item_show_time = datetime.strptime(item[0], '%Y-%m-%d %H:%M:%S')
        if (not start_time_dt or start_time_dt <= item_show_time) and (not end_time_dt or item_show_time <= end_time_dt) and \
           (not title or title.lower() in item[1].lower()) and (not content or content.lower() in item[2].lower()):
            filtered_data.append(item)
    return filtered_data