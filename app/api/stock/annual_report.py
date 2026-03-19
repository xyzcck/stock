# -*- coding: utf-8 -*-
# @Author  : yangkang
"""
年度总结
0个股基础数据：pe\pb\市值
1年初至今涨幅
2区间最大涨幅
3区间最大跌幅
"""
import sys, os
import time
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append('/opt/project/stock')
from app.common.logger import logger
from app.tools import stock_tool
import pandas as pd
import json
from app.common.db import DB
from app.config.db_conf import DATABASES
import concurrent.futures
from threading import Lock
import matplotlib.pyplot as plt
import numpy as np
import matplotlib
from matplotlib.animation import FuncAnimation

# 在所有matplotlib相关操作之前设置字体
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'SimSun']


class AnnualReport:

    def __init__(self):
        pass

    def deal_base_data(self):
        """
        1获取基础数据，整理一下，存入stockbase2025表中，如果code已存在则更新
        代码 名称	最新价	涨跌幅	涨跌额	成交量	成交额	振幅	最高	最低	今开	昨收	量比	换手率	市盈率-动态	市净率	总市值	流通市值	涨速	5分钟涨跌	60日涨跌幅	年初至今涨跌幅
        :return:
        """
        try:
            #①、从Excel表获取数据，取其中的列：代码 名称 最新价 市盈率-动态	市净率	总市值	流通市值	60日涨跌幅	年初至今涨跌幅
            #②、分别对应数据库表stockbase2025中的列：code name price pe pb market_cap circulating_market_cap price_change_60day annual_increase
            stockbase_file = f"D:\yangkang\stock\data\stockbase\stockbase_data20260108.xlsx"
            res  = stock_tool.deal_base_data_battch(stockbase_file)

            logger.info(f"成功插入/更新 条股票基础数据到stockbase2025表")
        except Exception as e:
            logger.error(f"处理基础数据时发生错误: {e}")
            raise e

    def deal_stock_data(self):
        """
        2、查所有的codes，逐个去计算年初至今涨幅、区间最大涨幅、区间最大跌幅，最好可以选择截止日期，更新表stockbase2025
        :return:
        """
        try:
            # 1 查所有的codes
            db = DB(DATABASES["stock"])
            sql = f"""select code from stockbase2025;"""
            codes = db.query(sql)['data']
            db.close()
            # 使用ThreadPoolExecutor进行多线程处理
            max_workers = 20  # 可根据系统性能调整线程数
            failed_codes = []  # 记录处理失败的股票代码
            lock = Lock()  # 用于线程安全操作failed_codes

            def process_single_code(code_tuple):
                """处理单个股票代码"""
                code = code_tuple[0]
                try:
                    # 计算年初至今收益率
                    annual_increase = stock_tool.calculate_annual_increase(code, date)
                    # 计算区间最大收益 和 区间最大跌幅
                    area_increase = stock_tool.calculate_area_increase(code, date)

                    if annual_increase is None or area_increase is None:
                        with lock:
                            failed_codes.append((code, "数据不足"))
                        return False
                    # 构建更新SQL
                    sql_update = f"""update stockbase2025 SET 
                        annual_increase = '{annual_increase['ytd_return']}',
                        annual_increase_detail = '{json.dumps(annual_increase, ensure_ascii=False)}',
                        max_increase = '{area_increase['max_gain_period']['return']}',
                        max_increase_detail = '{json.dumps(area_increase['max_gain_period'], ensure_ascii=False)}',
                        min_increase = '{area_increase['max_loss_period']['return']}',
                        min_increase_detail = '{json.dumps(area_increase['max_loss_period'], ensure_ascii=False)}',
                        last_changed_date = NOW()
                        where code = '{code}';"""
                    # 使用新的数据库连接进行更新
                    db_worker = DB(DATABASES["stock"])
                    res = db_worker.update(sql_update, 'stock')
                    db_worker.close()

                    print(f"{code}更新stockbase2025表结果为：{str(res)}")
                    return True
                except Exception as e:
                    logger.error(f"处理股票代码 {code} 时发生错误: {e}")
                    with lock:
                        failed_codes.append((code, str(e)))
                    return False
            # 执行多线程处理
            date = '202512'  # 定义日期变量
            with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
                # 提交所有任务
                futures = {executor.submit(process_single_code, code): code for code in codes}

                # 等待所有任务完成
                for future in concurrent.futures.as_completed(futures):
                    code = futures[future]
                    try:
                        result = future.result()
                        if result:
                            print(f"股票 {code} 处理成功")
                        else:
                            print(f"股票 {code} 处理失败")
                    except Exception as e:
                        logger.error(f"股票 {code} 任务执行异常: {e}")
                        with lock:
                            failed_codes.append((code, str(e)))
            # 输出处理结果统计
            logger.info(
                f"处理完成，总股票数: {len(codes)}, 成功: {len(codes) - len(failed_codes)}, 失败: {len(failed_codes)}")
            if failed_codes:
                logger.error(f"处理失败的股票: {failed_codes}")
        except Exception as e:
            logger.error(f"处理股票数据时发生错误: {e}")
            raise e

    def summary_data(self):
        """
        数据汇总：根据三个维度排名
        :return:
        """
        try:
            db = DB(DATABASES["stock"])
            annuals = {
                "annual_increase_desc": {
                    "xlabel_name": "年初至今涨幅 (%)",
                    "title": "年初至今涨幅排名(前十)",
                    "order": "desc",
                    "chart_color":"red",
                    "sql": f"""SELECT code,CAST(annual_increase AS FLOAT) AS annual_increase,name,max_increase_detail
                              FROM stockbase2025 ORDER BY annual_increase DESC LIMIT 10"""
                },
                "annual_increase_asc": {
                    "xlabel_name": "年初至今跌幅 (%)",
                    "title": "年初至今跌幅排名(前十)",
                    "order": "asc",
                    "chart_color": "green",
                    "sql": f"""SELECT code,CAST(annual_increase AS FLOAT) AS annual_increase,name,max_increase_detail
                              FROM stockbase2025 where code != '002594' ORDER BY annual_increase ASC LIMIT 10"""
                },
                "max_increase": {
                    "xlabel_name": "区间最大涨幅 (%)",
                    "title": "2025年区间最大涨幅排名(前十)",
                    "order": "desc",
                    "chart_color": "red",
                    "sql": f"""SELECT code,CAST(max_increase AS FLOAT) AS max_increase,name,max_increase_detail
                              FROM stockbase2025 ORDER BY max_increase DESC LIMIT 10"""
                },
            }
            for key, value in annuals.items():
                # 1、获取2025年 年初至今涨幅 前10的数据
                data = db.query(value["sql"])['data']
                print(f"{key}的查询结果为：\n{data}\n")
            return "res"

        except Exception as e:
            logger.error(f"处理股票数据时发生错误: {e}")
            raise e


    def main(self):
        """
        1获取基础数据，整理一下，存入stockbase2025表中，如果code已存在则更新
        2查所有的codes，逐个去计算年初至今涨幅、区间最大涨幅、区间最大跌幅，最好可以选择截止日期，更新表stockbase2025
        3数据汇总：根据三个维度排名
        :return:
        """
        try:
            # 1获取基础数据
            self.deal_base_data()
            # # 2、查所有的codes，逐个去计算年初至今涨幅、区间最大涨幅、区间最大跌幅，最好可以选择截止日期，更新表stockbase2025
            # self.deal_stock_data()
            # # 3数据汇总：根据三个维度排名
            # self.summary_data()

        except Exception as e:
            logger.error(e)



if __name__ == '__main__':
    ar = AnnualReport()
    ar.main()