# -*- coding: utf-8 -*-
# @Author     : yangkang
from flask import Blueprint,render_template,request,jsonify
from app.api.fund.fund_base import FundBase
from app.api.fund.fund_done import FundDone
from app.api.fund.create_fund_model import CreateFundModel
from app.api.fund.fund_actual_done import CreateFundDone
from app.common.logger import logger
from datetime import datetime

fund_bp = Blueprint('fund',__name__)


# data = (('20231123', '515210', '钢铁ETF', 0, None), ('20231123', '515211', '钢铁ETF1', 0, None), ('20231123', '515212', '钢铁ETF2', 0, None), ('20231123', '515213', '钢铁ETF3', 0, None), ('20231123', '515214', '钢铁ETF4', 0, None))


@fund_bp.route("/fund/etf")
def etf():
    '''主页'''
    today_date = datetime.now().strftime('%Y-%m-%d')
    return render_template('fund/etf.html', today_date=today_date)

@fund_bp.route("/fund/etfactual")
def etfActual():
    '''主页'''
    today_date = datetime.now().strftime('%Y-%m-%d')
    return render_template('fund/etfactual.html', today_date=today_date)

@fund_bp.route("/fund/funddone")
def fund():
    '''主页'''
    return render_template('fund/fund.html')
@fund_bp.route("/fund/fundtrain")
def fundTrain():
    '''主页'''
    today_date = datetime.now().strftime('%Y-%m-%d')
    return render_template('fund/fundtrain.html', today_date=today_date)

@fund_bp.route("/fund/done/query")
def fundDoneQuery():
    '''查询操作数据'''
    date = request.args.get('date')
    code = request.args.get('code')
    rate_code = request.args.get('rate_code')
    page = int(request.args.get('page', 1))  # 默认第一页
    per_page = int(request.args.get('per_page', 10))  # 默认每页10条

    fd = FundDone()
    data = fd.getFundDoneRecords(code)

    filtered_done_data = filterDoneData(data, date, code, rate_code)
    total_count = len(filtered_done_data)
    total_pages = (total_count + per_page - 1) // per_page  # 计算总页数
    paginated_data = filtered_done_data[(page - 1) * per_page: page * per_page]

    print('接口：/fund/done/query,返回：' + str(paginated_data))
    logger.info('接口：/fund/done/query,返回：'+str(paginated_data))

    return jsonify({
        'data': paginated_data,
        'total_pages': total_pages,
        'current_page': page,
        'per_page': per_page,
        'total_count': total_count  # 添加 total_count 字段
    })

def filterDoneData(data, date, code, rate_code):
    # 根据查询条件进行模糊匹配
    return [item for item in data if
            (not date or date in item[1]) and  # 日期在索引1
            (not code or code in item[0]) and  # 代码在索引0
            (not rate_code or rate_code in item[5])]  # 区间在索引5

@fund_bp.route("/fund/done/calculate", methods=['GET', 'POST'])
def calculate():
    '''计算数据'''
    code = request.args.get('code')
    quantity = request.args.get('quantity')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    recalculate = request.args.get('recalculate')

    # 这里可以添加具体的计算逻辑
    # 例如，调用某个函数进行计算
    # result = some_calculation_function(code, start_date, end_date, recalculate)
    params = {
        'code': code,
        'quantity': quantity,
        'start_date': start_date,
        'end_date': end_date,
        'recalculate': recalculate,
        'calculated_data': []  # 示例数据
    }
    print('接口：/fund/done/calculate,请求参数为：' + str(params))
    logger.info('接口：/fund/done/calculate,请求参数为：'+str(params))

    cfm = CreateFundModel()
    result= cfm.createModel(params)

    print('接口：/fund/done/calculate,请求result为：' + str(result))
    logger.info('接口：/fund/done/calculate,请求result为：' + str(result))
    return jsonify(params)

@fund_bp.route("/fund/done/actual/query")
def fundDoneActualQuery():
    '''查询操作数据'''
    date = request.args.get('date')
    code = request.args.get('code')
    rate_code = request.args.get('rate_code')
    page = int(request.args.get('page', 1))  # 默认第一页
    per_page = int(request.args.get('per_page', 10))  # 默认每页10条

    fd = FundDone()
    data = fd.getFundDoneActualRecords(code)

    filtered_done_data = filterDoneActualData(data, date, code, rate_code)
    total_count = len(filtered_done_data)
    total_pages = (total_count + per_page - 1) // per_page  # 计算总页数
    paginated_data = filtered_done_data[(page - 1) * per_page: page * per_page]

    print('接口：/fund/done/actual/query,返回：' + str(paginated_data))
    logger.info('接口：/fund/done/actual/query,返回：'+str(paginated_data))

    return jsonify({
        'data': paginated_data,
        'total_pages': total_pages,
        'current_page': page,
        'per_page': per_page,
        'total_count': total_count  # 添加 total_count 字段
    })

def filterDoneActualData(data, date, code, rate_code):
    # 根据查询条件进行模糊匹配
    return [item for item in data if
            (not date or date in item[1]) and  # 日期在索引1
            (not code or code in item[0]) and  # 代码在索引0
            (not rate_code or rate_code in item[5])]  # 区间在索引5


@fund_bp.route("/fund/done/actual/add", methods=['GET', 'POST'])
def fundDoneActualAdd():
    '''计算数据'''
    code = request.args.get('code')
    price = request.args.get('price')
    bs = request.args.get('bs')
    operation_date = request.args.get('operation_date')
    operation_rate_code = request.args.get('operation_rate_code')
    quantity = request.args.get('quantity')

    # 这里可以添加具体的计算逻辑
    # 例如，调用某个函数进行计算
    # result = some_calculation_function(code, start_date, end_date, recalculate)
    params = {
        'code': code,
        'price': price,
        'bs': bs,
        'operation_date': operation_date,
        'operation_rate_code':operation_rate_code,
        'quantity': quantity
    }
    print('接口：/fund/done/actual/add,请求参数为：' + str(params))
    logger.info('接口：/fund/done/actual/add,请求参数为：'+str(params))
    #
    cfn = CreateFundDone()
    result= cfn.createDoneByRateCode(params)

    print('接口：/fund/done/actual/add,请求result为：' + str(result))
    logger.info('接口：/fund/done/actual/add,请求result为：' + str(result))
    return jsonify(
        {"data": result}
    )


@fund_bp.route("/fund/query")
def fundQuery():
    '''查询数据'''
    date = request.args.get('date')
    type = request.args.get('type')
    code = request.args.get('code')
    fb = FundBase()
    data = fb.get_fund_info(code)

    filtered_data = filterData(data, date, type, code)
    print('接口：/fund/query,返回：' + str(filtered_data))
    logger.info('接口：/fund/query,返回：'+str(filtered_data))

    return jsonify(filtered_data)

def filterData(data, date, type, code):
    # 根据查询条件进行模糊匹配
    return [item for item in data if
            (not date or date in item[0]) and
            (not type or type in item[3]) and
            (not code or code in item[1])]

@fund_bp.route("/fund/done/query/code2")
def fundDoneQueryCode2():
    '''查询操作数据'''
    rate = request.args.get('rate', '0.97-1.01854')  # 默认值为 '0.97-1.01854'
    code = request.args.get('code', '562510')  # 默认值为 '562510'
    fd = FundDone()
    data = list(fd.getFundDoneRecordsCode(code, rate))  # 假设 getFundDoneRecordsCode 接受两个参数
    rate_data = {
        'xDate': [item[0] for item in data],
        'yPrice': [item[1] for item in data],
        'buy_sell': [item[2] for item in data],
        'total_amount': [int(item[3]) for item in data],
        'profit': [int(item[4]) for item in data],
        'total_num': [int(item[5]) for item in data]
    }
    print('接口：/fund/done/query/code,返回：' + str(rate_data))
    logger.info('接口：/fund/done/query/code,返回：' + str(rate_data))
    return jsonify(rate_data)

@fund_bp.route("/fund/done/query/code")
def fundDoneQueryCode():
    '''查询操作数据'''
    rate = request.args.get('rate', '0.97-1.01854')  # 默认值为 '0.97-1.01854'
    code = request.args.get('code', '562510')  # 默认值为 '562510'
    fd = FundDone()
    data = list(fd.getFundDoneRecordsCode(code, rate))  # 假设 getFundDoneRecordsCode 接受两个参数
    rate_data = {
        'xDate': [item[0] for item in data],
        'yPrice': [item[1] for item in data],
        'buy_sell': [item[2] for item in data],
        'total_amount': [int(item[3]) for item in data],
        'profit': [int(item[4]) for item in data],
        'total_num': [int(item[5]) for item in data]
    }
    print('接口：/fund/done/query/code,返回：' + str(rate_data))
    logger.info('接口：/fund/done/query/code,返回：' + str(rate_data))
    return jsonify(rate_data)

@fund_bp.route("/etf/actualdone/query/code")
def etfActualDoneQueryCode():
    '''查询操作数据'''
    rate = request.args.get('rate', '0.97-1.03')  # 默认值为 '0.97-1.01854'
    code = request.args.get('code', '562510')  # 默认值为 '562510'
    fd = CreateFundDone()
    data = list(fd.getFundActualDoneRecordsCode(code, rate))  # 假设 getFundDoneRecordsCode 接受两个参数
    rate_data = {
        'xDate': [item[0] for item in data],
        'yPrice': [item[1] for item in data],
        'buy_sell': [item[2] for item in data],
        'total_amount': [int(item[3]) for item in data],
        'profit': [int(item[4]) for item in data],
        'total_num': [int(item[5]) for item in data]
    }
    print('接口：/etf/actualdone/query/code,返回：' + str(rate_data))
    logger.info('接口：/etf/actualdone/query/code,返回：' + str(rate_data))
    return jsonify(rate_data)