# -*- coding: utf-8 -*-
# @Author     : yangkang
"""
股票工具模块 - 优化版本
提供股票数据获取、处理、分析等功能
"""
import sys
import os

# 添加项目路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append('/opt/project/stock')

import time
import re
import json
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Tuple, Any, Union
from contextlib import contextmanager
from functools import wraps

import requests
import pandas as pd
import numpy as np
import akshare as ak
import chinese_calendar
from dateutil.relativedelta import relativedelta
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

from app.common.db import DB
from app.config.db_conf import DATABASES
from app.common.logger import logger

# 设置matplotlib中文字体
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'SimSun']
matplotlib.rcParams['axes.unicode_minus'] = False

# ==================== 常量配置 ====================
class StockConfig:
    """股票相关常量配置"""
    # 涨跌停幅度配置
    LIMIT_UP_DOWN = {
        '9': {'upper': 1.3, 'lower': 0.7, 'desc': '30%涨跌幅'},
        '688': {'upper': 1.2, 'lower': 0.8, 'desc': '20%涨跌幅'},
        '3': {'upper': 1.2, 'lower': 0.8, 'desc': '20%涨跌幅'},
        'default': {'upper': 1.1, 'lower': 0.9, 'desc': '10%涨跌幅'}
    }
    
    # 数据源URL
    URLS = {
        'szse_report': 'https://www.szse.cn/api/report/ShowReport',
        'szse_data': 'https://www.szse.cn/api/report/ShowReport/data',
        'szse_price': 'https://www.szse.cn/api/market/ssjjhq/getTimeData',
        'sse_list': 'https://yunhq.sse.com.cn:32042/v1/sh1/list/exchange/equity',
        'sse_snap': 'https://yunhq.sse.com.cn:32042/v1/sh1/snap',
    }
    
    # 数据库配置键
    DB_KEY = 'stock'
    
    # 周期天数配置
    CYCLE_DAYS = [5, 10, 20, 30, 60, 120, 250]
    CYCLE_NAMES = ['price_5day', 'price_10day', 'price_20day', 'price_30day',
                   'price_60day', 'price_120day', 'price_250day']


# ==================== 装饰器 ====================
def retry_on_error(max_retries: int = 3, delay: float = 1.0):
    """重试装饰器"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_retries - 1:
                        raise
                    logger.warning(f"{func.__name__} 第{attempt + 1}次尝试失败: {e}, {delay}秒后重试...")
                    time.sleep(delay)
            return None
        return wrapper
    return decorator


def log_execution_time(func):
    """记录执行时间装饰器"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        elapsed = time.time() - start
        logger.debug(f"{func.__name__} 执行耗时: {elapsed:.3f}秒")
        return result
    return wrapper


# ==================== 上下文管理器 ====================
@contextmanager
def get_db_connection(db_key: str = StockConfig.DB_KEY):
    """数据库连接上下文管理器"""
    db = None
    try:
        db = DB(DATABASES[db_key])
        yield db
    except Exception as e:
        logger.error(f"数据库连接异常: {e}")
        raise


# ==================== 工具函数 ====================
def safe_float(value: Any, default: float = 0.0) -> float:
    """安全地将值转换为浮点数"""
    if value is None:
        return default
    try:
        if isinstance(value, str):
            value = value.replace(',', '')
        return float(value)
    except (ValueError, TypeError):
        return default


def format_date(date_str: str, input_format: str = '%Y%m%d', output_format: str = '%Y-%m-%d') -> str:
    """格式化日期字符串"""
    try:
        dt = datetime.strptime(date_str, input_format)
        return dt.strftime(output_format)
    except ValueError:
        return date_str


def get_limit_config(code: str) -> Dict[str, Union[float, str]]:
    """
    根据股票代码获取涨跌停配置
    
    Args:
        code: 股票代码
        
    Returns:
        包含upper(上限)、lower(下限)、desc(描述)的字典
    """
    if code.startswith('9'):
        return StockConfig.LIMIT_UP_DOWN['9']
    elif code.startswith('688'):
        return StockConfig.LIMIT_UP_DOWN['688']
    elif code.startswith('3'):
        return StockConfig.LIMIT_UP_DOWN['3']
    return StockConfig.LIMIT_UP_DOWN['default']


def calculate_limit_prices(code: str, yestoday_close: float) -> Tuple[float, float]:
    """
    计算股票的涨停价和跌停价
    
    Args:
        code: 股票代码
        yestoday_close: 昨日收盘价
        
    Returns:
        (涨停价, 跌停价)
    """
    config = get_limit_config(code)
    upper_limit = round(yestoday_close * config['upper'], 2)
    lower_limit = round(yestoday_close * config['lower'], 2)
    return upper_limit, lower_limit


def get_table_name(date_str: str, prefix: str = 'stockinfo') -> str:
    """
    根据日期生成表名
    
    Args:
        date_str: 日期字符串(YYYYMMDD格式)
        prefix: 表名前缀
        
    Returns:
        表名
    """
    return f"{prefix}{date_str[:6]}"


def validate_date_format(date_str: str, fmt: str = '%Y%m%d') -> bool:
    """验证日期格式"""
    try:
        datetime.strptime(date_str, fmt)
        return True
    except ValueError:
        return False

def check_isBusinessTime():
    """判断当天是否是交易日"""
    # 获取现在的时间
    dt = datetime.now().date()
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

# ==================== HTTP请求工具函数 ====================
def make_http_request(
    url: str,
    method: str = "GET",
    params: Optional[Dict] = None,
    headers: Optional[Dict] = None,
    timeout: int = 30,
    max_retries: int = 3
) -> Optional[requests.Response]:
    """
    统一的HTTP请求方法
    
    Args:
        url: 请求URL
        method: 请求方法
        params: URL参数
        headers: 请求头
        timeout: 超时时间(秒)
        max_retries: 最大重试次数
        
    Returns:
        Response对象或None
    """
    default_headers = {
        'Accept': 'application/json, text/javascript, */*; q=0.01',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Connection': 'keep-alive',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    request_headers = {**default_headers, **(headers or {})}
    
    for attempt in range(max_retries):
        try:
            response = requests.request(
                method=method,
                url=url,
                params=params,
                headers=request_headers,
                timeout=timeout
            )
            response.raise_for_status()
            return response
        except requests.exceptions.RequestException as e:
            if attempt == max_retries - 1:
                logger.error(f"HTTP请求失败({url}): {e}")
                raise
            logger.warning(f"HTTP请求重试({attempt + 1}/{max_retries}): {url}")
            time.sleep(1)
    return None


def get_szse_headers(referer: str = 'data') -> Dict[str, str]:
    """获取深交所请求头"""
    headers = {
        'Accept': 'application/json, text/javascript, */*; q=0.01',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6',
        'Connection': 'keep-alive',
        'Content-Type': 'application/json',
        'Sec-Fetch-Dest': 'empty',
        'Sec-Fetch-Mode': 'cors',
        'Sec-Fetch-Site': 'same-origin',
        'X-Request-Type': 'ajax',
        'X-Requested-With': 'XMLHttpRequest',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    }
    
    if referer == 'data':
        headers['Referer'] = 'https://www.szse.cn/market/trend/index.html'
    else:
        headers['Referer'] = 'https://www.szse.cn/market/trend/index.html'
        headers['Accept'] = 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'
        headers['Sec-Fetch-Dest'] = 'document'
        headers['Sec-Fetch-Mode'] = 'navigate'
        headers['Sec-Fetch-User'] = '?1'
        headers['Upgrade-Insecure-Requests'] = '1'
    
    return headers


def get_sse_headers() -> Dict[str, str]:
    """获取上交所请求头"""
    return {
        'Accept': '*/*',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Connection': 'keep-alive',
        'Referer': 'https://www.sse.com.cn/',
        'Sec-Fetch-Dest': 'script',
        'Sec-Fetch-Mode': 'no-cors',
        'Sec-Fetch-Site': 'same-site',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    }


# ==================== 股票数据获取方法 ====================
def get_sz_stocks() -> Optional[Dict]:
    """
    获取深市数据
    
    Returns:
        API响应数据或None
    """
    try:
        params = {
            "SHOWTYPE": "JSON",
            "CATALOGID": "1815_stock_snapshot",
            "loading": "first",
            "random": str(time.time()),
            "TABKEY": "tab1",
            "PAGENO": "1",
            "tab1PAGESIZE": "500",
            "txtBeginDate": "2025-11-04",
            "txtEndDate": "2025-11-04",
            "archiveDate": "2023-11-01"
        }
        
        response = make_http_request(
            url=StockConfig.URLS['szse_data'],
            params=params,
            headers=get_szse_headers('data')
        )
        
        if response:
            data = response.json()
            return data[0].get('data') if isinstance(data, list) and data else None
        return None
        
    except Exception as e:
        logger.error(f"获取深市数据异常: {e}")
        return None


def get_sz_stocks_battch(stocks_file: str, begin_date: str, end_date: str) -> Optional[pd.DataFrame]:
    """
    获取深市数据并保存为Excel文件
    
    返回字段: 交易日期、证券代码、证券简称、前收、开盘、最高、最低、今收、
             涨跌幅（%）、成交量(万股)、成交金额(万元)、市盈率
    
    Args:
        stocks_file: 保存文件路径
        begin_date: 开始日期(YYYYMMDD格式)
        end_date: 结束日期(YYYYMMDD格式)
        
    Returns:
        DataFrame或None
    """
    try:
        # 验证日期格式
        if not (validate_date_format(begin_date) and validate_date_format(end_date)):
            logger.error(f"日期格式错误: {begin_date}, {end_date}")
            return None
        
        params = {
            "SHOWTYPE": "xlsx",
            "CATALOGID": "1815_stock_snapshot",
            "TABKEY": "tab1",
            "txtBeginDate": format_date(begin_date),
            "txtEndDate": format_date(end_date),
            "archiveDate": "2023-11-01",
            "random": str(time.time())
        }
        
        response = make_http_request(
            url=StockConfig.URLS['szse_report'],
            params=params,
            headers=get_szse_headers('report')
        )
        
        if response:
            # 保存为Excel文件
            os.makedirs(os.path.dirname(stocks_file), exist_ok=True)
            with open(stocks_file, 'wb') as f:
                f.write(response.content)
            logger.info(f"文件已保存至: {stocks_file}")
            
            # 读取Excel内容
            df = pd.read_excel(stocks_file, dtype={'证券代码': str})
            return df
        
        logger.error("下载失败: 无响应数据")
        return None
        
    except Exception as e:
        logger.error(f"获取深市批量数据异常: {e}")
        return None

def _convert_sh_data_to_df(sh_data_list: List[List], trade_date: str) -> pd.DataFrame:
    """
    将沪市原始数据转换为标准格式的DataFrame
    
    沪市数据字段映射:
        [0]证券代码, [1]证券简称, [2]开盘, [3]最高, [4]最低, [5]今收, [6]前收,
        [7]涨跌幅（%）, [8]成交量(股), [9]成交金额(元)
    
    输出字段顺序:
        交易日期, 证券代码, 证券简称, 前收, 开盘, 最高, 最低, 今收,
        涨跌幅（%）, 成交量(万股), 成交金额(万元), 市盈率
    """
    converted_data = []
    for item in sh_data_list:
        converted_item = [
            trade_date,  # 交易日期
            item[0],  # 证券代码
            item[1],  # 证券简称
            item[6],  # 前收
            item[2],  # 开盘
            item[3],  # 最高
            item[4],  # 最低
            item[5],  # 今收
            item[7],  # 涨跌幅（%）
            round(item[8] / 10000, 2) if item[8] is not None else 0,  # 成交量(万股)
            round(item[9] / 10000, 2) if item[9] is not None else 0,  # 成交金额(万元)
            None  # 市盈率(沪市数据中没有此字段)
        ]
        converted_data.append(converted_item)
    
    columns = ['交易日期', '证券代码', '证券简称', '前收', '开盘', '最高', '最低', '今收',
               '涨跌幅（%）', '成交量(万股)', '成交金额(万元)', '市盈率']
    
    return pd.DataFrame(converted_data, columns=columns)


def _fetch_sh_stock_list() -> Optional[List[List]]:
    """
    获取沪市股票列表原始数据
    
    Returns:
        原始数据列表或None
    """
    params = {
        "callback": f"jsonpCallback{int(time.time() * 1000)}",
        "select": "code,name,open,high,low,last,prev_close,chg_rate,volume,amount,tradephase,change,amp_rate,cpxxsubtype,cpxxprodusta",
        "order": "",
        "begin": "0",
        "end": "2500",
        "_": str(int(time.time() * 1000))
    }
    
    response = make_http_request(
        url=StockConfig.URLS['sse_list'],
        params=params,
        headers=get_sse_headers()
    )
    
    if not response:
        return None
    
    # 解析JSONP响应
    json_match = re.search(r'\{.*\}', response.text)
    if not json_match:
        logger.error("无法解析沪市数据响应")
        return None
    
    sh_data = json.loads(json_match.group())
    return sh_data.get('list')


def get_sh_stocks_battch(stocks_file: str, begin_date: str, end_date: str) -> Optional[pd.DataFrame]:
    """
    获取沪市数据并保存为Excel文件
    
    Args:
        stocks_file: 保存文件路径
        begin_date: 开始日期(YYYYMMDD格式)
        end_date: 结束日期(YYYYMMDD格式)
        
    Returns:
        DataFrame或None
    """
    try:
        # 验证日期格式
        if not validate_date_format(end_date):
            logger.error(f"日期格式错误: {end_date}")
            return None
        
        # 获取原始数据
        sh_data_list = _fetch_sh_stock_list()
        if not sh_data_list:
            return None
        
        # 转换数据格式
        trade_date = format_date(end_date)
        df = _convert_sh_data_to_df(sh_data_list, trade_date)
        
        # 保存到Excel
        os.makedirs(os.path.dirname(stocks_file), exist_ok=True)
        df.to_excel(stocks_file, index=False)
        
        logger.info(f"沪市数据已转换并保存至: {stocks_file}")
        print(df.head(5))
        return df
        
    except Exception as e:
        logger.error(f"获取沪市批量数据异常: {e}")
        return None


# 注意: get_sh_stocks_history 与 get_sh_stocks_battch 功能重复
# 保留一个方法即可，这里使用别名保持兼容性
get_sh_stocks_history = get_sh_stocks_battch

def check_table_exists(table_name: str) -> bool:
    """
    检查表是否存在
    
    Args:
        table_name: 表名
        
    Returns:
        表是否存在
    """
    try:
        with get_db_connection() as db:
            # 使用参数化查询防止SQL注入
            sql = "SHOW TABLES LIKE %s"
            result = db.query(sql, StockConfig.DB_KEY, params=(table_name,))
            exists = len(result.get("data", [])) > 0
            logger.info(f"检查表 {table_name} 是否存在: {exists}")
            return exists
    except Exception as e:
        logger.error(f"检查表 {table_name} 是否存在时出错: {e}")
        return False

def calculate_price_by_code(code: str, yestoday_price_close: float) -> Tuple[float, float]:
    """
    计算股票的涨停价和跌停价
    
    涨跌停幅度规则:
    - 9开头: ±30% -> [0.7, 1.3]
    - 688开头: ±20% -> [0.8, 1.2]
    - 3开头: ±20% -> [0.8, 1.2]
    - 其他: ±10% -> [0.9, 1.1]
    
    Args:
        code: 股票代码
        yestoday_price_close: 昨日收盘价
        
    Returns:
        (涨停价, 跌停价)
    """
    try:
        return calculate_limit_prices(code, yestoday_price_close)
    except Exception as e:
        logger.error(f"计算股票{code}涨跌停价格时出错: {e}")
        return 0.0, 0.0

def insert_data_to_stockinfo(insert_data: Dict[str, Any]) -> bool:
    """
    将数据插入到stockinfo表中
    
    Args:
        insert_data: 包含以下字段的字典:
            - table_name: 表名
            - date: 日期
            - price: 价格
            - rise_num: 涨跌额
            - yestoday_price_close: 昨日收盘价
            - price_raise_limit: 涨停价
            - price_down_limit: 跌停价
            - now_date: 当前日期时间
            - index: 索引
            - row: DataFrame行数据
            
    Returns:
        是否插入成功
    """
    try:
        row = insert_data["row"]
        
        # 计算振幅
        prev_close = safe_float(row.get('前收'), 0)
        high = safe_float(row.get('最高'), 0)
        low = safe_float(row.get('最低'), 0)
        price_amplitude = round((high - low) / prev_close * 100, 2) if prev_close != 0 else 0

        # 安全转换数值字段
        business_vol = safe_float(row.get('成交量(万股)'), 0)
        trading_vol = safe_float(row.get('成交金额(万元)'), 0)
        pe = safe_float(row.get('市盈率'), 0)
        
        # 使用参数化查询防止SQL注入
        sql = f"""INSERT INTO {insert_data["table_name"]} (
                date, code, name, price, rise_rate, rise_num, business_vol, trading_vol,
                price_amplitude, price_open, price_highest, price_lowest, yestoday_price_close,
                pe, price_raise_limit, price_down_limit, last_changed_date, creation_date
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                date = VALUES(date),
                code = VALUES(code),
                name = VALUES(name),
                price = VALUES(price),
                rise_rate = VALUES(rise_rate),
                rise_num = VALUES(rise_num),
                business_vol = VALUES(business_vol),
                trading_vol = VALUES(trading_vol),
                price_amplitude = VALUES(price_amplitude),
                price_open = VALUES(price_open),
                price_highest = VALUES(price_highest),
                price_lowest = VALUES(price_lowest),
                yestoday_price_close = VALUES(yestoday_price_close),
                pe = VALUES(pe),
                price_raise_limit = VALUES(price_raise_limit),
                price_down_limit = VALUES(price_down_limit),
                last_changed_date = VALUES(last_changed_date),
                creation_date = VALUES(creation_date)
            """
        
        params = (
            insert_data["date"],
            row.get('证券代码', ''),
            row.get('证券简称', ''),
            insert_data["price"],
            safe_float(row.get('涨跌幅（%）'), 0),
            insert_data["rise_num"],
            business_vol,
            trading_vol,
            price_amplitude,
            safe_float(row.get('开盘'), 0),
            high,
            low,
            insert_data["yestoday_price_close"],
            pe,
            insert_data["price_raise_limit"],
            insert_data["price_down_limit"],
            insert_data["now_date"],
            insert_data["now_date"]
        )
        
        with get_db_connection() as db:
            res = db.insert(sql, StockConfig.DB_KEY, params=params)
            
        code = row.get('证券代码', '')
        date = insert_data['date']
        idx = insert_data.get('index', 0)
        
        logger.info(f"第{idx+1}个,代码：{code},日期：{date},更新数据执行结果：{res}")
        print(f"第{idx}个,代码：{code},日期：{date},新增数据执行结果：{res}")
        return True
        
    except Exception as e:
        logger.error(f"insert_data_to_stockinfo方法异常：{e}")
        return False


# ==================== 数据库表结构定义 ====================
STOCKINFO_TABLE_SCHEMA = """
CREATE TABLE `{table_name}` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '自增id',
  `date` varchar(14) CHARACTER SET utf8mb3 COLLATE utf8mb3_bin DEFAULT NULL COMMENT '日期+时间',
  `code` varchar(6) CHARACTER SET utf8mb3 COLLATE utf8mb3_bin DEFAULT NULL COMMENT '证券代码',
  `name` varchar(20) CHARACTER SET utf8mb3 COLLATE utf8mb3_bin DEFAULT NULL COMMENT '证券名称',
  `price` decimal(12,2) DEFAULT NULL COMMENT '最新价（收盘后-收盘价）',
  `rise_rate` decimal(12,2) DEFAULT NULL COMMENT '涨跌幅',
  `rise_num` decimal(12,2) DEFAULT NULL COMMENT '涨跌额',
  `business_vol` decimal(20,2) DEFAULT NULL COMMENT '成交量',
  `trading_vol` decimal(20,2) DEFAULT NULL COMMENT '成交额',
  `price_amplitude` decimal(12,2) DEFAULT NULL COMMENT '振幅',
  `price_open` decimal(12,2) DEFAULT NULL COMMENT '开盘价',
  `price_highest` decimal(12,2) DEFAULT NULL COMMENT '最高价',
  `price_lowest` decimal(12,2) DEFAULT NULL COMMENT '最低价',
  `yestoday_price_close` decimal(12,2) DEFAULT NULL COMMENT '昨收(昨日-收盘价)',
  `qrr` decimal(12,2) DEFAULT NULL COMMENT '量比',
  `exchange_rate` decimal(12,2) DEFAULT NULL COMMENT '换手率',
  `pe` decimal(12,2) DEFAULT NULL COMMENT '市盈率-动态',
  `pb` decimal(12,2) DEFAULT NULL COMMENT '市净率',
  `market_cap` decimal(30,2) DEFAULT NULL COMMENT '总市值',
  `circulating_market_cap` decimal(30,2) DEFAULT NULL COMMENT '流通市值',
  `rate_change` decimal(12,2) DEFAULT NULL COMMENT '涨速',
  `price_change_5min` decimal(12,2) DEFAULT NULL COMMENT '5分钟涨跌',
  `price_change_60day` decimal(12,2) DEFAULT NULL COMMENT '60日涨跌幅',
  `price_change_year_begin` decimal(12,2) DEFAULT NULL COMMENT '年初至今涨跌幅',
  `price_raise_limit` decimal(12,2) DEFAULT NULL COMMENT '涨停价',
  `price_down_limit` decimal(12,2) DEFAULT NULL COMMENT '跌停价',
  `raiseordown_limit` bigint DEFAULT NULL COMMENT '是否涨跌停。1-涨停，2-曾涨停，3-跌停，0-其他',
  `sign` bigint DEFAULT NULL COMMENT '标记:十字星=1，精选=2，粗选=3，十字星+精选=4，十字星+粗选=5',
  `price_5day` decimal(12,2) DEFAULT NULL COMMENT '5日价',
  `price_10day` decimal(12,2) DEFAULT NULL COMMENT '10日价',
  `price_20day` decimal(12,2) DEFAULT NULL COMMENT '20日价',
  `price_30day` decimal(12,2) DEFAULT NULL COMMENT '30日价',
  `price_60day` decimal(12,2) DEFAULT NULL COMMENT '60日价',
  `price_120day` decimal(12,2) DEFAULT NULL COMMENT '120日价',
  `price_250day` decimal(12,2) DEFAULT NULL COMMENT '250日价',
  `price_5week` decimal(12,2) DEFAULT NULL COMMENT '5周价',
  `price_10week` decimal(12,2) DEFAULT NULL COMMENT '10周价',
  `price_20week` decimal(12,2) DEFAULT NULL COMMENT '20周价',
  `price_30week` decimal(12,2) DEFAULT NULL COMMENT '30周价',
  `price_60week` decimal(12,2) DEFAULT NULL COMMENT '60周价',
  `price_120week` decimal(12,2) DEFAULT NULL COMMENT '120周价',
  `selected_days` bigint DEFAULT NULL COMMENT '被选中的天数',
  `level` varchar(20) CHARACTER SET utf8mb3 COLLATE utf8mb3_bin DEFAULT NULL COMMENT '等级：A,B,C,D',
  `defind17` decimal(12,2) DEFAULT NULL COMMENT '自定义字段17',
  `defind18` decimal(12,2) DEFAULT NULL COMMENT '自定义字段18',
  `defind19` decimal(12,2) DEFAULT NULL COMMENT '自定义字段19',
  `defind20` decimal(12,2) DEFAULT NULL COMMENT '自定义字段20',
  `last_changed_date` datetime DEFAULT NULL COMMENT '最后修改时间',
  `creation_date` datetime DEFAULT NULL COMMENT '创建时间',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE KEY `idx_code_date` (`code`,`date`),
  KEY `index_date` (`date`),
  KEY `index_code` (`code`)
) ENGINE=InnoDB AUTO_INCREMENT=1 DEFAULT CHARSET=utf8mb3 COLLATE=utf8mb3_bin;
"""


def create_stockinfo_table(table_name: str) -> Dict[str, Any]:
    """
    创建stockinfo表
    
    Args:
        table_name: 表名
        
    Returns:
        执行结果字典
    """
    try:
        # 验证表名格式（防止SQL注入）
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', table_name):
            logger.error(f"无效的表名: {table_name}")
            return {"status": False, "message": "无效的表名"}
        
        sql = STOCKINFO_TABLE_SCHEMA.format(table_name=table_name)
        
        with get_db_connection() as db:
            res = db.execute(sql, StockConfig.DB_KEY)
            
        logger.info(f"表 {table_name} 创建成功")
        return {"status": True, "data": res}
        
    except Exception as e:
        logger.error(f"创建表 {table_name} 时出错: {e}")
        return {"status": False, "message": str(e)}

def split_date_range(begin_date: str, end_date: str, interval_days: int = 5) -> List[Tuple[str, str]]:
    """
    将日期范围分割为多个时间段
    
    Args:
        begin_date: 开始日期 (格式: YYYYMMDD)
        end_date: 结束日期 (格式: YYYYMMDD)
        interval_days: 分割间隔天数，默认5天
        
    Returns:
        时间段列表，每个元素为(begin, end)元组
    """
    try:
        # 验证日期格式
        if not (validate_date_format(begin_date) and validate_date_format(end_date)):
            logger.error(f"日期格式错误: {begin_date}, {end_date}")
            return []
        
        begin = datetime.strptime(begin_date, "%Y%m%d")
        end = datetime.strptime(end_date, "%Y%m%d")
        
        if begin > end:
            logger.error(f"开始日期不能晚于结束日期: {begin_date} > {end_date}")
            return []
        
        date_ranges = []
        current_begin = begin
        
        while current_begin <= end:
            current_end = min(current_begin + timedelta(days=interval_days - 1), end)
            date_ranges.append((
                current_begin.strftime("%Y%m%d"),
                current_end.strftime("%Y%m%d")
            ))
            current_begin = current_end + timedelta(days=1)
            
        return date_ranges
        
    except Exception as e:
        logger.error(f"分割时间段时出错: {e}")
        return []

def get_stocks_from_stockinfo(
    table_name: str, 
    date: str, 
    market_type: str = 'sz'
) -> List[Tuple]:
    """
    从stockinfo表查询股票代码列表
    
    Args:
        table_name: 表名
        date: 日期 (格式: YYYYMMDD)
        market_type: 市场类型 'sz'(深市) 或 'sh'(沪市)
        
    Returns:
        股票代码列表
    """
    try:
        # 验证表名
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', table_name):
            logger.error(f"无效的表名: {table_name}")
            return []
        
        # 验证日期
        if not validate_date_format(date):
            logger.error(f"日期格式错误: {date}")
            return []
        
        # 根据市场类型确定查询条件
        if market_type == 'sz':
            code_condition = "CAST(code AS UNSIGNED) < 600000"
            market_name = "深市"
        elif market_type == 'sh':
            code_condition = "CAST(code AS UNSIGNED) >= 600000"
            market_name = "沪市"
        else:
            logger.error(f"无效的市场类型: {market_type}")
            return []
        
        formatted_date = format_date(date)
        
        sql = f"""
            SELECT code FROM {table_name} 
            WHERE date = %s AND {code_condition} 
            ORDER BY code ASC
        """
        
        with get_db_connection() as db:
            res = db.query(sql, StockConfig.DB_KEY, params=(formatted_date,))
            
        data = res.get('data', [])
        logger.info(f"从 {table_name} 表查询{market_name}股票数量: {len(data)}")
        return data
        
    except Exception as e:
        logger.error(f"获取{market_type}股票列表时出错: {e}")
        return []


# 保持向后兼容的别名
def get_sz_stocks_from_stockinfo(table_name: str, date: str) -> List[Tuple]:
    """获取深市股票列表（兼容旧代码）"""
    return get_stocks_from_stockinfo(table_name, date, 'sz')


def get_sh_stocks_from_stockinfo(table_name: str, date: str) -> List[Tuple]:
    """获取沪市股票列表（兼容旧代码）"""
    return get_stocks_from_stockinfo(table_name, date, 'sh')


def get_stockinfo_by_code(
    code: str, 
    date: str, 
    conditions: Optional[str] = None,
    months: int = 15
) -> List[Tuple]:
    """
    根据code和date查询股票历史信息
    
    Args:
        code: 股票代码
        date: 日期 (格式: YYYYMMDD)
        conditions: 查询字段，默认为所有字段
        months: 查询历史月数，默认15个月
        
    Returns:
        股票历史数据列表
    """
    try:
        # 验证输入
        if not code or not validate_date_format(date):
            logger.error(f"无效的参数: code={code}, date={date}")
            return []
        
        if conditions is None:
            conditions = "*"
        elif conditions != "*":
            # 验证字段名，防止SQL注入
            allowed_chars = re.match(r'^[a-zA-Z0-9_,\s]+$', conditions)
            if not allowed_chars:
                logger.error(f"无效的查询字段: {conditions}")
                return []

        # 计算起始日期
        current_date = datetime.strptime(date, "%Y%m%d")
        start_date = current_date - relativedelta(months=months)

        # 生成表名列表
        table_names = []
        current = current_date
        while current >= start_date:
            table_name = f"stockinfo{current.strftime('%Y%m')}"
            # 验证表名格式
            if re.match(r'^stockinfo\d{6}$', table_name):
                table_names.append(table_name)
            current = current - relativedelta(months=1)

        if not table_names:
            logger.warning(f"没有有效的表名: code={code}, date={date}")
            return []

        # 构建UNION ALL查询
        union_queries = []
        for table_name in table_names:
            query = f"SELECT {conditions} FROM {table_name} WHERE code = %s"
            union_queries.append(query)

        formatted_date = format_date(date)
        
        sql = f"""
            WITH stockinfos AS (
                {' UNION ALL '.join(union_queries)}
            )
            SELECT * FROM stockinfos 
            WHERE date <= %s
            ORDER BY date DESC
        """
        
        with get_db_connection() as db:
            res = db.query(sql, StockConfig.DB_KEY, params=(code, formatted_date))
            
        data = res.get('data', [])
        logger.info(f"查询股票{code}近{months}个月数据: 返回{len(data)}条记录")
        return data
        
    except Exception as e:
        logger.error(f"查询股票{code}信息时出错: {e}")
        return []

def calculate_zhouqi_price_by_code(code_stock_data):
    """
    根据code和date查询股票信息，往前推15个月的数据
    :param code: 股票代码
    :param date: 日期 (格式: YYYYMMDD)
    :return: 查询结果
    -- 量比:qrr,换手率:exchange_rate,是否涨跌停:raiseordown_limt,5日价:price_5day,10日价:price_10day,
    -- 20日价:price_20day,30日价:price_30day,60日价:price_60day,120日价:price_120day,250日价:price_250day,60周价:price_60week
    -- 指标	最少需要天数	说明
    -- 量比 (qrr)	5天	量比 = 当日成交量 / 过去5日平均成交量
    -- 换手率 (exchange_rate)	1天	当日数据即可计算
    -- 是否涨跌停 (raiseordown_limit)	1天	当日价格与前收盘价比较
    -- 5日均价 (price_5day)	5天	需要连续5个交易日数据
    -- 10日均价 (price_10day)	10天	需要连续10个交易日数据
    -- 20日均价 (price_20day)	20天	需要连续20个交易日数据
    -- 30日均价 (price_30day)	30天	需要连续30个交易日数据
    -- 60日均价 (price_60day)	60天	需要连续60个交易日数据
    -- 120日均价 (price_120day)	120天	需要连续120个交易日数据
    -- 250日均价 (price_250day)	250天	需要连续250个交易日数据
    -- 60周均价 (price_60week)	300天	按每周5个交易日计算，需要约300天
    """
    try:
        #帮我根据code_stock_data(倒序)计算当日的各周期价格及量比、是否涨跌停
        # 获取最新一天的数据
        latest_data = code_stock_data[0]
        result = {
            'code': latest_data[2],
            'date': latest_data[1]
        }

        # 计算是否涨跌停 (raiseordown_limit)
        # 1-涨停，2-曾涨停，3-跌停，0-其他
        price,rise_rate,price_highest = latest_data[4],latest_data[5],latest_data[11]
        price_raise_limit = latest_data[24]
        price_down_limit = latest_data[25]
        if price >= price_raise_limit and rise_rate > 0:
            result['raiseordown_limit'] = 1  # 涨停
        elif price_highest >= price_raise_limit and price < price_raise_limit:
            result['raiseordown_limit'] = 2  # 曾涨停
        elif price <= price_down_limit and rise_rate < 0:
            result['raiseordown_limit'] = 3  # 跌停
        else:
            result['raiseordown_limit'] = 0  # 其他

        # 计算量比 (qrr) - 需要至少5天数据  (根据成交量计算量比 )
        if len(code_stock_data) >= 6:  # 当天+前5天
            current_vol = latest_data[7]
            past_5_vol_sum = sum([d[7] for d in code_stock_data[1:6]])
            past_5_vol_avg = past_5_vol_sum / 5 if past_5_vol_sum > 0 else 0
            result['qrr'] = round(current_vol / past_5_vol_avg, 2) if past_5_vol_avg > 0 else 0
        else:
            result['qrr'] = 0

        # 计算各周期均价
        cycle_days = [5, 10, 20, 30, 60, 120, 250]
        cycle_names = ['price_5day', 'price_10day', 'price_20day', 'price_30day',
                       'price_60day', 'price_120day', 'price_250day']

        for i, cycle in enumerate(cycle_days):
            if len(code_stock_data) >= cycle:
                price_sum = sum([d[4] for d in code_stock_data[:cycle]])
                result[cycle_names[i]] = round(price_sum / cycle, 2)
            else:
                result[cycle_names[i]] = 0

        # 计算60周均价(约300个交易日)
        # 已知code_stock_data(倒序)数据中每条数据都包含有日期，将所有日期按周进行分组，属于同一周的放一组，然后计算每组的第一条数据的收盘价作为周价
        if len(code_stock_data) >= 300:
            # 按周分组，获取每组第一条数据的收盘价
            weekly_prices = []
            current_week = None
            weekly_data = []

            for data in code_stock_data[:300]:
                date_str = data[1]  # 日期字段
                price = data[4]  # 收盘价字段

                # 将日期字符串转换为datetime对象
                if '-' in date_str:
                    date_obj = datetime.strptime(date_str, "%Y-%m-%d")
                else:
                    date_obj = datetime.strptime(date_str, "%Y%m%d")

                # 计算周数 (year * 100 + week_number)
                week_key = date_obj.isocalendar()[0] * 100 + date_obj.isocalendar()[1]

                # 如果是新的一周
                if current_week is not None and current_week != week_key:
                    if weekly_data:
                        # 取该周第一条数据的收盘价（因为数据是倒序的，第一条就是该周的最新数据）
                        weekly_prices.append(weekly_data[0][4])
                    # 重置weekly_data为新周的数据
                    weekly_data = [data]
                else:
                    # 同一周的数据
                    weekly_data.append(data)

                # 更新当前周
                current_week = week_key

            # 添加最后一周的数据
            if weekly_data:
                # 取该周第一条数据的收盘价
                weekly_prices.append(weekly_data[0][4])

            # 计算60周均价
            if len(weekly_prices) >= 60:
                price_60week = sum(weekly_prices[:60]) / 60
                result['price_60week'] = round(price_60week, 2)
            else:
                result['price_60week'] = 0
        else:
            result['price_60week'] = 0

        logger.info(f"股票{result['code']}周期价格计算完成")
        return result
    except Exception as e:
        logger.error(f"查询股票信息时出错: {e}")
        return []

def update_stockinfo_zhouqi_data(zhouqi_data: Dict[str, Any], table_name: str) -> Dict[str, Any]:
    """
    更新股票周期数据
    
    Args:
        zhouqi_data: 包含周期数据的字典，必须包含以下字段:
            - code: 股票代码
            - date: 日期
            - qrr: 量比
            - raiseordown_limit: 涨跌停状态
            - price_5day: 5日均价
            - price_10day: 10日均价
            - price_20day: 20日均价
            - price_30day: 30日均价
            - price_60day: 60日均价
            - price_120day: 120日均价
            - price_250day: 250日均价
            - price_60week: 60周均价
        table_name: 表名
        
    Returns:
        更新结果字典
    """
    try:
        # 验证表名
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', table_name):
            return {'status': False, 'message': f'无效的表名: {table_name}'}
        
        # 验证必需字段
        required_fields = ['code', 'date', 'qrr', 'raiseordown_limit', 'price_5day',
                          'price_10day', 'price_20day', 'price_30day', 'price_60day',
                          'price_120day', 'price_250day', 'price_60week']
        
        missing_fields = [f for f in required_fields if f not in zhouqi_data]
        if missing_fields:
            return {'status': False, 'message': f'缺少必需字段: {missing_fields}'}
        
        sql = f"""
            UPDATE {table_name} SET 
                qrr = %s,
                raiseordown_limit = %s,
                price_5day = %s,
                price_10day = %s,
                price_20day = %s,
                price_30day = %s,
                price_60day = %s,
                price_120day = %s,
                price_250day = %s,
                price_60week = %s
            WHERE code = %s AND date = %s
        """
        
        params = (
            safe_float(zhouqi_data['qrr']),
            int(zhouqi_data['raiseordown_limit']),
            safe_float(zhouqi_data['price_5day']),
            safe_float(zhouqi_data['price_10day']),
            safe_float(zhouqi_data['price_20day']),
            safe_float(zhouqi_data['price_30day']),
            safe_float(zhouqi_data['price_60day']),
            safe_float(zhouqi_data['price_120day']),
            safe_float(zhouqi_data['price_250day']),
            safe_float(zhouqi_data['price_60week']),
            zhouqi_data['code'],
            zhouqi_data['date']
        )
        
        with get_db_connection() as db:
            res = db.update(sql, StockConfig.DB_KEY, params=params)
            
        logger.info(f"更新股票{zhouqi_data['code']}周期数据成功")
        return {'status': True, 'data': res}
        
    except Exception as e:
        logger.error(f"更新股票{zhouqi_data.get('code', 'unknown')}周期数据时出错: {e}")
        return {'status': False, 'message': str(e)}


def get_make_effect_data(date: str) -> Tuple[int, int, int]:
    """
    从库中查询效应数据
    
    Args:
        date: 日期 (格式: YYYYMMDD)
        
    Returns:
        (regular_nums, codes_nums, tenstar_nums)
    """
    try:
        if not validate_date_format(date):
            return 0, 0, 0
        
        sql = """
            SELECT regular_nums, codes_nums, tenstar_nums 
            FROM stock.stock_effect_data 
            WHERE date = %s
        """
        
        with get_db_connection() as db:
            res = db.query(sql, StockConfig.DB_KEY, params=(date,))
            data = res.get('data', [])
            
        if data:
            return int(data[0][0]), int(data[0][1]), int(data[0][2])
        return 0, 0, 0
        
    except Exception as e:
        logger.error(f"查询效应数据异常: {e}")
        return 0, 0, 0


def get_limit_news(date: str) -> List[Tuple]:
    """
    获取天地板/地天板相关新闻
    
    Args:
        date: 日期
        
    Returns:
        新闻列表
    """
    try:
        sql = """
            SELECT title, show_time, content 
            FROM stock.news 
            WHERE (title LIKE %s OR title LIKE %s) 
            AND show_time > %s
        """
        
        with get_db_connection() as db:
            res = db.query(sql, StockConfig.DB_KEY, params=('%地天%', '%天地%', date))
            
        return list(res.get('data', []))
        
    except Exception as e:
        logger.error(f"获取limit news异常: {e}")
        return []


def get_codes_amplitude(date: str) -> List[Tuple]:
    """
    获取高振幅股票列表
    
    Args:
        date: 日期 (格式: YYYY-MM-DD)
        
    Returns:
        股票列表
    """
    try:
        # 生成表名
        stock_info_tab = get_table_name(date.replace('-', ''), 'stockinfo')
        
        # 验证表名
        if not re.match(r'^stockinfo\d{6}$', stock_info_tab):
            logger.error(f"无效的表名: {stock_info_tab}")
            return []
        
        sql = f"""
            SELECT code, name, price_amplitude, rise_rate,
                CASE 
                    WHEN price_highest = price_raise_limit AND price_lowest = price_down_limit 
                        THEN '天地or地天'
                    WHEN (price_raise_limit - price_highest) / price_raise_limit < 0.02  
                         AND (price_lowest - price_down_limit) / price_down_limit < 0.02  
                        THEN '伪天地or地天'
                    ELSE '其他'
                END AS sig
            FROM {stock_info_tab} 
            WHERE date = %s 
              AND price_amplitude >= 15
            ORDER BY price_amplitude DESC 
            LIMIT 100
        """
        
        with get_db_connection() as db:
            res = db.query(sql, StockConfig.DB_KEY, params=(date,))
            
        return list(res.get('data', []))
        
    except Exception as e:
        logger.error(f"获取高振幅股票异常: {e}")
        return []

def get_sz_new_price(code: str) -> Optional[Dict]:
    """
    获取深市股票的最新价格
    
    Args:
        code: 股票代码
        
    Returns:
        价格数据字典或None
    """
    try:
        if not code:
            return None
        
        params = {
            "random": str(time.time()),
            "marketId": "1",
            "code": code
        }
        
        response = make_http_request(
            url=StockConfig.URLS['szse_price'],
            params=params,
            headers=get_szse_headers('data')
        )
        
        if response:
            data = response.json()
            return data.get('data')
        return None
        
    except Exception as e:
        logger.error(f"获取深市股票{code}价格异常: {e}")
        return None


def get_sh_new_price(code: str) -> Optional[Dict]:
    """
    获取沪市股票的最新价格
    
    Args:
        code: 股票代码
        
    Returns:
        价格数据字典或None
    """
    try:
        if not code:
            return None
        
        url = f"{StockConfig.URLS['sse_snap']}/{code}"
        params = {
            "callback": f"jsonp_{int(time.time() * 1000)}",
            "select": "name,last,amount,volume,change,chg_rate,open,prev_close,high,low,tradephase,cpxxsubtype,cpxxprodusta,cpxxextendname",
            "_": str(int(time.time() * 1000))
        }
        
        response = make_http_request(url=url, params=params, headers=get_sse_headers())
        
        if not response:
            return None
        
        # 解析JSONP响应
        json_match = re.search(r'\{.*\}', response.text)
        if not json_match:
            logger.error(f"无法解析沪市股票{code}价格响应")
            return None
        
        stock_data = json.loads(json_match.group())
        snap = stock_data.get('snap', [])
        
        if len(snap) >= 6:
            stock_data['now'] = snap[1]  # 最新价
            stock_data['deltaPercent'] = snap[5]  # 涨跌幅
        
        return stock_data
        
    except Exception as e:
        logger.error(f"获取沪市股票{code}价格异常: {e}")
        return None

def get_stocks_codes(date: str) -> Dict[str, Any]:
    """
    更新stockinfo表的标记（精选/粗选）
    
    逻辑：
    1. 查最近10日数据，统计price > price_5day的天数
    2. 收盘价>5日价的天数≥7且至少1天qrr>2则为精选(sign=2)，否则为粗选(sign=3)
    3. 过滤条件：多周期均线多头排列、涨幅、振幅等
    
    Args:
        date: 日期 (格式: YYYYMMDD)
        
    Returns:
        执行结果字典
    """
    try:
        if not validate_date_format(date):
            return {'status': False, 'message': f'无效的日期格式: {date}'}
        
        # 生成表名并验证
        current_table = get_table_name(date, 'stockinfo')
        pre_month = (datetime.strptime(date[:6], "%Y%m") - relativedelta(months=1)).strftime("%Y%m")
        pre_table = get_table_name(pre_month + '01', 'stockinfo')
        
        if not (re.match(r'^stockinfo\d{6}$', current_table) and 
                re.match(r'^stockinfo\d{6}$', pre_table)):
            return {'status': False, 'message': '无效的表名'}
        
        formatted_date = format_date(date)
        
        # 使用参数化查询的SQL
        sql = f"""
            WITH combined_data AS (
                SELECT code, date, price, price_5day, price_highest, price_lowest, qrr
                FROM {current_table}
                UNION ALL 
                SELECT code, date, price, price_5day, price_highest, price_lowest, qrr
                FROM {pre_table}
            ),
            recent_dates AS (
                SELECT *, ROW_NUMBER() OVER (
                    PARTITION BY code
                    ORDER BY STR_TO_DATE(date, '%%Y-%%m-%%d') DESC
                ) AS rn
                FROM combined_data 
            ),
            code_stats AS (
                SELECT
                    code,
                    COUNT(CASE WHEN price > price_5day THEN 1 END) AS days_above_5day_avg,
                    COUNT(CASE WHEN qrr > 2 THEN 1 END) AS days_qrr_gt2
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
            UPDATE {current_table} si
            LEFT JOIN code_rate cr ON si.code = cr.code 
            LEFT JOIN code_stats cs ON cs.code = si.code
            SET si.sign = CASE
                WHEN cs.days_above_5day_avg >= 7 AND cs.days_qrr_gt2 >= 1 THEN 2
                ELSE 3
            END
            WHERE 
                si.date = %s
                AND si.price_60day >= si.price_250day
                AND si.price_30day >= si.price_120day
                AND si.price_20day >= si.price_60day
                AND si.price_10day >= si.price_30day
                AND si.price_5day >= si.price_20day
                AND si.price >= si.price_20day
                AND si.price >= si.price_60week
                AND si.rise_rate >= -3
                AND cr.mm_rate <= 0.3
                AND CAST(si.code AS UNSIGNED) < 900000
                AND si.name NOT LIKE '%%ST%%'
                AND si.price_60week > 0
                AND si.price >= 1
                AND si.price_5day > 0
                AND si.business_vol > 0
        """
        
        with get_db_connection() as db:
            res = db.update(sql, StockConfig.DB_KEY, params=(formatted_date,))
            
        logger.info(f"更新精选+粗选标记完成: 日期={date}, 结果={res}")
        return {'status': True, 'data': res}
        
    except Exception as e:
        logger.error(f"更新精选+粗选标记异常: {e}")
        return {'status': False, 'message': str(e)}


def get_ten_star(date: str) -> Dict[str, Any]:
    """
    更新十字星标记
    
    逻辑：
    1. 取符合基本条件的code集合
    2. 对比今日和昨日数据
    3. 更新条件：今日量比<昨日量比、今日最低价>昨日最低价、今日最高价<昨日最高价、
       |(收盘价-开盘价)/开盘价|<1%
    
    Args:
        date: 日期 (格式: YYYYMMDD)
        
    Returns:
        执行结果字典
    """
    try:
        if not validate_date_format(date):
            return {'status': False, 'message': f'无效的日期格式: {date}'}
        
        # 生成表名并验证
        current_table = get_table_name(date, 'stockinfo')
        pre_month = (datetime.strptime(date[:6], "%Y%m") - relativedelta(months=1)).strftime("%Y%m")
        pre_table = get_table_name(pre_month + '01', 'stockinfo')
        
        if not (re.match(r'^stockinfo\d{6}$', current_table) and 
                re.match(r'^stockinfo\d{6}$', pre_table)):
            return {'status': False, 'message': '无效的表名'}
        
        formatted_date = format_date(date)
        
        # 查询上一个交易日
        sql_dates = f"""
            WITH last_dates AS (
                SELECT sib.date FROM {current_table} sib WHERE sib.code = '000001'
                UNION ALL 
                SELECT sib.date FROM {pre_table} sib WHERE sib.code = '000001'
            )
            SELECT date FROM last_dates
            WHERE date <= %s
            ORDER BY date DESC 
            LIMIT 1 OFFSET 1
        """
        
        with get_db_connection() as db:
            res_dates = db.query(sql_dates, StockConfig.DB_KEY, params=(formatted_date,))
            
        dates_data = res_dates.get('data', [])
        if not dates_data:
            return {'status': False, 'message': '无法获取上一个交易日'}
        
        yes_date = dates_data[0][0]
        yes_date_month = yes_date[:4] + yes_date[5:7]
        yes_table = get_table_name(yes_date_month + '01', 'stockinfo')
        
        if not re.match(r'^stockinfo\d{6}$', yes_table):
            return {'status': False, 'message': '无效的昨日表名'}
        
        # 更新十字星标记
        sql = f"""
            WITH allcode AS (
                SELECT * FROM {current_table} 
                WHERE date = %s
                    AND price_30day >= price_250day
                    AND price_20day >= price_120day
                    AND price_10day >= price_60day
                    AND price_5day >= price_30day
                    AND price >= price_20day
                    AND rise_rate > -3
                    AND CAST(code AS UNSIGNED) < 900000
                    AND name NOT LIKE '%%ST%%'
                    AND price >= 1
                    AND price_5day > 0
                    AND business_vol > 0
            ),
            secondday AS (
                SELECT si2.* FROM {yes_table} si2
                RIGHT JOIN allcode ac ON si2.code = ac.code 
                WHERE si2.date = %s
            ),
            finaldata AS (
                SELECT 
                    al.code,
                    al.qrr AS today_qrr,
                    al.price AS today_price,
                    al.price_open AS today_price_open,
                    al.price_lowest AS today_price_lowest,
                    al.price_highest AS today_price_highest,
                    sd.qrr AS yesterday_qrr,
                    sd.price_lowest AS yesterday_price_lowest,
                    sd.price_highest AS yesterday_price_highest
                FROM allcode al
                INNER JOIN secondday sd ON al.code = sd.code 
            )
            UPDATE {current_table} si4 
            SET si4.sign = CASE 
                WHEN si4.sign IS NULL OR si4.sign = 1 THEN 1
                WHEN si4.sign = 2 THEN 4
                WHEN si4.sign = 3 THEN 5
                WHEN si4.sign = 4 THEN 4
                WHEN si4.sign = 5 THEN 5
            END
            WHERE code IN (
                SELECT fd.code FROM finaldata fd
                WHERE fd.today_qrr < fd.yesterday_qrr
                    AND fd.today_price_lowest > fd.yesterday_price_lowest
                    AND fd.today_price_highest < fd.yesterday_price_highest
                    AND ABS((fd.today_price - fd.today_price_open) / NULLIF(fd.today_price_open, 0)) < 0.01
            )
        """
        
        with get_db_connection() as db:
            res = db.update(sql, StockConfig.DB_KEY, params=(formatted_date, yes_date))
            
        logger.info(f"更新十字星标记完成: 日期={date}, 结果={res}")
        return {'status': True, 'data': res}
        
    except Exception as e:
        logger.error(f"更新十字星标记异常: {e}")
        return {'status': False, 'message': str(e)}

def update_stock_selected_days(date: str) -> Dict[str, Any]:
    """
    更新selected_days字段
    
    逻辑：
    1. 筛选符合条件的股票（涨幅>=5%且量比>=1.5 或 涨停）
    2. 获取前一天selected_days值（支持跨月查询）
    3. 更新selected_days = 前一天值 + 1，如果不存在则设为0
    
    Args:
        date: 日期 (格式: YYYYMMDD)
        
    Returns:
        执行结果字典
    """
    try:
        if not validate_date_format(date):
            return {'status': False, 'message': f'无效的日期格式: {date}'}
        
        # 生成表名并验证
        current_table = get_table_name(date, 'stockinfo')
        pre_month = (datetime.strptime(date[:6], "%Y%m") - relativedelta(months=1)).strftime("%Y%m")
        pre_table = get_table_name(pre_month + '01', 'stockinfo')
        
        if not (re.match(r'^stockinfo\d{6}$', current_table) and 
                re.match(r'^stockinfo\d{6}$', pre_table)):
            return {'status': False, 'message': '无效的表名'}
        
        formatted_date = format_date(date)
        
        sql = f"""
            WITH qualified_codes AS (
                SELECT DISTINCT code
                FROM {current_table} si
                WHERE si.date = %s
                    AND si.rise_rate >= 5
                    AND CAST(si.code AS UNSIGNED) < 900000
                    AND si.name NOT LIKE '%%ST%%'
                    AND si.price_60week > 0
                    AND si.price >= 1
                    AND si.price_5day > 0
                    AND si.business_vol > 0
                    AND si.price >= si.price_60week
                    AND (
                        (si.rise_rate >= 5 AND si.qrr >= 1.5)
                        OR (si.raiseordown_limit = 1)
                    )
            ),
            prev_data AS (
                SELECT 
                    qc.code,
                    COALESCE(
                        (SELECT selected_days 
                         FROM {current_table} 
                         WHERE code = qc.code 
                            AND date = DATE_SUB(%s, INTERVAL 1 DAY)
                         LIMIT 1),
                        (SELECT selected_days 
                         FROM {pre_table} 
                         WHERE code = qc.code 
                         ORDER BY date DESC 
                         LIMIT 1)
                    ) AS prev_selected_days
                FROM qualified_codes qc
            )
            UPDATE {current_table} si
            INNER JOIN prev_data pd ON si.code = pd.code
            SET si.selected_days = 
                CASE 
                    WHEN pd.prev_selected_days IS NOT NULL THEN pd.prev_selected_days + 1
                    ELSE 0
                END
            WHERE si.date = %s
        """
        
        with get_db_connection() as db:
            res = db.update(sql, StockConfig.DB_KEY, params=(formatted_date, formatted_date, formatted_date))
            
        logger.info(f"更新selected_days完成: 日期={date}, 结果={res}")
        return {'status': True, 'data': res}
        
    except Exception as e:
        logger.error(f"更新selected_days异常: {e}")
        return {'status': False, 'message': str(e)}

def _update_single_code_level(
    code: str, 
    date: str, 
    table_name: str, 
    selected_days: int, 
    level: Optional[str]
) -> bool:
    """
    更新单个股票的level字段
    
    Args:
        code: 股票代码
        date: 日期
        table_name: 表名
        selected_days: 选中天数
        level: 等级
        
    Returns:
        是否更新成功
    """
    try:
        sql = """
            UPDATE {} si 
            SET selected_days = %s, `level` = %s
            WHERE date = %s AND code = %s
        """.format(table_name)
        
        params = (
            selected_days if selected_days is not None else None,
            level,
            date,
            code
        )
        
        with get_db_connection() as db:
            res = db.update(sql, StockConfig.DB_KEY, params=params)
            
        logger.debug(f"更新股票{code} level完成: level={level}")
        return True
        
    except Exception as e:
        logger.error(f"更新股票{code} level异常: {e}")
        return False


def _determine_stock_level(
    code_his_data: List[Tuple],
    price_ratios: Dict[str, Dict[str, Optional[float]]],
    current_selected_days: int
) -> Tuple[Optional[int], Optional[str]]:
    """
    根据股票历史数据确定level等级
    
    Args:
        code_his_data: 股票历史数据
        price_ratios: 价格比率数据
        current_selected_days: 当前选中天数
        
    Returns:
        (新的selected_days, level等级)
    """
    if not code_his_data or len(code_his_data) < 2:
        return None, None
    
    # 获取最新两天数据
    latest = code_his_data[0]
    prev = code_his_data[1]
    
    # 字段索引定义 (根据stockinfo表结构)
    RISE_RATE_IDX = 5
    PRICE_IDX = 4
    PRICE_60WEEK_IDX = 39
    PRICE_5DAY_IDX = 28
    BUSINESS_VOL_IDX = 7
    PRICE_20DAY_IDX = 32
    PRICE_30DAY_IDX = 33
    PRICE_60DAY_IDX = 34
    PRICE_120DAY_IDX = 35
    PRICE_250DAY_IDX = 36
    
    # 条件1: 基础过滤条件
    condition1_fail = (
        latest[RISE_RATE_IDX] < -3 or
        latest[PRICE_IDX] < latest[PRICE_60WEEK_IDX] or
        latest[PRICE_IDX] < 1 or
        latest[PRICE_5DAY_IDX] <= 0 or
        latest[BUSINESS_VOL_IDX] <= 0 or
        latest[PRICE_60WEEK_IDX] < prev[PRICE_60WEEK_IDX] or
        latest[PRICE_IDX] < prev[PRICE_20DAY_IDX] or
        latest[PRICE_IDX] < latest[PRICE_20DAY_IDX] or
        latest[PRICE_IDX] < latest[PRICE_30DAY_IDX] or
        latest[PRICE_30DAY_IDX] < prev[PRICE_30DAY_IDX] or
        latest[PRICE_20DAY_IDX] < prev[PRICE_20DAY_IDX]
    )
    
    if condition1_fail:
        return None, None
    
    # 条件2: 区间涨幅过滤
    ratio_checks = [
        ("250_day", 2.0),
        ("120_day", 1.5),
        ("60_day", 1.4),
        ("30_day", 1.3),
        ("20_day", 1.3)
    ]
    
    for period, threshold in ratio_checks:
        ratio = price_ratios.get(period, {}).get("ratio")
        if ratio is not None and ratio > threshold:
            return None, None
    
    # 条件3-6: 确定等级
    new_days = current_selected_days + 1 if current_selected_days is not None else 1
    
    if latest[PRICE_30DAY_IDX] < latest[PRICE_60DAY_IDX] or latest[PRICE_20DAY_IDX] < latest[PRICE_30DAY_IDX]:
        return new_days, 'D'
    elif latest[PRICE_120DAY_IDX] < latest[PRICE_20DAY_IDX] or latest[PRICE_60DAY_IDX] < latest[PRICE_120DAY_IDX]:
        return new_days, 'C'
    elif latest[PRICE_250DAY_IDX] < latest[PRICE_60DAY_IDX] or latest[PRICE_5DAY_IDX] < latest[PRICE_250DAY_IDX]:
        return new_days, 'B'
    else:
        return new_days, 'A'


def update_stock_level(date: str) -> Dict[str, Any]:
    """
    更新股票level字段
    
    逻辑：
    1. 查询上一天有selected_days的股票
    2. 根据当天数据和历史数据判断是否符合条件
    3. 根据区间涨幅确定等级A/B/C/D
    
    Args:
        date: 日期 (格式: YYYYMMDD)
        
    Returns:
        执行结果字典
    """
    try:
        if not validate_date_format(date):
            return {'status': False, 'message': f'无效的日期格式: {date}'}
        
        # 生成表名
        current_table = get_table_name(date, 'stockinfo')
        pre_month = (datetime.strptime(date[:6], "%Y%m") - relativedelta(months=1)).strftime("%Y%m")
        pre_table = get_table_name(pre_month + '01', 'stockinfo')
        
        if not re.match(r'^stockinfo\d{6}$', current_table):
            return {'status': False, 'message': '无效的表名'}
        
        formatted_date = format_date(date)
        
        # 查询上一个交易日
        sql_dates = f"""
            WITH last_dates AS (
                SELECT sib.date FROM {current_table} sib WHERE sib.code = '000001'
                UNION ALL 
                SELECT sib.date FROM {pre_table} sib WHERE sib.code = '000001'
            )
            SELECT date FROM last_dates
            WHERE date <= %s
            ORDER BY date DESC 
            LIMIT 1 OFFSET 1
        """
        
        with get_db_connection() as db:
            res_dates = db.query(sql_dates, StockConfig.DB_KEY, params=(formatted_date,))
            
        dates_data = res_dates.get('data', [])
        if not dates_data:
            return {'status': False, 'message': '无法获取上一个交易日'}
        
        yes_date = dates_data[0][0]
        yes_date_month = yes_date[:4] + yes_date[5:7]
        yes_table = get_table_name(yes_date_month + '01', 'stockinfo')
        
        # 查询上一天选中的股票
        sql_codes = f"""
            SELECT code, date, selected_days, level 
            FROM {yes_table} 
            WHERE date = %s AND selected_days IS NOT NULL
        """
        
        with get_db_connection() as db:
            res = db.query(sql_codes, StockConfig.DB_KEY, params=(yes_date,))
            
        codes_data = res.get('data', [])
        logger.info(f"查询上一天选中的股票: 数量={len(codes_data)}")
        
        # 逐个处理股票
        success_count = 0
        fail_count = 0
        
        for code_row in codes_data:
            code = code_row[0]
            prev_selected_days = code_row[2]
            prev_level = code_row[3]
            
            try:
                # 获取历史数据
                code_his_data = get_stockinfo_by_code(code, date)
                if not code_his_data or len(code_his_data) < 2:
                    continue
                
                # 计算价格比率
                price_ratios = calculate_price_ratios(code_his_data)
                
                # 确定新的level
                new_days, new_level = _determine_stock_level(
                    code_his_data, price_ratios, prev_selected_days
                )
                
                # 更新数据库
                if _update_single_code_level(
                    code, formatted_date, current_table, new_days, new_level
                ):
                    success_count += 1
                else:
                    fail_count += 1
                    
            except Exception as e:
                logger.error(f"处理股票{code}时异常: {e}")
                fail_count += 1
                continue
        
        logger.info(f"更新level完成: 成功={success_count}, 失败={fail_count}")
        return {
            'status': True, 
            'data': {'success': success_count, 'fail': fail_count}
        }
        
    except Exception as e:
        logger.error(f"更新level异常: {e}")
        return {'status': False, 'message': str(e)}


        """
        零、大盘
1、大盘不好的时候尽量不要买、不要动；
2、下面的总结不是万能公式，只能说比其他的上涨概率更大一些；

一、K线形态（个股） 
1、流通市值不可太大（<300【<100最佳】）；
2、站上60周线（站不上的不是好股）；
3、日线放量启动（涨停优先/一阳穿多线/放量突破平台/突破后缩量回踩）；
4、周线（一阳穿多线优先）/月线（底部平台站稳），最好日K和周K都是并排向上；
5、股价：近期涨幅不可过高,近期前面没有大幅涨过一波，不然抛压重，容易骗线，最好一年内没有大涨过；
6、突破，站稳突破平台优先；
7、线不能乱【主线、线顺、涨幅不大，形态好看】【如果多周期线共振者更佳：30分、60分、日K、周K】；
8、60日线最好抬头向上

二、热点板块（板块）
1、中期热点板块；
2、近期热点板块（板块内股票共振）；
3、政策相关热点板块；
4、如何判断是否是热点板块？（①、板块内涨停很多，明显比其他板块涨停多；②
板块内有高标股，如连续6个涨停以上）
三、好的形态
1、日线macd：长期在0轴下方，之后首次在0轴上方金叉
2、日线boll：开口逐渐张开，在上轨线附近
3、随着上涨，量能逐渐放大，价随量涨
4、一波放量上涨后（10-20个点左右的），逐渐缩量小阴小阳（小十字星最佳），振幅缩小（4以下）

四、卖点：
盘中冲高或是拉直线的话，看分时图量.、量比，量能没跟上的话，股价冲高很快会回落。如果盘中拉升，量比越来越大，持股待涨，可能会冲击涨停板，这个时候不能瞎卖，没量拉升冲高赶紧卖，如果形态趋势还完好的话，这个时候是做T的大好时光
下跌不放量可以再等等
        
        """

    except Exception as e:
        logger.error("更新十字星sign标记异常："+str(e))

def calculate_price_ratios(
    code_his_data: List[Tuple],
    periods: Optional[List[int]] = None,
    high_idx: int = 11,
    low_idx: int = 12
) -> Dict[str, Dict[str, Optional[float]]]:
    """
    计算股票在各时间段的最高价、最低价及比值
    
    Args:
        code_his_data: 股票历史数据列表，按日期倒序排列
        periods: 需要计算的时间段列表，默认[10, 20, 30, 60, 120, 250]
        high_idx: 最高价在数据中的索引，默认11
        low_idx: 最低价在数据中的索引，默认12
        
    Returns:
        各时间段的价格比值信息
        {
            "10_day": {"highest": float, "lowest": float, "ratio": float},
            ...
        }
    """
    if periods is None:
        periods = [10, 20, 30, 60, 120, 250]
    
    # 初始化结果字典
    result = {}
    for period in periods:
        result[f"{period}_day"] = {"highest": None, "lowest": None, "ratio": None}

    if not code_his_data:
        return result

    for period in periods:
        period_data = code_his_data[:period]

        if len(period_data) < period:
            continue

        try:
            # 安全提取最高价和最低价
            highest_price = max([
                safe_float(data[high_idx], 0) for data in period_data
            ])
            lowest_price = min([
                safe_float(data[low_idx], 0) for data in period_data
            ])

            if lowest_price > 0:
                ratio = highest_price / lowest_price
            else:
                ratio = float('inf')

            result[f"{period}_day"] = {
                "highest": highest_price,
                "lowest": lowest_price,
                "ratio": round(ratio, 2) if ratio != float('inf') else None
            }
        except (IndexError, TypeError) as e:
            logger.warning(f"计算价格比率时出错(周期={period}): {e}")
            continue

    return result




def get_sh_history_data(code,name, begin_date, end_date):
    """
    根据code, begin_date, end_date获取历史数据
    # stock_zh_a_hist_df中的日期对应'交易日期',股票代码对应'证券代码','证券简称'对应'证券简称'，
        # 开盘对应'开盘'，最高对应'最高'，最低对应'最低'，前一天的收盘对应'今收'，
        # 涨跌幅对应'涨跌幅（%）'，成交量对应'成交量(万股)'，成交额对应'成交金额(万元)'
        # ''对应'市盈率'
    :param code:
    :param begin_date:
    :param end_date:
    :return:
    """
    try:
        stock_zh_a_hist_df = ak.stock_zh_a_hist(symbol=code, period="daily", start_date=begin_date,
                                                end_date=end_date, adjust="")
        # 创建转换后的数据列表
        converted_data = []
        # 遍历原始数据，按对应关系转换
        for index, row in stock_zh_a_hist_df.iterrows():
            # 获取前一天收盘价（如果存在）
            prev_close = stock_zh_a_hist_df.iloc[index - 1]['收盘'] if index > 0 else row['开盘']
            # 对于第一行数据，使用当日开盘价作为前收
            converted_item = [
                row['日期'],  # 交易日期
                code,  # 证券代码
                name,  # 证券简称
                prev_close,  # 前收
                row['开盘'],  # 开盘
                row['最高'],  # 最高
                row['最低'],  # 最低
                row['收盘'],  # 今收
                row['涨跌幅'],  # 涨跌幅（%）
                round(row['成交量'] / 10000, 2) if row['成交量'] is not None else 0,# 成交量(万股) - 原数据单位为股
                round(row['成交额'] / 10000, 2) if row['成交额'] is not None else 0,# 成交金额(万元) - 原数据单位为元
                None  # 市盈率（注意：这里实际上是换手率，但按您的要求映射）
            ]
            converted_data.append(converted_item)
        # 定义沪市字段名
        sz_columns = ['交易日期', '证券代码', '证券简称', '前收', '开盘', '最高', '最低', '今收',
                      '涨跌幅（%）', '成交量(万股)', '成交金额(万元)', '市盈率']
        # 创建DataFrame
        df = pd.DataFrame(converted_data, columns=sz_columns)
        print(df.head(5))
        return df
    except Exception as e:
        logger.error(f"获取历史数据异常：{str(e)}")
        print(f"获取历史数据异常：{str(e)}")
        return None

def get_sh_history_data_sina(code,name, begin_date, end_date):
    """
    根据code, begin_date, end_date获取历史数据【从新浪获取】
    # stock_zh_a_hist_df中的date对应'交易日期',股票代码对应'证券代码','证券简称'对应'证券简称'，
        # open对应'开盘'，high对应'最高'，low对应'最低'，close对应'今收'，前一天的收盘对应'前收'，
        # 涨跌幅对应'涨跌幅（%）'，成交量对应'成交量(万股)'，成交额对应'成交金额(万元)'
        # ''对应'市盈率'
    :param code:
    :param begin_date:
    :param end_date:
    :return:
    """
    try:
        stock_zh_a_daily_qfq_df = ak.stock_zh_a_daily(symbol=f"sh{code}", start_date=begin_date, end_date=end_date, adjust="qfq")
        # 创建转换后的数据列表
        converted_data = []
        # 遍历原始数据，按对应关系转换
        for index, row in stock_zh_a_daily_qfq_df.iterrows():
            # 获取前一天收盘价（如果存在）
            prev_close = stock_zh_a_daily_qfq_df.iloc[index - 1]['close'] if index > 0 else row['open']
            # 计算涨跌幅
            rise_rate = round((float(row['close']) - float(prev_close)) / float(prev_close) * 100, 2) if prev_close != 0 else 0
            # 对于第一行数据，使用当日开盘价作为前收
            converted_item = [
                row['date'],  # 交易日期
                code,  # 证券代码
                name,  # 证券简称
                prev_close,  # 前收
                row['open'],  # 开盘
                row['high'],  # 最高
                row['low'],  # 最低
                row['close'],  # 今收
                rise_rate,  # 涨跌幅（%）  涨跌幅=(今收-前收)/前收
                round(row['volume'] / 10000, 2) if row['volume'] is not None else 0,# 成交量(万股) - 原数据单位为股
                round(row['amount'] / 10000, 2) if row['amount'] is not None else 0,# 成交金额(万元) - 原数据单位为元
                None  # 市盈率（注意：这里实际上是换手率，但按您的要求映射）
            ]
            converted_data.append(converted_item)
        # 定义沪市字段名
        sz_columns = ['交易日期', '证券代码', '证券简称', '前收', '开盘', '最高', '最低', '今收',
                      '涨跌幅（%）', '成交量(万股)', '成交金额(万元)', '市盈率']
        # 创建DataFrame
        df = pd.DataFrame(converted_data, columns=sz_columns)
        print(df.head(5))
        return df
    except Exception as e:
        logger.error(f"获取历史数据异常：{str(e)}")
        print(f"获取历史数据异常：{str(e)}")
        return None

def get_sh_codes_from_db():
    """ 补充历史数据，沪市"""
    try:
        sql = f"""SELECT code,name FROM stockinfo202511 
        WHERE date = '2025-11-11' and code > 688548 ORDER BY code ASC"""
        db = DB(DATABASES["stock"])
        res = db.query(sql, 'stock')
        return  res['data']

    except Exception as e:
        logger.error(f"获取历史数据异常：{str(e)}")
        return None


def insert_make_effect_data(current_date: str, format_date: str) -> Dict[str, Any]:
    """
    获取赚钱效应数据并存入stock_effect_data表
    
    统计项：
    - 精选: sign IN (2, 4)
    - 粗选: sign IN (2, 3, 4, 5)
    - 十字星: sign IN (1, 4, 5)
    - 涨停/曾涨停/跌停数量
    - 上涨/平盘/下跌数量
    
    Args:
        current_date: 当前日期 (格式: YYYYMMDD)
        format_date: 格式化后的日期 (格式: YYYY-MM-DD)
        
    Returns:
        执行结果字典
    """
    try:
        # 验证日期
        if not validate_date_format(current_date):
            return {'status': False, 'message': f'无效的日期格式: {current_date}'}
        
        # 生成并验证表名
        table_name = get_table_name(current_date, 'stockinfo')
        if not re.match(r'^stockinfo\d{6}$', table_name):
            return {'status': False, 'message': f'无效的表名: {table_name}'}
        
        # 查询统计数据
        sql_query = f"""
            SELECT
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
            FROM stock.{table_name}
            WHERE date = %s
            GROUP BY date
        """
        
        with get_db_connection() as db:
            res = db.query(sql_query, StockConfig.DB_KEY, params=(format_date,))
            data = res.get('data', [])
            
        if not data:
            return {'status': False, 'message': '未查询到数据'}
        
        # 提取统计数据
        row = data[0]
        stats = {
            'regular_nums': int(row[1]),
            'codes_nums': int(row[2]),
            'tenstar_nums': int(row[3]),
            'raise_limit_nums': int(row[4]),
            'even_raise_limit_nums': int(row[5]),
            'down_limit_nums': int(row[6]),
            'up_rate_nums': int(row[7]),
            'ping_rate_nums': int(row[8]),
            'down_rate_nums': int(row[9])
        }
        
        logger.info(f"查询效应数据: 日期={current_date}, 精选={stats['regular_nums']}, 粗选={stats['codes_nums']}")
        
        # 插入或更新效应数据
        sql_insert = """
            INSERT INTO stock.stock_effect_data
                (`date`, regular_nums, codes_nums, tenstar_nums, raise_limit_nums, 
                 even_raise_limit_nums, down_limit_nums, up_rate_nums, ping_rate_nums, 
                 down_rate_nums, last_changed_date)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                regular_nums = VALUES(regular_nums),
                codes_nums = VALUES(codes_nums),
                tenstar_nums = VALUES(tenstar_nums),
                raise_limit_nums = VALUES(raise_limit_nums),
                even_raise_limit_nums = VALUES(even_raise_limit_nums),
                down_limit_nums = VALUES(down_limit_nums),
                up_rate_nums = VALUES(up_rate_nums),
                ping_rate_nums = VALUES(ping_rate_nums),
                down_rate_nums = VALUES(down_rate_nums),
                last_changed_date = VALUES(last_changed_date)
        """
        
        now = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())
        params = (current_date, *stats.values(), now)
        
        with get_db_connection() as db:
            res = db.insert(sql_insert, StockConfig.DB_KEY, params=params)
            
        logger.info(f"更新效应数据完成: 日期={current_date}")
        return {'status': True, 'data': res, 'stats': stats}
        
    except Exception as e:
        logger.error(f"插入效应数据异常: {e}")
        return {'status': False, 'message': str(e)}


def deal_base_data_battch(file_path: str, table_name: str = 'stockbase2026') -> Dict[str, Any]:
    """
    批量处理股票基础数据并入库
    
    从Excel文件读取数据，映射到数据库字段，批量插入或更新到stockbase表
    
    Args:
        file_path: Excel文件路径
        table_name: 目标表名，默认stockbase2026
        
    Returns:
        执行结果字典
    """
    # 定义列映射关系
    COLUMN_MAPPING = {
        '代码': 'code',
        '名称': 'name',
        '最新价': 'price',
        '市盈率-动态': 'pe',
        '市净率': 'pb',
        '总市值': 'market_cap',
        '流通市值': 'circulating_market_cap',
        '60日涨跌幅': 'price_change_60day',
        '年初至今涨跌幅': 'annual_increase'
    }
    
    REQUIRED_COLUMNS = list(COLUMN_MAPPING.values())
    
    try:
        # 验证文件
        if not os.path.exists(file_path):
            return {'status': False, 'message': f'文件不存在: {file_path}'}
        
        # 验证表名
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', table_name):
            return {'status': False, 'message': f'无效的表名: {table_name}'}
        
        # 读取Excel文件
        try:
            stockbase_df = pd.read_excel(file_path, dtype={'代码': str})
        except Exception as e:
            return {'status': False, 'message': f'读取Excel文件失败: {e}'}
        
        # 检查必需列
        missing_cols = [col for col in COLUMN_MAPPING.keys() if col not in stockbase_df.columns]
        if missing_cols:
            return {'status': False, 'message': f'Excel缺少必需列: {missing_cols}'}
        
        # 重命名列
        stockbase_df = stockbase_df.rename(columns=COLUMN_MAPPING)
        
        # 数据清洗
        stockbase_df['code'] = stockbase_df['code'].astype(str).str.strip()
        stockbase_df = stockbase_df[REQUIRED_COLUMNS]
        stockbase_df = stockbase_df.sort_values(by='code', ascending=True)
        
        # 批量插入/更新
        success_count = 0
        fail_count = 0
        
        sql = f"""
            INSERT INTO {table_name} 
                (code, name, price, pe, pb, market_cap, 
                 circulating_market_cap, price_change_60day, annual_increase, last_changed_date)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
            ON DUPLICATE KEY UPDATE
                name = VALUES(name),
                price = VALUES(price),
                pe = VALUES(pe),
                pb = VALUES(pb),
                market_cap = VALUES(market_cap),
                circulating_market_cap = VALUES(circulating_market_cap),
                price_change_60day = VALUES(price_change_60day),
                annual_increase = VALUES(annual_increase),
                last_changed_date = VALUES(last_changed_date)
        """
        
        with get_db_connection() as db:
            for _, row in stockbase_df.iterrows():
                try:
                    params = (
                        row['code'], row['name'], 
                        safe_float(row['price']), safe_float(row['pe']),
                        safe_float(row['pb']), safe_float(row['market_cap']),
                        safe_float(row['circulating_market_cap']),
                        safe_float(row['price_change_60day']),
                        safe_float(row['annual_increase'])
                    )
                    
                    db.insert(sql, StockConfig.DB_KEY, params=params)
                    success_count += 1
                    
                    if success_count % 100 == 0:
                        logger.info(f"已处理 {success_count}/{len(stockbase_df)} 条数据")
                        
                except Exception as e:
                    logger.error(f"处理股票{row['code']}时异常: {e}")
                    fail_count += 1
        
        logger.info(f"批量处理完成: 成功={success_count}, 失败={fail_count}")
        return {
            'status': True,
            'data': {
                'total': len(stockbase_df),
                'success': success_count,
                'fail': fail_count
            }
        }
        
    except Exception as e:
        logger.error(f"处理基础数据异常: {e}")
        return {'status': False, 'message': str(e)}

def generate_sql(date_str: str, code_placeholder: str = 'stockcode') -> Optional[str]:
    """
    生成跨月股票数据查询SQL
    
    根据年月生成从该月到1月的UNION ALL查询语句
    
    Args:
        date_str: 年月字符串，格式为'YYYYMM'，如'202512'
        code_placeholder: 股票代码占位符，默认'stockcode'
        
    Returns:
        拼接后的SQL语句或None
    """
    try:
        # 验证输入格式
        if not re.match(r'^\d{6}$', date_str):
            logger.error(f"无效的日期格式: {date_str}")
            return None
        
        year = date_str[:4]
        month = int(date_str[4:])
        
        if not (1 <= month <= 12):
            logger.error(f"无效的月份: {month}")
            return None
        
        # 生成月份列表（从指定月份到1月）
        months = list(range(month, 0, -1))
        sql_parts = []
        
        for m in months:
            month_str = f"{m:02d}"
            table_name = f"stockinfo{year}{month_str}"
            
            # 验证表名格式
            if not re.match(r'^stockinfo\d{6}$', table_name):
                logger.warning(f"跳过无效的表名: {table_name}")
                continue
            
            sql_parts.append(f"SELECT * FROM {table_name} WHERE code = '{code_placeholder}'")
        
        if not sql_parts:
            logger.error("没有生成有效的SQL片段")
            return None
        
        return "\nUNION ALL\n".join(sql_parts)
        
    except Exception as e:
        logger.error(f"生成SQL异常: {e}")
        return None


def query_stock_data_by_code(sql: str, code: str) -> List[Tuple]:
    """
    根据SQL模板查询股票数据
    
    Args:
        sql: SQL模板（包含code占位符）
        code: 股票代码
        
    Returns:
        股票数据列表
    """
    try:
        if not sql or not code:
            return []
        
        # 替换占位符（注意：这里使用参数化查询更安全，但保持兼容性）
        # 实际应该使用参数化，但原代码使用字符串替换
        sql_code = f"""
            WITH stockinfos AS (
                {sql.replace('stockcode', code)}
            )
            SELECT * FROM stockinfos 
            ORDER BY date
        """
        
        with get_db_connection() as db:
            res = db.query(sql_code, StockConfig.DB_KEY)
            
        return res.get('data', [])
        
    except Exception as e:
        logger.error(f"查询股票{code}数据异常: {e}")
        return []

def calculate_annual_increase(code: str, date_str: str) -> Optional[Dict[str, Any]]:
    """
    计算指定股票的年初至今收益率
    
    Args:
        code: 股票代码
        date_str: 日期字符串，格式为'YYYYMM'
        
    Returns:
        包含收益率信息的字典或None
    """
    try:
        # 验证输入
        if not code or not re.match(r'^\d{6}$', date_str):
            logger.error(f"无效的参数: code={code}, date_str={date_str}")
            return None
        
        # 生成并执行SQL
        sql = generate_sql(date_str)
        if not sql:
            return None
        
        stock_data = query_stock_data_by_code(sql, code)
        if not stock_data or len(stock_data) < 2:
            logger.warning(f"未找到股票 {code} 的足够数据")
            return None
        
        # 字段索引
        DATE_IDX = 1
        NAME_IDX = 3
        PRICE_IDX = 4
        YESTERDAY_CLOSE_IDX = 13
        
        # 获取年初第一个交易日和最新交易日数据
        first_trade = stock_data[0]
        latest_trade = stock_data[-1]
        
        # 安全转换价格
        first_close = safe_float(first_trade[YESTERDAY_CLOSE_IDX], 0)
        latest_close = safe_float(latest_trade[PRICE_IDX], 0)
        
        if first_close <= 0:
            logger.warning(f"股票{code}年初收盘价无效: {first_close}")
            return None
        
        # 计算年初至今收益率
        ytd_return = ((latest_close - first_close) / first_close) * 100
        
        result = {
            "code": code,
            "stock_name": latest_trade[NAME_IDX],
            "first_trade_date": first_trade[DATE_IDX],
            "first_close_price": first_close,
            "latest_trade_date": latest_trade[DATE_IDX],
            "latest_close_price": latest_close,
            "ytd_return": round(ytd_return, 2)
        }
        
        logger.info(f"股票{code}年初至今收益率: {ytd_return:.2f}%")
        return result
        
    except Exception as e:
        logger.error(f"计算股票{code}年初至今收益率异常: {e}")
        return None

def calculate_area_increase(code: str, date_str: str) -> Optional[Dict[str, Any]]:
    """
    计算指定股票在时间区间内的最大涨幅和最大跌幅区间
    
    Args:
        code: 股票代码
        date_str: 日期字符串，格式为'YYYYMM'
        
    Returns:
        包含最大涨幅和最大跌幅区间信息的字典
    """
    try:
        # 验证输入
        if not code or not re.match(r'^\d{6}$', date_str):
            logger.error(f"无效的参数: code={code}, date_str={date_str}")
            return None
        
        # 获取股票数据
        sql = generate_sql(date_str)
        if not sql:
            return None
        
        stock_data = query_stock_data_by_code(sql, code)
        if not stock_data or len(stock_data) < 2:
            logger.warning(f"未找到足够股票{code}数据用于计算区间收益")
            return None
        
        # 字段索引
        DATE_IDX = 1
        NAME_IDX = 3
        PRICE_IDX = 4
        OPEN_IDX = 10
        HIGH_IDX = 11
        LOW_IDX = 12
        
        # 创建价格列表
        price_data = []
        for data in stock_data:
            try:
                price_data.append({
                    'date': data[DATE_IDX],
                    'open': safe_float(data[OPEN_IDX], 0),
                    'high': safe_float(data[HIGH_IDX], 0),
                    'low': safe_float(data[LOW_IDX], 0),
                    'close': safe_float(data[PRICE_IDX], 0),
                })
            except (IndexError, TypeError) as e:
                logger.warning(f"处理股票{code}数据时出错: {e}")
                continue
        
        if len(price_data) < 2:
            return None
        
        # 初始化结果
        max_gain = -float('inf')
        max_loss = float('inf')
        gain_period = None
        loss_period = None
        
        # 计算最大涨幅和最大跌幅（使用O(n²)算法）
        n = len(price_data)
        for i in range(n):
            for j in range(i + 1, n):
                # 最大涨幅：从i的最低价到j的最高价
                start_low = price_data[i]['low']
                end_high = price_data[j]['high']
                
                if start_low > 0:
                    gain_return = ((end_high - start_low) / start_low) * 100
                    if gain_return > max_gain:
                        max_gain = gain_return
                        gain_period = {
                            "type": "low_to_high",
                            "start_date": price_data[i]['date'],
                            "end_date": price_data[j]['date'],
                            "start_price": round(start_low, 2),
                            "end_price": round(end_high, 2),
                            "return": round(gain_return, 2)
                        }
                
                # 最大跌幅：从i的最高价到j的最低价
                start_high = price_data[i]['high']
                end_low = price_data[j]['low']
                
                if start_high > 0:
                    loss_return = ((end_low - start_high) / start_high) * 100
                    if loss_return < max_loss:
                        max_loss = loss_return
                        loss_period = {
                            "type": "high_to_low",
                            "start_date": price_data[i]['date'],
                            "end_date": price_data[j]['date'],
                            "start_price": round(start_high, 2),
                            "end_price": round(end_low, 2),
                            "return": round(loss_return, 2)
                        }
        
        # 设置默认值
        default_period = {
            "type": "none",
            "start_date": "",
            "end_date": "",
            "start_price": 0,
            "end_price": 0,
            "return": 0
        }
        
        result = {
            "code": code,
            "stock_name": stock_data[0][NAME_IDX] if stock_data[0][NAME_IDX] else "未知",
            "max_gain_period": gain_period if gain_period else default_period,
            "max_loss_period": loss_period if loss_period else default_period
        }
        
        logger.info(f"股票{code}区间最大涨幅: {max_gain:.2f}%, 最大跌幅: {max_loss:.2f}%")
        return result
        
    except Exception as e:
        logger.error(f"计算股票{code}区间收益异常: {e}")
        return None

def create_annual_summary_chart(
    annuals: List[Tuple], 
    key: str, 
    annual_data: Dict,
    output_dir: Optional[str] = None
) -> Optional[str]:
    """
    创建年度涨幅汇总图表
    
    Args:
        annuals: 股票涨幅列表，每项为(code, increase, name)元组
        key: 图表标题关键字
        annual_data: 年度数据字典
        output_dir: 输出目录，默认使用配置路径
        
    Returns:
        保存的文件路径或None
    """
    try:
        # 设置默认输出目录
        if output_dir is None:
            output_dir = r"D:\yangkang\stock\data\stockbase"
        
        # 确保目录存在
        os.makedirs(output_dir, exist_ok=True)
        
        # 验证数据
        if not annuals:
            logger.warning("没有数据可绘制图表")
            return None
        
        # 按涨幅排序（从低到高）
        sorted_annuals = sorted(annuals, key=lambda x: safe_float(x[1], 0), reverse=False)
        
        # 提取数据
        stock_names = [item[2] for item in sorted_annuals]
        ylabel_names = [f"第{len(sorted_annuals)-i}名" for i in range(len(sorted_annuals))]
        annual_increases = [safe_float(item[1], 0) for item in sorted_annuals]
        
        # 创建图形
        fig, ax = plt.subplots(figsize=(6, 8), dpi=300)
        
        # 设置坐标轴
        max_increase = max(annual_increases) if annual_increases else 100
        ax.set_xlim(0, max_increase * 1.2)
        ax.set_ylim(-0.5, len(ylabel_names) - 0.5)
        
        # 设置标签和标题
        ax.set_xlabel('年初至今涨幅 (%)', fontsize=12)
        ax.set_title('年初至今涨幅排名(前十)', fontsize=15, fontweight='bold', pad=20)
        
        # 创建空的水平柱状图对象
        bars = ax.barh(ylabel_names, [0] * len(ylabel_names),
                       color=plt.cm.Reds(np.linspace(0.3, 0.9, len(annual_increases))))
        
        # 添加网格线
        ax.grid(axis='x', alpha=0.3)
        
        # 动画更新函数
        def update(frame):
            for i, bar in enumerate(bars):
                if i < frame + 1:
                    progress = min(1.0, frame - i + 1)
                    bar.set_width(annual_increases[i] * min(1.0, progress))
                    ax.text(annual_increases[i] * min(1.0, progress) + max(annual_increases) * 0.01,
                            bar.get_y() + bar.get_height() / 2.,
                            f'{annual_increases[i]:.2f}%', ha='left', va='center', fontsize=9)
                    ax.text(bar.get_width() / 2,
                            bar.get_y() + bar.get_height() / 2.,
                            stock_names[i],
                            ha='center', va='center', fontsize=8, color='black', weight='bold')
            return bars
        
        # 创建动画
        ani = FuncAnimation(fig, update, frames=len(stock_names) + 20,
                            interval=2000, repeat=False, blit=False)
        plt.tight_layout()
        
        # 保存动画
        output_file = os.path.join(output_dir, 'year_summary.gif')
        ani.save(output_file, writer='pillow', fps=2, dpi=300)
        
        logger.info(f"图表已保存: {output_file}")
        return output_file
        
    except Exception as e:
        logger.error(f"创建年度汇总图表异常: {e}")
        return None




if __name__ == '__main__':
    test = get_codes_amplitude('2025-12-01')