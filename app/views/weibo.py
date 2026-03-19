from flask import Blueprint, render_template, request, jsonify
from app.api.weibo.hot_search_entertainment import HotSearchEntertainment
from app.api.stock.stock_effect import StockEffect
from app.api.stock.news_words import NewsWords
from app.api.stock.create_news_by_keywords import CreateNewsByKeywords
from app.common.logger import logger
from datetime import datetime

weibo_bp = Blueprint('weibo', __name__)

@weibo_bp.route("/weibo/hotsearchentertainment")
def newsWords():
    '''主页'''
    return render_template('news/hotsearchentertainment.html')

@weibo_bp.route("/weibo/hotsearchentertainment/query")
def weiboHotSearchEntertainment():
    '''查询操作数据'''
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')
    page = int(request.args.get('page', 1))  # 默认第一页
    per_page = int(request.args.get('per_page', 20))  # 默认每页10条

    print(start_time)

    # 将 start_time 和 end_time 从 '2025-01-17T00:00' 转换为 '2025-01-17 00:00:00'
    if start_time:
        start_time = datetime.strptime(start_time, '%Y-%m-%dT%H:%M').strftime('%Y-%m-%d %H:%M:%S')
    if end_time:
        end_time = datetime.strptime(end_time, '%Y-%m-%dT%H:%M').strftime('%Y-%m-%d %H:%M:%S')

    hse = HotSearchEntertainment()
    data = hse.getWeiboHotSearchEntertainment(start_time=start_time)

    filtered_done_data = filterDoneData(data, start_time, end_time)
    total_count = len(filtered_done_data)
    total_pages = (total_count + per_page - 1) // per_page  # 计算总页数
    paginated_data = filtered_done_data[(page - 1) * per_page: page * per_page]

    print('接口：/weibo/hotsearchentertainment/query,返回：' + str(filtered_done_data))
    logger.info('接口：/weibo/hotsearchentertainment/query,返回：'+str(filtered_done_data))

    return jsonify({
        'data': paginated_data,
        'total_pages': total_pages,
        'current_page': page,
        'per_page': per_page,
        'total_count': total_count  # 添加 total_count 字段
    })

def filterDoneData(data, start_time, end_time):
    # 将 start_time 和 end_time 转换为 datetime 对象
    start_time_dt = datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S') if start_time else None
    end_time_dt = datetime.strptime(end_time, '%Y-%m-%d %H:%M:%S') if end_time else None

    # 根据查询条件进行模糊匹配
    filtered_data = []
    for item in data:
        item_show_time = datetime.strptime(item[0], '%Y-%m-%d %H:%M:%S')
        if (not start_time_dt or start_time_dt <= item_show_time) and (not end_time_dt or item_show_time <= end_time_dt):
            filtered_data.append(item)
    return filtered_data


@weibo_bp.route("/weibo/words/create/news", methods=['POST'])
def createNewsByWords():
    '''批量添加过滤词 到newswords表'''
    wordsList = request.get_json()
    logger.info('接口：/weibo/words/create/news,接收：' + str(wordsList))
    # 添加格式转换逻辑
    wordsList = [
        (item['keyword'], item['category'])
        for item in wordsList
    ]
    hse = HotSearchEntertainment()
    result = hse.createNewsByWords(wordsList)

    print('接口：/weibo/words/create/news,返回：' + str(result))
    logger.info('接口：/weibo/words/create/news,返回：' + str(result))

    return jsonify({
        'status': 'success',
        'message': '数据已接收',
        'data': result
    })
