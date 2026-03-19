from flask import Blueprint, render_template, request, jsonify
from app.api.stock.stock_news import StockNews
from app.api.stock.stock_effect import StockEffect
from app.api.stock.news_words import NewsWords
from app.api.stock.stock_expectation_price import StockExpectationPrice
from app.api.stock.create_news_by_keywords import CreateNewsByKeywords
from app.api.stock.add_eastmoney_zixuan_group2 import UpdateZixuan
from app.common.logger import logger
from datetime import datetime

stock_bp = Blueprint('stock', __name__)

@stock_bp.route("/stock/stocknews")
def stock():
    '''主页'''
    return render_template('stock/stocknews.html')

@stock_bp.route("/stock/stockeffect")
def stockEffect():
    '''主页'''
    return render_template('stock/stockeffect.html')

@stock_bp.route("/stock/newswords")
def newsWords():
    '''主页'''
    return render_template('stock/newswords.html')

@stock_bp.route("/stock/stockexpectationprice")
def stockExpectationPrice():
    '''主页'''
    return render_template('stock/stockexpectationprice.html')

@stock_bp.route("/stock/stocknews/query")
def stockNewsQuery():
    '''查询操作数据'''
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')
    title = request.args.get('title')
    content = request.args.get('content')
    page = int(request.args.get('page', 1))  # 默认第一页
    per_page = int(request.args.get('per_page', 10))  # 默认每页10条

    print(start_time)

    # 将 start_time 和 end_time 从 '2025-01-17T00:00' 转换为 '2025-01-17 00:00:00'
    if start_time:
        start_time = datetime.strptime(start_time, '%Y-%m-%dT%H:%M').strftime('%Y-%m-%d %H:%M:%S')
    if end_time:
        end_time = datetime.strptime(end_time, '%Y-%m-%dT%H:%M').strftime('%Y-%m-%d %H:%M:%S')

    sn = StockNews()
    data = sn.get_stock_news_recordds(start_time=start_time)

    filtered_done_data = filterDoneData(data, start_time, end_time, title, content)
    total_count = len(filtered_done_data)
    total_pages = (total_count + per_page - 1) // per_page  # 计算总页数
    paginated_data = filtered_done_data[(page - 1) * per_page: page * per_page]

    print('接口：/stock/stocknews/query,返回：' + str(filtered_done_data))
    logger.info('接口：/stock/stocknews/query,返回：'+str(filtered_done_data))

    return jsonify({
        'data': paginated_data,
        'total_pages': total_pages,
        'current_page': page,
        'per_page': per_page,
        'total_count': total_count  # 添加 total_count 字段
    })

@stock_bp.route("/stock/stockexpectationprice/query")
def stockExpPricesQuery():
    '''查询操作数据'''
    code = request.args.get('code', '').strip()
    groupid = request.args.get('groupid', '11')  # 默认为短线分组
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 10))

    sep = StockExpectationPrice()
    # 调用方法获取数据
    result = sep.test(code,groupid)
    print('接口：/stock/stockexpectationprice/query,返回：' + str(result))
    logger.info('接口：/stock/stockexpectationprice/query,返回：' + str(result))

    # 构造响应数据（支持多 code）
    data = []
    if result:
        for code_key in result:
            data.append({
                'code': code_key,
                'price': result[code_key].get(1),  # 最新价
                'rate': result[code_key].get('rate'),  # 最新涨跌幅
                'price_5day': result[code_key].get(5),
                'price_10day': result[code_key].get(10),
                'price_20day': result[code_key].get(20),
                'price_30day': result[code_key].get(30)
            })
    return jsonify({
        'data': data,
        'current_page': page,
        'total_pages': 1,
        'total_count': len(data)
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


@stock_bp.route("/stock/stockeffect/data")
def stockEffectData():
    '''查询操作数据'''
    se = StockEffect()
    data = list(se.get_stock_effect_data())  # 假设 getFundDoneRecordsCode 接受两个参数
    # data = (('20250220', 524, 908, 120, 106, 26, 1), ('20250219', 477, 808, 52, 117, 22, 2), ('20250218', 295, 537, 24, 56, 31, 19), ('20250217', 338, 719, 35, 111, 68, 5), ('20250214', 292, 574, 27, 86, 35, 6), ('20250213', 255, 525, 27, 73, 39, 2), ('20250212', 320, 598, 125, 92, 30, 0), ('20250211', 284, 508, 77, 82, 36, 0), ('20250210', 239, 437, 102, 132, 26, 0), ('20250207', 207, 399, 69, 93, 47, 1), ('20250206', 188, 355, 44, 99, 27, 0), ('20250205', 154, 290, 25, 86, 33, 33), ('20250127', 74, 248, 11, 50, 25, 39), ('20250124', 166, 362, 26, 75, 12, 21), ('20250123', 137, 313, 13, 49, 43, 20), ('20250122', 131, 321, 45, 48, 20, 24), ('20250121', 109, 310, 32, 55, 33, 19), ('20250120', 81, 278, 31, 79, 40, 19), ('20250117', 73, 226, 33, 66, 24, 12), ('20250116', 56, 195, 13, 81, 34, 4), ('20250115', 77, 158, 17, 74, 34, 8), ('20250114', 42, 194, 2, 147, 34, 0), ('20250113', 7, 108, 6, 55, 20, 30), ('20250110', 30, 108, 7, 47, 47, 45), ('20250109', 63, 153, 29, 94, 23, 5), ('20250108', 37, 164, 15, 0, 0, 0), ('20250107', 17, 153, 12, 0, 0, 0), ('20250106', 14, 120, 0, 0, 0, 0), ('20250103', 51, 119, 2, 0, 0, 0))
    effect_data = {
        #regular_nums,codes_nums,tenstar_nums,raise_limit_nums,even_raise_limit_nums,down_limit_nums
        'xDate': [item[0] for item in data],
        'regular_nums': [item[1] for item in data],
        'codes_nums': [item[2] for item in data],
        'tenstar_nums': [item[3] for item in data],
        'raise_limit_nums': [item[4] for item in data],
        'even_raise_limit_nums': [item[5] for item in data],
        'down_limit_nums': [item[6] for item in data],
        'up_rate_nums': [item[7] for item in data],
        'ping_rate_nums': [item[8] for item in data],
        'down_rate_nums': [item[9] for item in data],
        'hu_all_day': [item[10] for item in data],
        'shen_all_day': [item[11] for item in data],
        'hs_all_day': [item[12] for item in data]
    }
    print('接口：/stock/stockeffect/data,返回：' + str(effect_data))
    logger.info('接口：/stock/stockeffect/data,返回：' + str(effect_data))
    return jsonify(effect_data)


@stock_bp.route("/stock/newswords/querybf")
def newsWordsQuerybf():
    '''查询操作数据'''
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')
    page = int(request.args.get('page', 1))  # 默认第一页
    per_page = int(request.args.get('per_page', 10))  # 默认每页10条

    # 将 start_time 和 end_time 从 '2025-01-17T00:00' 转换为 '2025-01-17 00:00:00'
    if start_time:
        start_time = datetime.strptime(start_time, '%Y-%m-%dT%H:%M').strftime('%Y-%m-%d %H:%M:%S')
    if end_time:
        end_time = datetime.strptime(end_time, '%Y-%m-%dT%H:%M').strftime('%Y-%m-%d %H:%M:%S')

    nw = NewsWords()
    data = nw.get_stock_news_words(start_time=start_time)
    # print(data)

    filtered_done_data = data
    total_count = len(filtered_done_data)
    total_pages = (total_count + per_page - 1) // per_page  # 计算总页数
    paginated_data = filtered_done_data[(page - 1) * per_page: page * per_page]

    print('接口：/stock/newswords/query,返回：' + str(filtered_done_data))
    logger.info('接口：/stock/newswords/query,返回：' + str(filtered_done_data))

    return jsonify({
        'data': paginated_data,
        'total_pages': total_pages,
        'current_page': page,
        'per_page': per_page,
        'total_count': total_count  # 添加 total_count 字段
    })


@stock_bp.route("/stock/newswords/query")
def newsWordsQuery():
    '''查询操作数据'''
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')
    page = int(request.args.get('page', 1))  # 默认第一页
    per_page = int(request.args.get('per_page', 10))  # 默认每页10条

    # 将 start_time 和 end_time 从 '2025-01-17T00:00' 转换为 '2025-01-17 00:00:00'
    if start_time:
        start_time = datetime.strptime(start_time, '%Y-%m-%dT%H:%M').strftime('%Y-%m-%d %H:%M:%S')
    if end_time:
        end_time = datetime.strptime(end_time, '%Y-%m-%dT%H:%M').strftime('%Y-%m-%d %H:%M:%S')

    nw = NewsWords()
    data = nw.get_stock_news_words(start_time=start_time)
    # print(data)

    filtered_done_data = data
    total_count = len(filtered_done_data)
    total_pages = (total_count + per_page - 1) // per_page  # 计算总页数
    paginated_data = filtered_done_data[(page - 1) * per_page: page * per_page]

    print('接口：/stock/newswords/query,返回：' + str(filtered_done_data))
    logger.info('接口：/stock/newswords/query,返回：' + str(filtered_done_data))

    return jsonify({
        'data': paginated_data,
        'total_pages': total_pages,
        'current_page': page,
        'per_page': per_page,
        'total_count': total_count  # 添加 total_count 字段
    })
@stock_bp.route("/stock/newswords/insert", methods=['POST'])
def newsWordsInsert():
    '''批量添加过滤词 到newswords表'''
    wordsList = request.get_json()
    logger.info('接口：/stock/newswords/insert,接收：' + str(wordsList))

    nw = NewsWords()
    result = nw.newsWordsInsert(wordsList)

    print('接口：/stock/newswords/insert,返回：' + str(result))
    logger.info('接口：/stock/newswords/insert,返回：' + str(result))

    return jsonify({
        'status': 'success',
        'message': '数据已接收',
        'data': result
    })

@stock_bp.route("/stock/newswords/create/news", methods=['POST'])
def createNewsByWords():
    '''批量添加过滤词 到newswords表'''
    wordsList = request.get_json()
    logger.info('接口：/stock/newswords/create/news,接收：' + str(wordsList))
    # 添加格式转换逻辑
    wordsList = [
        (item['keyword'], int(item['count']))
        for item in wordsList
    ]
    cnbk = CreateNewsByKeywords()
    result = cnbk.createNewsRealTime(wordsList)

    print('接口：/stock/newswords/create/news,返回：' + str(result))
    logger.info('接口：/stock/newswords/create/news,返回：' + str(result))

    return jsonify({
        'status': 'success',
        'message': '数据已接收',
        'data': result
    })


@stock_bp.route("/stock/group/update", methods=['POST'])
def stockGroupUpdate():
    '''更新分组数据'''
    # 从请求体中获取 JSON 数据
    data = request.get_json()
    if not data or "codes" not in data or "groupid" not in data:
        return jsonify({
            'status': 'error',
            'message': '缺少必要参数: codes 或 groupid'
        }), 400

    codes = data.get("codes", [])
    groupid = data.get("groupid", "27")  # 默认为短线分组

    uz = UpdateZixuan()
    # 调用方法获取数据
    result = uz.test(codes,groupid)


    print('接口：/stock/stockexpectationprice/query,返回：' + str(result))
    logger.info('接口：/stock/stockexpectationprice/query,返回：' + str(result))

    return jsonify(result)


