# -*- coding: utf-8 -*-
# @Author     : yangkang
import sys, os
import akshare as ak


sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append('/opt/project/stock')
import time
import chinese_calendar
from app.common.db import DB
from app.config.db_conf import DATABASES
from app.config.env_conf import SZ_INFO
from app.common import utils
import openpyxl, requests, datetime
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
from app.common.logger import logger
import ast
import json
import random

matplotlib.rc("font", family='STXINGKA')


def get_all_code():
    '''1根据sql语句，查询所有代码，2返回list'''
    sql = f"""select code,secid,code_no,name,cycle_data,cycle_week_data from stockbase order by code_no desc;"""
    db = DB(DATABASES["stock"])
    db.connect("stock")
    dbData = db.query(sql)
    assert dbData["status"] == True, "查询数据库失败"
    db.close()
    return dbData["data"]

def get_all_code_new():
    '''1根据sql语句，查询所有代码，2返回list'''
    sql = f"""select code,secid,code_no,name from stockbase order by code_no desc;"""
    db = DB(DATABASES["stock"])
    db.connect("stock")
    dbData = db.query(sql)
    assert dbData["status"] == True, "查询数据库失败"
    db.close()
    return dbData["data"]

def getStockBasecodes():
    '''1根据sql语句，查询所有代码，2返回list'''
    sql = f"""select code,secid,code_no,name from stockbase order by code_no desc;"""
    db = DB(DATABASES["stock"])
    db.connect("stock")
    dbData = db.query(sql)
    assert dbData["status"] == True, "查询数据库失败"
    db.close()
    return dbData["data"]

def get_some_code(index,num):
    '''1根据sql语句，查询所有代码，2返回list'''
    # sql = f"""select code,secid,code_no,name,cycle_data,cycle_week_data from stockbase where code_no > {index} and code_no <= {index+num} order by code_no;"""
    sql = f"""select code,secid,code_no,name,cycle_data,cycle_week_data from stockbase order by code_no  limit {index},{num};"""
    db = DB(DATABASES["stock"])
    db.connect("stock")
    dbData = db.query(sql)
    assert dbData["status"] == True, "查询数据库失败"
    db.close()
    return dbData["data"]

def check_code_exist_stockinfo(date):
    '''1根据sql语句，查询所有代码，2返回list'''
    try:
        # sql = f"""select code,secid,code_no,name,cycle_data,cycle_week_data from stockbase where code_no > {index} and code_no <= {index+num} order by code_no;"""
        sql = f"""SELECT code FROM stock.stockinfo WHERE date ='{date}'"""
        db = DB(DATABASES["stock"])
        db.connect("stock")
        dbData = db.query(sql)
        assert dbData["status"] == True, "查询数据库失败"
        db.close()
        return dbData["data"]
    except Exception as e:
        print(e)

def stock_need_update(date):
    '''  '''
    try:
        sql = f"""SELECT code FROM stock.stockinfo{date[:6]} WHERE date ='{date}'  and price_5day is NOT NULL"""
        db = DB(DATABASES["stock"])
        db.connect("stock")
        dbData = db.query(sql)
        assert dbData["status"] == True, "查询数据库失败"
        db.close()
        return dbData["data"]
    except Exception as e:
        print(e)


def update_cycle_data(code,date,stockinfo_second_date):
    """ 手动更新 历史数据  base表  cycle_data\cycle_week_data """
    try:
        code_no = code[0]
        # 安全地将字符串转换为列表
        cycle_data = ast.literal_eval(code[4])
        cycle_week_data = ast.literal_eval(code[5])

        # 当cycle_data的最后一条数据的日期是'2025-10-28'
        max_date_data = cycle_data[-1]
        max_date = max_date_data.split(",")[0]

        if max_date != '2025-10-30':
            # price = get_price_by_date(code_no,date)[0][0]
            # now_data = f"2025-10-30,0.01,{price}"
            # cycle_data.append(now_data)
            #
            # now_week_data = f"2025-10-30,0.01,{price}"
            # cycle_week_data[-1] = now_week_data

            # 获取当前code的历史日周期数据  周周期数据
            # 获取当前code的历史日周期数据  周周期数据

            try:
                day_history = get_stock_daily_history(code[1], date)
            except Exception as e:
                # 如果获取日线数据失败，则保留源数据
                day_history = cycle_data
                print(f"获取{code[1]}日线历史数据失败，保留原有数据: {str(e)}")

            try:
                week_history = get_stock_weekly_history(code[1])
            except Exception as e:
                # 如果获取周线数据失败，则保留源数据
                week_history = cycle_week_data
                print(f"获取{code[1]}周线历史数据失败，保留原有数据: {str(e)}")

            # 将日周期数据更新至stockbase表中的cycle_data字段中
            update_stockbase_cycle_data(code[1], day_history, week_history)

            # 更新
            # update_cycle_by_date(code_no,str(cycle_data),str(cycle_week_data))
            # print(f"更新{code_no}的周期数据成功")

    except Exception as e:
        print(e)

def get_price_by_date(code,date):
    """  """
    try:
        sql = f"""SELECT price from stockinfo202510
            where date = '{date}' and code = '{code}' """
        db = DB(DATABASES["stock"])
        db.connect("stock")
        dbData = db.query(sql)
        assert dbData["status"] == True, "查询数据库失败"
        db.close()
        return dbData["data"]
    except Exception as e:
        print(e)

def update_cycle_by_date(code,cycle_data,cycle_week_data):
    """  """
    try:
        # 转义单引号，避免SQL语法错误
        escaped_cycle_data = cycle_data.replace("'", "\\'")
        escaped_cycle_week_data = cycle_week_data.replace("'", "\\'")

        sql = f"""update stock.stockbase set 
                    cycle_data = '{escaped_cycle_data}',
                    cycle_week_data = '{escaped_cycle_week_data}'
                    where code = '{code}' """
        db = DB(DATABASES["stock"])
        db.connect("stock")
        dbData = db.update(sql)
        assert dbData["status"] == True, "查询数据库失败"
        db.close()
        return dbData["data"]
    except Exception as e:
        print(e)

def get_code_nums():
    '''1根据sql语句，查询所有代码，2返回list'''
    sql = f"""SELECT COUNT(*) from stock.stockbase;"""
    db = DB(DATABASES["stock"])
    db.connect("stock")
    dbData = db.query(sql)
    assert dbData["status"] == True, "查询数据库失败"
    db.close()
    return dbData["data"]

def get_data_fromDB(sql):
    '''1根据sql语句，查询所有代码，2返回list'''
    # sql = f"""select code from stockbase;"""
    db = DB(DATABASES["stock"])
    db.connect("stock")
    dbData = db.query(sql)
    assert dbData["status"] == True, "查询数据库失败"
    db.close()
    return dbData["data"]

def get_latest_date():
    try:
        sql = f"""SELECT date from stock.stockinfo s group by date order by date desc limit 1,1"""
        db = DB(DATABASES["stock"])
        db.connect("stock")
        dbData = db.query(sql)
        assert dbData["status"] == True, "查询数据库失败"
        db.close()
        return dbData["data"]
    except Exception as e:
        print(e)


def get_latest_date_new(businessDate):
    """
    帮我修改sql，要求： 1之前所有数据统一放在stockinfo表中，现在根据月份分表存数据；
     2现在导致，如果是每月的第一天时，查历史数据则根据当前表查不到前一日的数据；
     3期望：如果当月的表（如：stockinfo202510)中的code只有一条数据，则从上一个月的表（如：stockinfo202509)中取对应code的最后一条数据；
     4stockinfo202510和stockinfo202509的表结构完全一致；
    :param businessDate:
    :return:
    """
    try:
        current_table = f"stock.stockinfo{businessDate[:6]}"
        # 检查当前月份表中数据条数
        count_sql = f"""SELECT COUNT(*) from {current_table} s where code = '000001'"""
        db = DB(DATABASES["stock"])
        db.connect("stock")
        count_result = db.query(count_sql)

        if count_result["status"] and count_result["data"][0][0] <= 1:
            # 如果当前表中数据不足，则查询上个月的表
            year = int(businessDate[:4])
            month = int(businessDate[4:6])

            # 计算上个月
            if month == 1:
                prev_year = year - 1
                prev_month = 12
            else:
                prev_year = year
                prev_month = month - 1

            # 格式化上个月日期
            prev_month_str = f"{prev_year}{prev_month:02d}"
            previous_table = f"stock.stockinfo{prev_month_str}"

            # 查询上个月表中的最新日期
            sql = f"""SELECT date from {previous_table} s where code = '000001' group by date order by date desc limit 0,1"""
        else:
            # 正常情况，从当前表查询
            sql = f"""SELECT date from {current_table} s where code = '000001' group by date order by date desc limit 1,1"""

        dbData = db.query(sql)
        assert dbData["status"] == True, "查询数据库失败"
        db.close()
        return dbData["data"]
    except Exception as e:
        print(e)
        return None


# def get_latest_date_new_2(businessDate):
#     try:
#         sql = f"""SELECT date from stock.stockinfo{businessDate[:6]} s group by date order by date desc limit 1,1"""
#         db = DB(DATABASES["stock"])
#         db.connect("stock")
#         dbData = db.query(sql)
#         assert dbData["status"] == True, "查询数据库失败"
#         db.close()
#         return dbData["data"]
#     except Exception as e:
#         print(e)
def is_same_week(date_str1, date_str2):
    date1 = datetime.datetime.strptime(date_str1, "%Y-%m-%d")
    date2 = datetime.datetime.strptime(date_str2, "%Y-%m-%d")
    # 比较年份和周数（ISO标准：周从周一开始）
    return date1.isocalendar()[:2] == date2.isocalendar()[:2]

def get_stock_info(secid):
    '''获取个股的详情'''
    # secid = utils.get_secidbycode(code)
    stockData = utils.get_new_price(secid)["data"]
    return stockData

def get_stock_info_from_stockinfo(code,businessDate):
    '''获取个股的详情'''
    sql = f"""SELECT code,price from stock.stockinfo{businessDate[:6]} where code = '{code}' and date = '{businessDate}';"""
    db = DB(DATABASES["stock"])
    db.connect("stock")
    dbData = db.query(sql)
    assert dbData["status"] == True, "查询数据库失败"
    db.close()
    return dbData["data"]


def get_stock_info_history_date(secid, historyDate):
    '''获取个股  历史某天的详情'''
    '''1、获取个股日线数据，'''
    url = "http://push2his.eastmoney.com/api/qt/stock/kline/get"
    params = {
        "fields1": "f1,f2,f3,f4,f5,f6",
        # "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f116",
        "fields2": "f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f57,f60,f71,f116,f117,f161,f168,f169,f170",
        # f42,f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f55,f57,f58,f60,f71,f92,f116,f117,f161,f164,f167,f168,f169,f170,f171
        "ut": "7eea3edcaed734bea9cbfc24409ed989",
        "klt": "101",  # 日线
        "fqt": "0",
        "secid": secid,
        "beg": historyDate,  # 开始日期
        "end": historyDate,  # 结束日期
        "_": "1623766962675",
    }
    rep = requests.get(url, params=params).json()["data"]["klines"]
    print(rep)
    return rep

    # stockData = utils.get_new_price(secid)["data"]
    # return stockData


def update_stockbase_cycle_data(code, day_history,week_history):
    '''将日周期数据更新至stockbase表中的cycle_data字段中'''
    try:
        day_history = str(day_history).replace("'", "\"")
        week_history = str(week_history).replace("'", "\"")
        sql = f"""update stockbase set cycle_data = '{day_history}',cycle_week_data = '{week_history}' where secid = '{code}';"""
        db = DB(DATABASES["stock"])
        db.connect("stock")
        dbData = db.update(sql)
        db.commit()
        db.close()
        logger.info(f"更新{code}日周期数据成功")
        print(f"更新{code}日周期数据成功")
        return dbData
    except Exception as e:
        print(e)


def get_stock_daily_history(secid, date):
    '''1、获取个股日线数据，
    klt值的对应关系：
        1--当日的分时--共240
        5--近32日的5分图--共1536
        15--近32日的15分图--共512
        30--近32日的30分图--共256
        60--近32日的60分图--共128
        101--近多少日的日线图--
        102--周线
        103--月线
        104--季线
        105--年线
        106--
        120--120分钟线
    '''
    url = "http://push2his.eastmoney.com/api/qt/stock/kline/get"
    params = {
        "fields1": "f1,f2,f3,f4,f5,f6",
        "fields2": "f51,f52,f53",
        # f52：开盘价，f53:收盘价
        # ,f54,f55,f56,f57,f58,f59,f60,f61,f116
        # f42,f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f55,f57,f58,f60,f71,f92,f116,f117,f161,f164,f167,f168,f169,f170,f171
        "ut": "7eea3edcaed734bea9cbfc24409ed989",
        "klt": "101",  # 日线
        "fqt": "0",
        "secid": secid,
        "beg": str(int(date) - 20000),  # 开始日期
        "end": date,  # 结束日期
        "_": "1623766962675",
    }
    rep = requests.get(url, params=params).json()["data"]["klines"]
    return rep

def get_akshare_stock_daily_history(secid, date):
    '''1、获取个股日线数据，'''
    try:
        stock_zh_a_hist_df = ak.stock_zh_a_hist(symbol="000001", period="daily", start_date="20170301",
                                                end_date='20240528', adjust="")
        print(stock_zh_a_hist_df)
    except Exception as e:
        print(e)


def get_akshare_stock_daily_history_sina(secid, date):
    ''' 通过新浪财经接口获取股票历史数据，支持更多字段'''
    try:
        # 根据股票代码判断市场前缀
        if secid.startswith('0') or secid.startswith('3'):
            symbol = f"sz{secid}"  # 深圳证券交易所
        else:
            symbol = f"sh{secid}"  # 上海证券交易所

        # 计算日期范围（近一年数据）
        end_date = datetime.datetime.strptime(date, "%Y%m%d")
        start_date = end_date - datetime.timedelta(days=365)

        # 新浪财经历史数据接口
        url = "http://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData"

        params = {
            "symbol": symbol,
            "scale": "240",
            "datalen": "3",
            "page": "1",
            "ma": [1,5,10,20,30,60],  # 改为"yes"以获取均线数据
            "count": "5,10,20,30"  # 指定计算的均线周期
        }

        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()

        # 新浪财经返回的是JSON格式数据
        if response.text.startswith('('):
            # 处理jsonp格式数据
            data_text = response.text[1:-1]  # 去掉括号
        else:
            data_text = response.text

        data = json.loads(data_text)

        # 解析数据，提取更多字段
        parsed_data = []
        for item in data:
            parsed_item = {
                "date": item.get("day", ""),
                "open": float(item.get("open", 0)),
                "high": float(item.get("high", 0)),
                "low": float(item.get("low", 0)),
                "close": float(item.get("close", 0)),
                "volume": int(item.get("volume", 0)),
                # 如果有其他字段也可以提取
                "ma_price5": item.get("ma_price5", None),  # 5日均线
                "ma_price10": item.get("ma_price10", None),  # 10日均线
                "ma_price20": item.get("ma_price20", None),  # 20日均线
                "ma_price30": item.get("ma_price30", None),  # 30日均线
            }
            parsed_data.append(parsed_item)

        return parsed_data

    except requests.exceptions.RequestException as e:
        print(f"请求新浪财经接口失败: {e}")
        return None
    except json.JSONDecodeError as e:
        print(f"解析JSON数据失败: {e}")
        return None
    except Exception as e:
        print(f"获取新浪财经数据异常: {e}")
        return None


def get_stock_daily_deal(day_history):
    '''1、处理数据返回各日周期价'''
    price_day = {
        "price_5day": 0,
        "price_10day": 0,
        "price_20day": 0,
        "price_30day": 0,
        "price_60day": 0,
        "price_120day": 0,
        "price_250day": 0,
    }
    s, i, lenDayHistory = 0, 0, len(day_history)
    day = [5, 10, 20, 30, 60, 120, 250, 251]
    for d in day_history[-1::-1]:
        i += 1
        close = d.split(",")[2]
        s += float(close)
        if i in day:
            price_day[f"price_{i}day"] = round(s / i, 2)
            if lenDayHistory < day[day.index(i) + 1] or i == 250:
                break
    return price_day


def get_stock_weekly_history(secid):
    '''1、获取个股周线线数据，2、处理数据返回各周周期价'''
    url = "http://push2his.eastmoney.com/api/qt/stock/kline/get"
    params = {
        "fields1": "f1,f2,f3,f4,f5,f6",
        "fields2": "f51,f52,f53",
        #,f54,f55,f56,f57,f58,f59,f60,f61,f116
        # f42,f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f55,f57,f58,f60,f71,f92,f116,f117,f161,f164,f167,f168,f169,f170,f171
        "ut": "7eea3edcaed734bea9cbfc24409ed989",
        "klt": "102",  # 周线
        "fqt": "0",
        "secid": secid,
        "beg": "0",
        "end": "20500000",
        "_": "1623766962675",
    }
    rep = requests.get(url, params=params).json()["data"]["klines"]
    return rep

def get_stock_weekly_history_deal(week_history):
    '''1、获取个股周线线数据，2、处理数据返回各周周期价'''
    # url = "http://push2his.eastmoney.com/api/qt/stock/kline/get"
    # params = {
    #     "fields1": "f1,f2,f3,f4,f5,f6",
    #     "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f116",
    #     # f42,f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f55,f57,f58,f60,f71,f92,f116,f117,f161,f164,f167,f168,f169,f170,f171
    #     "ut": "7eea3edcaed734bea9cbfc24409ed989",
    #     "klt": "102",  # 周线
    #     "fqt": "0",
    #     "secid": secid,
    #     "beg": "0",
    #     "end": "20500000",
    #     "_": "1623766962675",
    # }
    # rep = requests.get(url, params=params).json()["data"]["klines"]

    price_week = {
        "price_5week": 0,
        "price_10week": 0,
        "price_20week": 0,
        "price_30week": 0,
        "price_60week": 0,
        # "price_120week": 0,
    }
    s, i, lenRep = 0, 0, len(week_history)
    week = [60, 61]
    for w in week_history[-1::-1]:
        i += 1
        close = w.split(",")[2]
        s += float(close)
        if i in week:
            price_week[f"price_{i}week"] = round(s / i, 2)
            if lenRep < week[week.index(i) + 1] or i == 60:
                break
    return price_week


def insert_stockinfo(data, date):
    '''1获取今日信息，2将该条数据插入stockinfo表 '''
    sql = f"""insert into stockinfo(code,date,rise_num,rise_rate,exchange_rate,price,price_open,price_close,price_highest,price_lowest,price_average,price_raise_limit,
        price_down_limit,raiseordown_limit,even_raiseordown_limit,trading_vol,business_vol,qrr,total_value,circulation_value,sell,buy,isday_over,price_5day,price_10day,price_20day,
        price_30day,price_60day,price_120day,price_250day,price_5week,price_10week,price_20week,price_30week,price_60week,price_120week,
        sign,after_day1,after_day3,after_day5,after_day10,after_day20,days20_max_rise,defind10,defind11,defind12,defind13,defind14,defind15,defind16,defind17,defind18,last_changed_date,creation_date)
        values('{data['f57']}','{date}','{data['f169'] / 100}','{data['f170'] / 100}','{data['f168'] / 100}','{data['f43'] / 100}','{data['f46'] / 100}','{data['f60'] / 100}','{data['f44'] / 100}',
        '{data['f45'] / 100}','{data['f71'] / 100}','{data['f51'] / 100}','{data['f52'] / 100}','3','3',{data['f47']},'{data['f48']}','{data['f50'] / 100}','{data['f116']}',{data['f117']},'{data['f161']}','{data['f49']}',null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,'{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time()))}');"""
    # dt = utils.insert_data(sql)
    return sql


def insert_history_stockinfo(data, historyDate):
    '''1获取今日信息，2将该条数据插入stockinfo表 '''
    '''f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f57,f60,f71,f116,f117,f161,f168,f169,f170'''
    sql = f"""insert into stockinfo(code,date,rise_num,rise_rate,exchange_rate,price,price_open,price_close,price_highest,price_lowest,price_average,price_raise_limit,
        price_down_limit,raiseordown_limit,even_raiseordown_limit,trading_vol,business_vol,qrr,total_value,circulation_value,sell,buy,isday_over,price_5day,price_10day,price_20day,
        price_30day,price_60day,price_120day,price_250day,price_5week,price_10week,price_20week,price_30week,price_60week,price_120week,
        defind3,defind4,defind5,defind6,defind7,defind8,defind9,defind10,defind11,defind12,defind13,defind14,defind15,defind16,defind17,defind18,last_changed_date,creation_date)
        values('{data['f57']}','{historyDate}','{data['f169'] / 100}','{data['f170'] / 100}','{data['f168'] / 100}','{data['f43'] / 100}','{data['f46'] / 100}','{data['f60'] / 100}','{data['f44'] / 100}',
        '{data['f45'] / 100}','{data['f71'] / 100}','{data['f51'] / 100}','{data['f52'] / 100}','3','3',{data['f47']},'{data['f48']}','{data['f50'] / 100}','{data['f116']}',{data['f117']},'{data['f161']}','{data['f49']}',null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,'{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time()))}');"""
    # dt = utils.insert_data(sql)
    print(sql)
    return sql


def update_stockinfo(data, day_history,week_history, date):
    '''1获取今日信息，2将该条数据更新  stockinfo表 '''
    # # 1 获取今日数据
    # data = get_stock_info(secid)
    # 2 根据历史数据 计算日--周期价格
    price_day = get_stock_daily_deal(day_history)
    # 3 根据历史数据 计算周--周期价格
    price_week = get_stock_weekly_history_deal(week_history)
    # sql = f"""update stockinfo set rise_num='{data['f169'] / 100}',rise_rate='{data['f170'] / 100}',exchange_rate='{data['f168'] / 100}',price='{data['f43'] / 100}',price_open='{data['f46'] / 100}',price_close='{data['f60'] / 100}',price_highest='{data['f44'] / 100}',price_lowest='{data['f45'] / 100}',price_average='{data['f71'] / 100}',price_raise_limit='{data['f51'] / 100}',price_down_limit='{data['f52'] / 100}',trading_vol='{data['f47']}',business_vol='{data['f48']}',qrr='{data['f50'] / 100}',total_value='{data['f116']}',circulation_value='{data['f117']}',sell='{data['f161']}',buy='{data['f49']}',price_5day={price_day['price_5day']},price_10day={price_day['price_10day']},price_20day={price_day['price_20day']},price_30day={price_day['price_30day']},price_60day={price_day['price_60day']},price_120day={price_day['price_120day']},price_250day={price_day['price_250day']},price_5week={price_week['price_5week']},price_10week={price_week['price_10week']},price_20week={price_week['price_20week']},price_30week={price_week['price_30week']},price_60week={price_week['price_60week']} where code = '{data['f57']}' and date = '{utils.get_current_datetime()[:8]}';"""
    # sql = f"""update stockinfo set rise_num='{data['f169'] / 100}',rise_rate='{data['f170'] / 100}',exchange_rate='{data['f168'] / 100}',price='{data['f43'] / 100}',price_open='{data['f46'] / 100}',price_close='{data['f60'] / 100}',price_highest='{data['f44'] / 100}',price_lowest='{data['f45'] / 100}',price_average='{data['f71'] / 100}',price_raise_limit='{data['f51'] / 100}',price_down_limit='{data['f52'] / 100}',trading_vol='{data['f47']}',business_vol='{data['f48']}',qrr='{data['f50'] / 100}',total_value='{data['f116']}',circulation_value='{data['f117']}',sell='{data['f161']}',buy='{data['f49']}',price_5day={price_day['price_5day']},price_10day={price_day['price_10day']},price_20day={price_day['price_20day']},price_30day={price_day['price_30day']},price_60day={price_day['price_60day']},price_120day={price_day['price_120day']},price_250day={price_day['price_250day']},price_5week={price_week['price_5week']},price_10week={price_week['price_10week']},price_20week={price_week['price_20week']},price_30week={price_week['price_30week']},price_60week={price_week['price_60week']},last_changed_date='{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time()))}' where code = '{data['f57']}' and date = '{date}';"""
    # 限流后，第一版改动  直接插入stockinfo表
    sql = f"""INSERT INTO stockinfo (
    code, date, rise_num, rise_rate, exchange_rate, price, price_open,
    price_close, price_highest, price_lowest, price_average, price_raise_limit,
    price_down_limit, trading_vol, business_vol, qrr, total_value, circulation_value,
    sell, buy, price_5day, price_10day, price_20day, price_30day, price_60day,
    price_120day, price_250day, price_5week, price_10week, price_20week,
    price_30week, price_60week, last_changed_date
) VALUES (
    '{data['f57']}', '{date}', '{data['f169'] / 100}', '{data['f170'] / 100}',
    '{data['f168'] / 100}', '{data['f43'] / 100}', '{data['f46'] / 100}',
    '{data['f60'] / 100}', '{data['f44'] / 100}', '{data['f45'] / 100}',
    '{data['f71'] / 100}', '{data['f51'] / 100}', '{data['f52'] / 100}',
    '{data['f47']}', '{data['f48']}', '{data['f50'] / 100}', '{data['f116']}',
    '{data['f117']}', '{data['f161']}', '{data['f49']}', {price_day['price_5day']},
    {price_day['price_10day']}, {price_day['price_20day']}, {price_day['price_30day']},
    {price_day['price_60day']}, {price_day['price_120day']}, {price_day['price_250day']},
    {price_week['price_5week']}, {price_week['price_10week']}, {price_week['price_20week']},
    {price_week['price_30week']}, {price_week['price_60week']},
    '{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time()))}'
)
ON DUPLICATE KEY UPDATE
    rise_num = VALUES(rise_num),
    rise_rate = VALUES(rise_rate),
    exchange_rate = VALUES(exchange_rate),
    price = VALUES(price),
    price_open = VALUES(price_open),
    price_close = VALUES(price_close),
    price_highest = VALUES(price_highest),
    price_lowest = VALUES(price_lowest),
    price_average = VALUES(price_average),
    price_raise_limit = VALUES(price_raise_limit),
    price_down_limit = VALUES(price_down_limit),
    trading_vol = VALUES(trading_vol),
    business_vol = VALUES(business_vol),
    qrr = VALUES(qrr),
    total_value = VALUES(total_value),
    circulation_value = VALUES(circulation_value),
    sell = VALUES(sell),
    buy = VALUES(buy),
    price_5day = VALUES(price_5day),
    price_10day = VALUES(price_10day),
    price_20day = VALUES(price_20day),
    price_30day = VALUES(price_30day),
    price_60day = VALUES(price_60day),
    price_120day = VALUES(price_120day),
    price_250day = VALUES(price_250day),
    price_5week = VALUES(price_5week),
    price_10week = VALUES(price_10week),
    price_20week = VALUES(price_20week),
    price_30week = VALUES(price_30week),
    price_60week = VALUES(price_60week),
    last_changed_date = VALUES(last_changed_date);"""
    # print(sql)
    # dt = utils.update_data(sql)
    return sql


def update_stockinfo_date(data, day_history, week_history, date):
    '''1获取今日信息，2将该条数据更新  stockinfo表 '''
    # # 1 获取今日数据
    # data = get_stock_info(secid)
    # 2 根据历史数据 计算日--周期价格
    price_day = get_stock_daily_deal(day_history)
    # 3 根据历史数据 计算周--周期价格
    price_week = get_stock_weekly_history_deal(week_history)
    sql = f""" UPDATE
            stockinfo{date[:6]}
        SET
            price_5day = {price_day['price_5day']},
            price_10day = {price_day['price_10day']},
            price_20day = {price_day['price_20day']},
            price_30day = {price_day['price_30day']},
            price_60day = {price_day['price_60day']},
            price_120day = {price_day['price_120day']},
            price_250day = {price_day['price_250day']},
            price_60week = {price_week['price_60week']},
            last_changed_date = '{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time()))}'
        where
            code = '{data[0][0]}'
            and date = '{date}' """
    # print(sql)
    # dt = utils.update_data(sql)
    return sql

def update_limit_result(date):
    '''0、更新涨停结果
    1、涨停：更新raiseordown_limit为1，
    2、曾涨停：更新raiseordown_limit为2，
    3、跌停：更新raiseordown_limit为3，
    4、其他：更新raiseordown_limit为0，'''
    try:
        sql = f"""update stockinfo set raiseordown_limit = 
                    case 
                        when price = price_raise_limit and rise_rate > 0 then 1
                        when price_highest = price_raise_limit and price != price_raise_limit then 2
                        when price = price_down_limit and rise_rate < 0 then 3
                        else 0
                    end
                where date = '{date}';"""
        dt = utils.update_data(sql)
        logger.info("更新盘后涨停数据：" + sql + ",\n执行结果" + str(dt))
        print("更新盘后涨停数据：" + sql + ",\n执行结果" + str(dt))
    except Exception as e:
        logger.error("更新盘后涨停数据异常："+str(e))
def check_islimit(date):
    '''1根据获得的数据，判断是不是到达涨跌limit,2更新数据库raiseordown_limit  --  even_raiseordown_limit字段'''
    raisedown = [["price", "price_raise_limit", "raiseordown_limit"],
                 ["price_highest", "price_raise_limit", "even_raiseordown_limit"],
                 ["price", "price_down_limit", "raiseordown_limit"],
                 ["price_lowest", "price_down_limit", "even_raiseordown_limit"]]
    try:
        for rd in raisedown:
            sql = f"""SELECT * from stockinfo where {rd[0]} = {rd[1]} and date = "{date}" and rise_rate != 0;"""
            codeList = get_data_fromDB(sql)
            utils.printLog("查询SQL：" + sql + ",\n执行结果" + str(codeList))
            codes = []
            for cl in codeList:
                codes.append(cl[1])
            str_codes = f"{codes}"
            sql_update = f"""update stockinfo set {rd[2]} = 1,last_changed_date='{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time()))}' where date = "{date}" and code in ({str_codes[1:-1]}) ;"""
            dt = utils.update_data(sql_update)
            utils.printLog("更新盘后数据：" + sql_update + ",\n执行结果" + str(dt))
    except Exception as e:
        utils.printLog(str(e))


# 周线,cycleType=33 为周线
# GET /api/market/ssjjhq/getHistoryData?random=0.010521764076776519&cycleType=33&marketId=1&code=300098 HTTP/1.1
def getWeekData(code):
    '''1获取60周价，2判断排除不符合条件的'''
    url = f"{SZ_INFO['url']}/api/market/ssjjhq/getHistoryData?cycleType=33&marketId=1&code={code}"
    rep = utils.get_param(url=url)
    # 接收为一个list，套list,里层list为：每周的周数据{收盘日期-开盘价-收盘价-最低价-最高价-涨跌数-涨幅-成交量-成交额}
    weekdata = rep["data"]["picupdata"]
    if weekdata == None:
        weekdata = [1]
    else:
        # 最新周价
        weekprice_new = float(weekdata[-1][2])
    # 60周总价
    weekpricetotal_60, weekpriceaverage_60 = 0, 0
    if len(weekdata) < 60:
        return weekpriceaverage_60
    else:
        for wd in weekdata[-1:-61:-1]:
            wd = float(wd[2])
            weekpricetotal_60 = round((weekpricetotal_60 + wd), 2)
    # 60周均价
    weekpriceaverage_60 = round(weekpricetotal_60 / 60, 2)
    return weekpriceaverage_60


def export_data(date):
    '''导出数据  至Excel'''
    # sql = f"""select code from stockinfo where date = '{date}' and circulation_value <30000000000 and code not in (SELECT st1.code from stockbase st1 where name like '%ST%') and price_120day >= price_250day and price_60day >= price_120day and price_30day >= price_60day and price_20day >= price_30day and price_10day >= price_20day and price_5day >= price_10day and price >= price_20day and price >= price_60week"""
    sql = f"""select code from stockinfo where date = '{date}' and circulation_value <30000000000 and code not in (SELECT st1.code from stockbase st1 where name like '%ST%') and price_60day >= price_250day and price_30day >= price_120day and price_20day >= price_60day and price_10day >= price_30day and price_5day >= price_20day and price >= price_20day and price >= price_60week;"""
    data = get_data_fromDB(sql)
    wb = openpyxl.Workbook()
    wl = wb.active
    for i in range(len(data)):
        # 横向排列
        wl.cell(1, i + 1, value=data[i][0]).data_type = "str"
        # # 纵向排列
        # wl.cell(i + 1, 1).value = data[i][0]
    # wb.save("../code/codes.xlsx")
    wb.save("D:\work\pythonProject\stock\sto\data\codes\codes.xlsx")


def export_data_linux(date):
    '''导出数据  至Excel'''
    # sql = f"""select code from stockinfo where date = '{date}' and circulation_value <30000000000 and code not in (SELECT st1.code from stockbase st1 where name like '%ST%') and price_120day >= price_250day and price_60day >= price_120day and price_30day >= price_60day and price_20day >= price_30day and price_10day >= price_20day and price_5day >= price_10day and price >= price_20day and price >= price_60week"""
    sql = f"""select code from stockinfo where date = '{date}' and circulation_value <30000000000 and price_60day >= price_250day and price_30day >= price_120day and price_20day >= price_60day and price_10day >= price_30day and price_5day >= price_20day and price >= price_20day and price >= price_60week;"""
    data = get_data_fromDB(sql)
    wb = openpyxl.Workbook()
    wl = wb.active
    for i in range(len(data)):
        # 横向排列
        wl.cell(1, i + 1, value=data[i][0]).data_type = "str"
        # # 纵向排列
        # wl.cell(i + 1, 1).value = data[i][0]
    # wb.save("../code/codes.xlsx")
    wb.save("/opt/project/stock/sto/code/codes.xlsx")
    loginfo.info("导出codes.xlsx`````````````")


def export_five_day_data(date):
    ''''''
    # 查当日  流通<300亿  非st  大于120日  大于60周
    sql_codes = f"""select code from stockinfo where date = '{date}' and circulation_value <30000000000 and price >= price_60week and price >= price_120day;"""
    allCode = get_data_fromDB(sql_codes)
    find_codes = []
    wb = openpyxl.Workbook()
    wl = wb.active
    col = 0
    for i in range(len(allCode)):
        # 查code  最近10日  大于5日
        sql = f"""SELECT count(*) from stockinfo where price > price_5day and id in (select s2.id from (SELECT s1.* from stockinfo s1 where s1.code = '{allCode[i][0]}' order by s1.date desc limit 10) as s2)"""
        data = get_data_fromDB(sql)
        if int(data[0][0]) >= 7:
            find_codes.append(allCode[i][0])
            col += 1
            # wl.cell(1,col,value=allCode[i][0]).data_type = "str"
            wl.cell(1, col, value=allCode[i][0]).number_format = "@"
            print(allCode[i][0])
    wb.save("/opt/project/stock/sto/code/codes_fiveday.xlsx")
    # wb.save("D:\work\pythonProject\stock\sto\code\codes.xlsx")
    loginfo.info("导出codes_fiveday.xlsx`````````````")


def get_stocks_regular_5day(date):
    '''交集'''
    # 当前日期  小于300亿  60日>250日  30日>120日  20日>60日  10日>30日  5日>20日  当前>20日   当前>60周
    sql = f"""select code from stockinfo where date = '{date}' and circulation_value <30000000000 and price_60day >= price_250day and price_30day >= price_120day and price_20day >= price_60day and price_10day >= price_30day and price_5day >= price_20day and price >= price_20day and price >= price_60week;"""
    allCode = get_data_fromDB(sql)
    # print(allCode)
    # print(len(allCode))
    find_codes = {'10': 0, '9': 0, '8': 0, '7': 0, '6': 0, '5': 0, '4': 0, }
    wb = openpyxl.Workbook()
    wl = wb.active
    col = 0
    for i in range(len(allCode)):
        # 查code  最近10日  大于5日  的数量
        sql = f"""SELECT count(*) from stockinfo where price > price_5day and id in (select s2.id from (SELECT s1.* from stockinfo s1 where s1.code = '{allCode[i][0]}' order by s1.date desc limit 10) as s2)"""
        count = get_data_fromDB(sql)[0][0]
        # print(count)
        if count >= 7:
            col += 1
            # wl.cell(1,col,value=allCode[i][0]).data_type = "str"
            wl.cell(1, col, value=allCode[i][0]).number_format = "@"
        if str(count) not in find_codes:
            find_codes[str(count)] = 1
        else:
            find_codes[str(count)] += 1
    print(find_codes)
    wb.save("/opt/project/stock/sto/code/codes_regular_5day.xlsx")
    # wb.save("D:\work\pythonProject\stock\sto\code\codes_regular_5day.xlsx")
    loginfo.info("导出codes_regular_5day.xlsx`````````````")


def insert_history_data(secid):
    '''日期-开盘-收盘-最高-最低-总手-成交额-振幅-涨跌幅-涨跌量-换手率'''
    history_data = get_stock_daily_history(secid)
    for i in range(len(history_data)):
        listA = history_data[i].split(",")
        sql = f"""INSERT INTO stockinfo (`code`, `date`, `rise_num`,
        `rise_rate`, `exchange_rate`, `price`, `price_open`, `price_highest`,
        `price_lowest`,  `trading_vol`, `business_vol`) VALUES ({secid[2:]}, 
        '{listA[0]}', {listA[9]}, {listA[8]},{listA[10]}, {listA[2]},{listA[1]}, 
        {listA[3]}, {listA[4]}, {listA[5]}, {listA[6]});"""
        dt = utils.insert_data(sql)
        print(f"{secid[2:]}--新增--{dt}")
    return history_data


def check_isBusinessTime():
    """判断当天是否是交易日"""
    # 获取现在的时间
    dt = datetime.datetime.now().date()
    # 获取指定的时间
    # dt = datetime.datetime(2022, 4, 30)
    # weekno = datetime.datetime(2022, 4, 30).weekday()
    # print(weekno)
    # 判断是不是工作日
    if chinese_calendar.is_workday(dt):
        if dt.weekday() < 5:
            # print("交易日")
            return True
        else:
            # print("非交易日")
            return False
    else:
        # print("非交易日")
        return False


def check_date_isBusinessTime(date):
    """判断指定日期 是否是交易日"""
    # 判断是不是工作日
    if chinese_calendar.is_workday(date):
        if date.weekday() < 5:
            # print("交易日")
            return True
        else:
            # print("非交易日")
            return False
    else:
        # print("非交易日")
        return False


def calculate_price_by_code(code, yestoday_price_close):
    """
    1-先根据code判断涨跌停的幅度，9开头的[0.7,1.3],688和3开头的[0.8,1.2],其他的[0.9,1.1]
    2-price_raise_limit的计算逻辑为：yestoday_price_close*上限，保留2位小数；
    3-price_down_limit：yestoday_price_close*下限，保留2位小数；
    :param code:
    :param yestoday_price_close:
    :return:
    """
    try:
        # 根据股票代码判断涨跌停幅度
        if code.startswith('9'):
            # 9开头的股票涨跌停幅度为±30%
            upper_limit = 1.3
            lower_limit = 0.7
        elif code.startswith('688') or code.startswith('3'):
            # 688和3开头的股票涨跌停幅度为±20%
            upper_limit = 1.2
            lower_limit = 0.8
        else:
            # 其他股票涨跌停幅度为±10%
            upper_limit = 1.1
            lower_limit = 0.9

        # 计算涨停价和跌停价，保留2位小数
        price_raise_limit = round(yestoday_price_close * upper_limit, 2)
        price_down_limit = round(yestoday_price_close * lower_limit, 2)

        return price_raise_limit, price_down_limit
    except Exception as e:
        logger.error(f"计算股票{code}涨跌停价格时出错: {str(e)}")
        return 0, 0


def stock_zh_a_spot_em() -> pd.DataFrame:
    """东方财富网-沪深京 A 股-实时行情（分页获取所有数据）"""
    try:
        base_url = "http://82.push2.eastmoney.com/api/qt/clist/get"
        all_data = []
        total_pages = 100  # 6000/100=60页

        # 定义正确的列名列表（29个字段）
        field_names = [
            "_", "最新价", "涨跌幅", "涨跌额", "成交量", "成交额", "振幅", "换手率", "市盈率-动态", "量比",
            "5分钟涨跌", "代码", "_", "名称", "最高", "最低", "今开", "昨收", "总市值", "流通市值",
            "涨速", "市净率", "60日涨跌幅", "年初至今涨跌幅", "-", "-", "-", "-", "-"
        ]

        # 最终输出的列名（23列）
        output_columns = [
            "序号", "代码", "名称", "最新价", "涨跌幅", "涨跌额", "成交量", "成交额", "振幅", "最高", "最低", "今开",
            "昨收", "量比", "换手率", "市盈率-动态", "市净率", "总市值", "流通市值", "涨速", "5分钟涨跌", "60日涨跌幅",
            "年初至今涨跌幅"
        ]

        for page in range(1, total_pages + 1):
        # for page in range(1, 2):
            print(f"正在获取第 {page} 页数据")
            params = {
                "pn": str(page),
                "pz": "100",
                "po": "1",
                "np": "1",
                "ut": "bd1d9ddb04089700cf9c27f6f7426281",
                "fltt": "2",
                "invt": "2",
                "fid": "f3",
                "fs": "m:0 t:6,m:0 t:80,m:1 t:2,m:1 t:23,m:0 t:81 s:2048",
                "fields": "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,f24,f25,f22,f11,f62,f128,f136,f115,f152",
                "_": str(int(time.time() * 1000)),  # 使用时间戳防止缓存
            }

            try:
                r = requests.get(base_url, params=params, timeout=10)
                r.raise_for_status()
                data_json = r.json()

                if not data_json.get("data") or not data_json["data"].get("diff"):
                    logger.warning(f"第 {page} 页返回数据为空")
                    # 如果连续几页都为空，则提前结束
                    if page > 5 and len(all_data) == 0:
                        break
                    continue

                # 使用正确的列名创建DataFrame
                temp_df = pd.DataFrame(data_json["data"]["diff"])
                if not temp_df.empty:
                    # 确保列数正确
                    if len(temp_df.columns) == len(field_names):
                        temp_df.columns = field_names
                    else:
                        # 如果列数不匹配，只保留需要的列
                        temp_df = temp_df.iloc[:, :len(field_names)]
                        temp_df.columns = field_names[:len(temp_df.columns)]

                    all_data.append(temp_df)
                    logger.info(f"成功获取第 {page}/{total_pages} 页数据，共 {len(temp_df)} 条记录")

            except requests.exceptions.RequestException as e:
                logger.error(f"第 {page} 页请求失败: {str(e)}")
            except ValueError as e:
                logger.error(f"第 {page} 页JSON解析失败: {str(e)}")
            time.sleep(random.uniform(3, 5))  # 随机暂停3-5秒

        if not all_data:
            return pd.DataFrame(columns=output_columns)

        # 合并所有分页数据
        final_df = pd.concat(all_data, ignore_index=True)

        # 重置索引并添加序号列
        final_df.reset_index(inplace=True)
        final_df["index"] = final_df.index + 1
        final_df.rename(columns={"index": "序号"}, inplace=True)

        # 确保只保留需要的列
        final_df = final_df[output_columns]

        # 类型转换
        numeric_cols = output_columns[3:]
        final_df[numeric_cols] = final_df[numeric_cols].apply(pd.to_numeric, errors='coerce')

        save_to_excel = True
        now_date = datetime.datetime.now().strftime("%Y%m%d")
        excel_path = f"D:\yangkang\stock\data\stockbase\stockbase_data{now_date}.xlsx"
        # 保存到Excel文件
        if save_to_excel:
            try:
                final_df.to_excel(excel_path, index=False)
                logger.info(f"数据已保存到Excel文件: {excel_path}")
            except Exception as e:
                logger.error(f"保存Excel文件失败: {str(e)}")

        logger.info(f"数据获取完成，总计 {len(final_df)} 条记录")
        return final_df
    except Exception as e:
        logger.error(f"获取实时行情数据失败: {str(e)}")
        return pd.DataFrame()


# def stock_zh_a_spot_em() -> pd.DataFrame:
#     """
#     东方财富网-沪深京 A 股-实时行情
#     http://quote.eastmoney.com/center/gridlist.html#hs_a_board
#     :return: 实时行情
#     :rtype: pandas.DataFrame
#     """
#     url = "http://82.push2.eastmoney.com/api/qt/clist/get"
#     params = {
#         "pn": "1", "pz": "50000", "po": "1", "np": "1", "ut": "bd1d9ddb04089700cf9c27f6f7426281",
#         "fltt": "2", "invt": "2", "fid": "f3", "fs": "m:0 t:6,m:0 t:80,m:1 t:2,m:1 t:23,m:0 t:81 s:2048",
#         "fields": "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,f24,f25,f22,f11,f62,f128,f136,f115,f152",
#         "_": "1623833739532",
#     }
#     r = requests.get(url, params=params)
#     data_json = r.json()
#     if not data_json["data"]["diff"]:
#         return pd.DataFrame()
#     temp_df = pd.DataFrame(data_json["data"]["diff"])
#     temp_df.columns = ["_", "最新价", "涨跌幅", "涨跌额", "成交量", "成交额", "振幅", "换手率", "市盈率-动态", "量比",
#                        "5分钟涨跌", "代码", "_", "名称",
#                        "最高", "最低",
#                        "今开", "昨收", "总市值", "流通市值", "涨速", "市净率", "60日涨跌幅", "年初至今涨跌幅", "-", "-",
#                        "-", "-", "-", "-", "-", ]
#     temp_df.reset_index(inplace=True)
#     temp_df["index"] = temp_df.index + 1
#     temp_df.rename(columns={"index": "序号"}, inplace=True)
#     temp_df = temp_df[
#         ["序号", "代码", "名称", "最新价", "涨跌幅", "涨跌额", "成交量", "成交额", "振幅", "最高", "最低", "今开",
#          "昨收",
#          "量比", "换手率", "市盈率-动态", "市净率", "总市值", "流通市值", "涨速", "5分钟涨跌", "60日涨跌幅",
#          "年初至今涨跌幅", ]]
#     temp_df["最新价"] = pd.to_numeric(temp_df["最新价"], errors="coerce")
#     temp_df["涨跌幅"] = pd.to_numeric(temp_df["涨跌幅"], errors="coerce")
#     temp_df["涨跌额"] = pd.to_numeric(temp_df["涨跌额"], errors="coerce")
#     temp_df["成交量"] = pd.to_numeric(temp_df["成交量"], errors="coerce")
#     temp_df["成交额"] = pd.to_numeric(temp_df["成交额"], errors="coerce")
#     temp_df["振幅"] = pd.to_numeric(temp_df["振幅"], errors="coerce")
#     temp_df["最高"] = pd.to_numeric(temp_df["最高"], errors="coerce")
#     temp_df["最低"] = pd.to_numeric(temp_df["最低"], errors="coerce")
#     temp_df["今开"] = pd.to_numeric(temp_df["今开"], errors="coerce")
#     temp_df["昨收"] = pd.to_numeric(temp_df["昨收"], errors="coerce")
#     temp_df["量比"] = pd.to_numeric(temp_df["量比"], errors="coerce")
#     temp_df["换手率"] = pd.to_numeric(temp_df["换手率"], errors="coerce")
#     temp_df["市盈率-动态"] = pd.to_numeric(temp_df["市盈率-动态"], errors="coerce")
#     temp_df["市净率"] = pd.to_numeric(temp_df["市净率"], errors="coerce")
#     temp_df["总市值"] = pd.to_numeric(temp_df["总市值"], errors="coerce")
#     temp_df["流通市值"] = pd.to_numeric(temp_df["流通市值"], errors="coerce")
#     temp_df["涨速"] = pd.to_numeric(temp_df["涨速"], errors="coerce")
#     temp_df["5分钟涨跌"] = pd.to_numeric(temp_df["5分钟涨跌"], errors="coerce")
#     temp_df["60日涨跌幅"] = pd.to_numeric(temp_df["60日涨跌幅"], errors="coerce")
#     temp_df["年初至今涨跌幅"] = pd.to_numeric(temp_df["年初至今涨跌幅"], errors="coerce")
#     return temp_df


def get_all_a_stock_codes() -> set:
    """
    获取当天A股市场所有股票代码集合
    返回: set类型股票代码集合
    """
    url = "http://82.push2.eastmoney.com/api/qt/clist/get"
    params = {
        "pn": "1",
        "pz": "100",  # 足够大的数量覆盖所有A股
        "po": "1",
        # "np": "1",
        "ut": "bd1d9ddb04089700cf9c27f6f7426281",
        "fltt": "2",
        "invt": "2",
        "fid": "f3",
        "fs": "m:0 t:6,m:0 t:80,m:1 t:2,m:1 t:23,m:0 t:81 s:2048",  # 覆盖沪深京A股
        "fields": "f12",  # 只获取股票代码字段
        "_": str(int(time.time() * 1000)),  # 使用当前时间戳防缓存
    }

    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        data_json = r.json()

        # 检查数据有效性
        if not data_json.get("data") or not data_json["data"].get("diff"):
            logger.warning("API返回数据格式异常")
            return set()

        # 提取股票代码集合
        codes = {item["f12"] for item in data_json["data"]["diff"]}
        logger.info(f"成功获取{len(codes)}只A股代码")
        return codes

    except requests.exceptions.RequestException as e:
        logger.error(f"网络请求失败: {str(e)}")
        return set()
    except ValueError as e:
        logger.error(f"JSON解析失败: {str(e)}")
        return set()


def update_stockbase_code_no():
    '''1根据sql语句，查询所有代码，2返回list'''
    sql = f"""select code,secid,code_no,name,id from stock.stockbase order by code;"""
    codeData = utils.get_initial_data(sql)['data']
    for i in range(len(codeData)):
        utils.printLog("第" + str(i + 1) + "条数据：" + str(codeData[i]))
        try:
            if codeData[i][2] is None:
                code_no = i + 1
            elif codeData[i][2] != i + 1:
                code_no = i + 1
            else:
                continue
            sql = f"""UPDATE stock.stockbase SET code_no={code_no} WHERE id={codeData[i][4]};"""
            resData = utils.update_data(sql)
            utils.printLog("更新code_no，更新结果为：" + str(resData) + "，\n更新的SQL为：" + sql)
        except Exception as e:
            utils.printLog(str(e))

def get_stocks_codes(date):
    '''更新stockinfo表的标记'''
    try:
        '''
        sql解释：
        1、查stockinfo表，最近10日的数据，至少有7天的数据中，price大于price_5day的所有code
        2、更新表：收盘价>5日价的天数≥6则为精选，否则为粗选
        3、查询条件：日期、盘子、涨幅、近10日的最高-最低的振幅小于30%
        4、最近10日的数据中，至少有一天的数据中的量比qrr大于2
        '''
        ## WHERE DATE_FORMAT(str_to_date(date, '%Y%m%d'), '%Y-%m-%d') >= CURDATE() - INTERVAL 10 DAY

        # sql = f"""WITH recent_dates AS (
        #             SELECT code, date, price, price_5day, price_highest, price_lowest,
        #                    ROW_NUMBER() OVER (PARTITION BY code ORDER BY date DESC) as rn
        #             FROM stockinfo
        #         ),
        #         code_stats AS (
        #             SELECT code,
        #                    COUNT(CASE WHEN price > price_5day THEN 1 END) AS days_above_5day_avg
        #             FROM recent_dates
        #             WHERE rn <= 10
        #             GROUP BY code
        #         ),
        #         code_rate AS (
        #             SELECT code, MAX(price_highest) AS max_score, MIN(price_lowest) AS min_score,
        #                 CASE
        #                     WHEN MIN(price_lowest) = 0 THEN NULL -- 避免除以零
        #                     ELSE (MAX(price_highest) - MIN(price_lowest)) / NULLIF(MIN(price_lowest), 0)
        #                 END AS mm_rate
        #             FROM recent_dates
        #             WHERE rn <= 10
        #             GROUP BY code
        #         )
        #         UPDATE stockinfo si
        #         left join code_rate cr on si.code=cr.code
        #         left join code_stats cs on cs.code = si.code
        #         set si.sign = case
        #                 when cs.days_above_5day_avg < 7 then 3
        #                 when cs.days_above_5day_avg >= 7 then 2
        #             end
        #         WHERE
        #             si.date = '{date}'
        #             and si.circulation_value <30000000000
        #             and si.price_60day >= si.price_250day
        #             and si.price_30day >= si.price_120day
        #             and si.price_20day >= si.price_60day
        #             and si.price_10day >= si.price_30day
        #             and si.price_5day >= si.price_20day
        #             and si.price >= si.price_20day
        #             and si.price >= si.price_60week
        #             and si.rise_rate > -5
        #             and cr.mm_rate <= 0.5;"""
        sql = f"""WITH recent_dates AS (
                SELECT
                    code,
                    date,
                    price,
                    price_5day,
                    price_highest,
                    price_lowest,
                    qrr,  -- 新增 qrr 字段
                    ROW_NUMBER() OVER (
                        PARTITION BY code
                        ORDER BY STR_TO_DATE(date, '%Y%m%d%H%i%S') DESC
                    ) AS rn
                FROM stockinfo
            ),
            code_stats AS (
                SELECT
                    code,
                    COUNT(CASE WHEN price > price_5day THEN 1 END) AS days_above_5day_avg,
                    COUNT(CASE WHEN qrr > 2 THEN 1 END) AS days_qrr_gt2  -- 新增 qrr > 2 的天数统计
                FROM recent_dates
                WHERE rn <= 10
                GROUP BY code
            ),
            code_rate AS (
                SELECT
                    code,
                    MAX(price_highest) AS max_score,
                    MIN(price_lowest) AS min_score,
                    CASE 
                        WHEN MIN(price_lowest) = 0 THEN NULL
                        ELSE (MAX(price_highest) - MIN(price_lowest)) / NULLIF(MIN(price_lowest), 0)
                    END AS mm_rate
                FROM recent_dates
                WHERE rn <= 10
                GROUP BY code
            )
            UPDATE stockinfo si
                left join code_rate cr on si.code=cr.code 
                left join code_stats cs on cs.code = si.code
                set si.sign = case
                        when cs.days_above_5day_avg < 7 then 3
                        when cs.days_above_5day_avg >= 7 then 2
                    end
                WHERE 
                    si.date = '{date}'
                    AND si.circulation_value < 30000000000
                    AND si.price_60day >= si.price_250day
                    AND si.price_30day >= si.price_120day
                    AND si.price_20day >= si.price_60day
                    AND si.price_10day >= si.price_30day
                    AND si.price_5day >= si.price_20day
                    AND si.price >= si.price_20day
                    AND si.price >= si.price_60week
                    AND si.rise_rate > -5
                    AND cr.mm_rate <= 0.3
                    AND cs.days_qrr_gt2 >= 1; """
        dt = utils.update_data(sql)
        logger.info("更新精选+粗选sql：" + sql + "\n处理结果：" + str(dt))

    except Exception as e:
        logger.error("更新精选+粗选sign标记异常："+str(e))


def get_ten_star(date):
    '''获取十字
    1 allcode临时表：取符合基本条件的code集合；
    2 lastday临时表：取当天的allcode的信息；
    3 secondday临时表：取前一天的allcode的信息；
    4 finaldata临时表：根据上面三个临时表，最终形成一个最终态的数据表；
    5 更新stockinfo表的sign字段，更新条件：今日量比小于昨日量比、今日最低价大于昨日最低价、今日最高价小于昨日最高价、(今日收盘价-今日开盘价)/今日开盘价 的绝对值小于1%
    '''
    try:
        sql = f"""with allcode as (
                select code from stockinfo where date = '{date}' and circulation_value <30000000000
                    and price_30day >= price_250day
                    and price_20day >= price_120day
                    and price_10day >= price_60day
                    and price_5day >= price_30day
                    and price >= price_20day
                    and rise_rate > -3
            ),lastday as (
                select si.* from stockinfo si
                    right join allcode ac on si.code = ac.code 
                    where date = '{date}'
            ),secondday as (
                select si2.* from stockinfo si2
                    right join allcode ac on si2.code = ac.code 
                    where si2.date = (SELECT sib.date from stockinfo sib where sib.code = '000001' order by sib.date desc limit 1,1)
            ),finaldata as (
                select si3.code,
                ld.date as today,ld.price as today_price,ld.qrr as today_qrr,ld.price_open as today_price_open,ld.price_lowest as today_price_lowest,ld.price_highest as today_price_highest,ld.sign as sign,
                sd.date as yesterday,sd.price as yesterday_price,sd.qrr as yesterday_qrr,sd.price_lowest as yesterday_price_lowest,sd.price_highest as yesterday_price_highest
                    from stockinfo si3
                    inner join lastday ld on si3.code = ld.code and si3.date = ld.date
                    inner join secondday sd on si3.code = sd.code 
            )
            UPDATE stockinfo si4 
                set si4.sign = CASE 
                    when si4.sign IS NULL or si4.sign =1 then 1
                    when si4.sign = 2 then 4
                    when si4.sign = 3 then 5
                    when si4.sign = 4 then 4
                    when si4.sign = 5 then 5	
                END
                where
                code in (
                    select fd.code from finaldata fd
                    where
                        fd.today_qrr < fd.yesterday_qrr
                        and today_price_lowest > yesterday_price_lowest
                        and today_price_highest < yesterday_price_highest
                        and ABS((fd.today_price - fd.today_price_open) / NULLIF(fd.today_price_open, 0)) < 0.01
                );"""
        dt = utils.update_data(sql)
        logger.info("更新十字星sql：" + sql + "\n处理结果：" + str(dt))
    except Exception as e:
        logger.error("更新十字星sign标记异常："+str(e))


def update_stockinfo_sign(code, sign, date):
    '''1根据收盘后的数据，获取到不通级别的stock，更新标记：ten:1,regular:2,codes:3'''
    try:
        sql = f"""update stockinfo set sign={sign},last_changed_date='{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time()))}' where code = '{code}' and date = '{date}';"""
        dt = utils.update_data(sql)
        print("更新符合条件的stock标记：" + sql + ",\n执行结果：" + str(dt))
    except Exception as e:
        utils.printLog(str(e))


def insert_make_effect_data(date):
    '''1获取赚钱效应数据，2存入make_effect表
    1精选  sign=2+4
    2粗选  sign=2+3+4+5
    3十字星  sign=1+4+5'''
    try:
        # date = '20241230'
        sql = f"""SELECT
                date,
                SUM(CASE WHEN sign IN (2, 4) THEN 1 ELSE 0 END) AS regular_nums,
                SUM(CASE WHEN sign IN (2, 3, 4, 5) THEN 1 ELSE 0 END) AS codes_nums,
                SUM(CASE WHEN sign IN (1, 4, 5) THEN 1 ELSE 0 END) AS tenstar_nums,
                COUNT(CASE WHEN raiseordown_limit = 1 THEN 1 END) AS raise_limit_nums,
                COUNT(CASE WHEN raiseordown_limit = 2 THEN 1 END) AS even_raise_limit_nums,
                COUNT(CASE WHEN raiseordown_limit = 3 THEN 1 END) AS down_limit_nums,
                COUNT(CASE WHEN rise_rate > 0 THEN 1 END) AS up_rate_nums,
                COUNT(CASE WHEN rise_rate = 0 THEN 1 END) AS ping_rate_nums,
                COUNT(CASE WHEN rise_rate < 0 THEN 1 END) AS down_rate_nums
            FROM
                stock.stockinfo
            WHERE
                date = '{date}'
            GROUP BY
                date;"""
        dt = utils.get_initial_data(sql)['data']
        regular_nums, codes_nums, tenstar_nums,raise_limit_nums,even_raise_limit_nums,down_limit_nums,up_rate_nums,ping_rate_nums,down_rate_nums = dt[0][1], dt[0][2], dt[0][3], dt[0][4], dt[0][5], dt[0][6], dt[0][7], dt[0][8], dt[0][9]
        logger.info("查询汇总效应数据，汇总结果：" + str(dt) + "\n执行的SQL：" + sql)

        sql_effect = f"""INSERT INTO stock.stock_effect_data
                (`date`, regular_nums, codes_nums, tenstar_nums, raise_limit_nums, even_raise_limit_nums, down_limit_nums, up_rate_nums, ping_rate_nums, down_rate_nums, defind09, defind10, defind11, defind12, defind13, defind14, defind15, defind16, defind17, defind18, defind19, defind20, last_changed_date, creation_date)
                VALUES('{date}', {regular_nums}, {codes_nums}, {tenstar_nums}, {raise_limit_nums}, {even_raise_limit_nums}, {down_limit_nums}, {up_rate_nums}, {ping_rate_nums}, {down_rate_nums}, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time()))}', '{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time()))}');"""
        resData = utils.insert_data(sql_effect)
        logger.info("更新效应数据表stock_effect_data，执行结果：" + str(resData) + "\n执行的SQL：" + sql_effect)
        # return resData, tenstar_nums, regular_nums, codes_nums
    except Exception as e:
        logger.error(str(e))


def get_limit_news(date):
    '''获取近20日和全部日期的趋势，并绘制成折线图，并保存图片'''
    try:
        sql = f"""SELECT title,show_time,content from stock.news n where (title like '%地天%'or title like '%天地%') and show_time > '{date}';"""
        res = get_data_fromDB(sql)
        return list(res)
    except Exception as e:
        logger.error(str(e))
        return []

def get_make_effect_data(date):
    '''从库中查询 天地板 或 地天板的新闻'''
    try:

        sql = f"""select regular_nums,codes_nums,tenstar_nums from stock.stock_effect_data where date = '{date}';"""
        res = get_data_fromDB(sql)
        regular_nums, codes_nums, tenstar_nums = res[0][0], res[0][1], res[0][2]
        return regular_nums, codes_nums, tenstar_nums
    except Exception as e:
        logger.error(str(e))
        return 0, 0, 0
def make_date_sign_trend_picture(file_addr_path_img):
    '''获取近20日和全部日期的趋势，并绘制成折线图，并保存图片'''
    try:
        sql = f"""SELECT 
                sed.`date`,
                sed.regular_nums,
                sed.codes_nums,
                sed.tenstar_nums
            FROM 
                stock_effect_data sed
            JOIN (
                SELECT 
                    `date`, MAX(id) as max_id
                FROM 
                    stock_effect_data
                GROUP BY 
                    `date`
            ) AS max_ids ON sed.id = max_ids.max_id
            ORDER BY 
                sed.`date` DESC;"""
        resData = get_data_fromDB(sql)
        # resData = list(resData)
        # resData = [('20250110', 30, 108, 7), ('20250109', 63, 153, 29), ('20250108', 37, 164, 15), ('20250107', 17, 153, 12), ('20250106', 14, 120, 0), ('20250103', 51, 119, 2), ('20250102', 84, 218, 2), ('20241231', 64, 256, 10), ('20241230', 130, 442, 39), ('20241227', 205, 436, 107), ('20241226', 147, 497, 49), ('20241225', 125, 381, 73), ('20241224', 179, 525, 66), ('20241223', 158, 349, 45), ('20241220', 286, 982, 47), ('20241219', 292, 883, 96), ('20241218', 419, 987, 96), ('20241217', 268, 518, 51), ('20241216', 894, 1802, 132), ('20241213', 1098, 1930, 106), ('20241212', 1291, 2112, 222), ('20241211', 1159, 1720, 171), ('20241210', 1035, 1552, 53), ('20241209', 868, 1336, 162), ('20241208', 725, 1210, 38), ('20241206', 648, 1209, 164), ('20241205', 482, 1034, 180), ('20241204', 451, 817, 91), ('20241203', 570, 865, 219), ('20241202', 424, 701, 137), ('20241129', 232, 525, 107), ('20241128', 125, 423, 42), ('20241127', 64, 430, 15), ('20241126', 41, 295, 36), ('20241125', 79, 399, 13), ('20241122', 73, 233, 10), ('20241121', 141, 455, 158), ('20241120', 161, 493, 59), ('20241119', 141, 440, 22), ('20241118', 103, 224, 1), ('20241115', 212, 393, 15), ('20241114', 260, 575, 21), ('20241113', 466, 886, 49), ('20241112', 386, 790, 39), ('20241111', 369, 813, 93), ('20241108', 340, 716, 31), ('20241107', 288, 618, 53), ('20241106', 218, 531, 54), ('20241105', 226, 507, 34), ('20241104', 188, 364, 64), ('20241101', 119, 192, 10), ('20241031', 286, 450, 69), ('20241030', 238, 392, 13), ('20241029', 202, 389, 11), ('20241028', 214, 450, 51), ('20241025', 143, 412, 54), ('20241024', 103, 352, 36), ('20241023', 94, 331, 61), ('20241022', 87, 288, 57), ('20241021', 112, 299, 61), ('20241018', 70, 275, 5), ('20241017', 60, 206, 8), ('20241016', 56, 203, 15), ('20241015', 55, 173, 6), ('20241014', 87, 186, 12), ('20241011', 40, 98, 9), ('20241010', 67, 126, 15), ('20241009', 35, 47, 2), ('20241008', 55, 98, 0), ('20240927', 23, 40, 2), ('20240926', 17, 28, 2), ('20240925', 8, 19, 1), ('20240924', 5, 19, 1), ('20240923', 4, 13, 1), ('20240920', 4, 14, 4), ('20240919', 4, 11, 3), ('20240918', 4, 10, 0), ('20240913', 8, 13, 2), ('20240912', 9, 18, 1), ('20240911', 9, 21, 4), ('20240910', 12, 23, 2), ('20240909', 13, 22, 3), ('20240906', 10, 24, 2), ('20240905', 9, 24, 9), ('20240904', 6, 18, 6), ('20240903', 7, 19, 3), ('20240902', 9, 20, 1), ('20240830', 5, 16, 2), ('20240829', 2, 17, 0), ('20240828', 6, 13, 1), ('20240827', 7, 13, 4), ('20240826', 10, 15, 3), ('20240823', 14, 22, 0), ('20240822', 9, 19, 2), ('20240821', 13, 25, 1), ('20240820', 12, 27, 4), ('20240819', 8, 33, 1), ('20240816', 4, 27, 4), ('20240815', 8, 37, 3)]
        # 将数据转换为 DataFrame
        columns = ['date', 'regular', 'codes', 'tenstar']
        df_base = pd.DataFrame(resData, columns=columns)
        # 将 'date' 列转换为 datetime 类型
        df_base['date'] = pd.to_datetime(df_base['date'], format='%Y%m%d')
        # 按日期排序
        df_base = df_base.sort_values(by='date')

        images = {
            'date-sign': 20,
            'date-sign-all': len(resData)
        }
        for key,value in images.items():
            df = df_base.tail(value)
            # 创建图形对象
            plt.figure(figsize=(16, 8), dpi=80)
            if value == 20:
                # 定义不同的标记符号
                markers = ['o', 'x', '*']
                # 绘制 codes 折线
                plt.plot(df['date'], df['codes'], marker=markers.pop(0), ms=5, label='codes')
                # 绘制 regular 折线
                plt.plot(df['date'], df['regular'], marker=markers.pop(0), ms=5, label='regular')
                # 绘制 tenstar 折线
                plt.plot(df['date'], df['tenstar'], marker=markers.pop(0), ms=5, label='tenstar')

                # 绘制 codes 折线并添加文本说明
                for date, codes in zip(df['date'], df['codes']):
                    plt.annotate(f'{codes}', (date, codes), textcoords="offset points", xytext=(0, 10),
                                 ha='center')

                # 绘制 regular 折线并添加文本说明
                for date, regular in zip(df['date'], df['regular']):
                    plt.annotate(f'{regular}', (date, regular), textcoords="offset points", xytext=(0, 10),
                                 ha='center')

                # 绘制 tenstar 折线并添加文本说明
                for date, tenstar in zip(df['date'], df['tenstar']):
                    plt.annotate(f'{tenstar}', (date, tenstar), textcoords="offset points", xytext=(0, 10),
                                 ha='center')
            else:
                # 绘制 codes 折线
                plt.plot(df['date'], df['codes'],  ms=5, label='codes')
                # 绘制 regular 折线
                plt.plot(df['date'], df['regular'], ms=5, label='regular')
                # 绘制 tenstar 折线
                plt.plot(df['date'], df['tenstar'], ms=5, label='tenstar')

            # 添加标签和标题
            plt.title('date-nums')
            plt.xlabel('date')
            plt.ylabel('nums')
            plt.grid(True)
            plt.legend()

            # 旋转日期标签以便更好地显示
            plt.xticks(rotation=30)
            plt.savefig(f'{file_addr_path_img}{key}{resData[0][0]}.png')
            plt.close()
        logger.info(f"获取近20日和全部日期的趋势，并绘制成折线图，并保存图片---成功")
    except Exception as e:
        logger.error("获取近20日和全部日期的趋势，并绘制成折线图，并保存图片--报错"+str(e))

def update_stockinfo_days_changes():
    '''记stockcode 未来几天的价格变化，1、3、5、10、20'''
    try:
        #   查当前表有多少日期
        sql1 = f"""select date from stockinfo where code = '000001';"""
        dates = utils.get_initial_data(sql1)["data"]
        logger.info("dates:" + str(dates))

        #  依次根据日期去循环查询-更新
        for i in range(len(dates)):
            # for i in range(2,3):
            #     print(dates[i])
            # after_days:默认的往后天数,after_days_dates：可更新的日期,defind_fields：需要更新的自定义字段
            after_days, after_days_dates = [1, 3, 5, 10, 20], ['20230707']
            # after_days_dates：可更新的日期
            for k in range(len(after_days)):
                if after_days[k] < len(dates[i:]):
                    after_days_dates.append(dates[i + after_days[k]][0])
                else:
                    logger.info(str(after_days[k]) + "日范围已超出---------------")
            logger.info(after_days_dates)
            # -查日期+sign不为空
            sql2 = f"""select code,date,price,sign from stockinfo where date = '{dates[i][0]}' and sign is not NULL ;"""
            codes_prices = utils.get_initial_data(sql2)["data"]
            logger.info("codes_prices:" + str(codes_prices))
            #  按当日 日期的所有codes，循环
            for j in range(len(codes_prices)):
                logger.info("倒数第--" + str(len(codes_prices) - j) + "--条")
                logger.info("codes_price_j:" + str(codes_prices[j]))
                # 更新SQL中  需要使用的字段
                defind_fields = 'days20_max_rise='
                # 根据code和往后天数组的日期   查收盘价
                sql3 = f"""select code,date,price from stockinfo where code = '{codes_prices[j][0]}' and date in {tuple(after_days_dates)} """
                data_days = utils.get_initial_data(sql3)["data"]
                logger.info("data_days:" + str(data_days))
                # 根据code查当前日期之后的  近20日的最高价格
                sql5 = f"""select max(price_highest) as mp from stockinfo s where code = '{codes_prices[j][0]}' and date > {dates[i][0]} limit 20;"""
                data_mp = utils.get_initial_data(sql5)["data"]
                logger.info(data_mp)
                defind_fields = defind_fields + f'{(data_mp[0][0] - codes_prices[j][2]) / codes_prices[j][2] * 100}'
                # print(defind_fields)
                # defind_fields：需要更新的自定义字段  周期越长字段越长
                for l in range(len(after_days)):
                    if after_days[l] < len(dates[i:]):
                        defind_fields = defind_fields + f',after_day{after_days[l]}={(data_days[l][2] - codes_prices[j][2]) / codes_prices[j][2] * 100}'
                logger.info(defind_fields)
                sql4 = f"""update stockinfo set {defind_fields} where code = '{codes_prices[j][0]}' and date = '{codes_prices[j][1]}';"""
                data_update = utils.update_data(sql4)
                logger.info("defind_fields：需要更新的自定义字段,执行更新SQL结果：" + str(data_update))
    except Exception as e:
        logger.error(str(e))


def query_stock_user_info():
    '''从stock_user查用户信息，并拼接集合返回'''
    try:
        sql = f"""select id,username,user_cookie,group_code_tenstar,group_code_regular,group_code_codes,short_term,long_term,ai_chose,big_vol from stock.stock_user"""
        dts = utils.get_initial_data(sql)['data']
        eastmoney_info = {}
        for dt in dts:
            userinfo = {
                "cookie": dt[2],
                "groupCodes": {
                    "ten_star": [dt[3], "", []],
                    "regular": [dt[4], "", []],
                    "codes": [dt[5], "", []],
                    "short_term": [dt[6], "", []],
                    "long_term": [dt[7], "", []],
                    "ai_chose": [dt[8], "", []],
                    "big_vol": [dt[9], "", []],
                }
            }
            eastmoney_info[dt[1]] = userinfo
        return eastmoney_info
    except Exception as e:
        print(e)

def get_morning_news(start_time):
    '''从stock news表中获取早间新闻汇总'''
    try:
        # start_time =  (datetime.datetime.now() - datetime.timedelta(days=1)).replace(hour=22, minute=0, second=0, microsecond=0).strftime("%Y-%m-%d %H:%M:%S")
        sql = f"""SELECT show_time,title,content from stock.news n where show_time >= '{start_time}' order by show_time desc"""
        res = utils.get_initial_data(sql)['data']
        return res
    except Exception as e:
        logger.error(e)
        return []

def get_morning_prompt_news(news_time):
    '''从stock news表中获取早间新闻汇总'''
    try:
        # start_time =  (datetime.datetime.now() - datetime.timedelta(days=1)).replace(hour=22, minute=0, second=0, microsecond=0).strftime("%Y-%m-%d %H:%M:%S")
        sql = f"""SELECT * from stock.prompt_news pn 
where creation_date >= '{news_time}'
order by id desc limit 2;"""
        res = utils.get_initial_data(sql)['data']
        return res
    except Exception as e:
        logger.error(e)
        return []




def test_code():
    sql = f"""select date from stock.stockinfo where code = '000001';"""
    dts = utils.get_initial_data(sql)['data']
    for dt in dts:
        try:
            # get_stocks_codes(dt[0])
            # get_ten_star(dt[0])
            get_make_effect_data(dt[0])
        except Exception as e:
            print(str(e))


if __name__ == '__main__':
    # get_stocks_regular_5day('20220825')
    # get_ten_star(date='20230221')
    # get_make_effect_data('20230908')
    # make_date_sign_trend_picture_demo()
    # make_date_sign_trend_picture_demo()
    # update_stockinfo_days_changes()
    # stockData = get_stock_info('0.300567')
    # print(stockData)
    # update_stockbase_code_no()
    # get_limit_news('20250303')
    # get_akshare_stock_daily_history('1','2')
    insert_make_effect_data('20250815')
