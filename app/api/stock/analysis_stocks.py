# -*- coding: utf-8 -*-
# @Author     : yangkang
"""
--1获取到当日数据，存到stockinfo202510表中（通过akshare获取）
    ①、stock_hist_em.py  --stock_zh_a_spot_em方法--total_page = math.ceil(data_json["data"]["total"] / 100)  【200每页改为100每页】
    ②、get_zh_stocks()拿到数据，pd格式数据
    ③、  往数据库表写数据
2获取到日、周 周期数据，存到stockbase表中对应的cycle_data、cycle_week_data字段中
3计算stock的周期价格（5、10、20、30、60、120、60周），并存入stockinfo202510表中
4汇总统计计算  打标记（粗选、精选、十字星）
5更新自选
6发邮件通知
"""
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append('/opt/project/stock')
import akshare as ak
import pandas as pd
from app.common.logger import logger
from app.common.db import DB
from app.config.db_conf import DATABASES
from app.common import utils
from app.common import stock_tools
import datetime
import ast,random,time

class AnalysisStocks:
    def __init__(self):
        # 获取当前日期
        # self.current_date = datetime.datetime.now().strftime("%Y%m%d")
        self.current_date = '20251030'

    def update_base_data(self):
        """
        1-从stockbase表查有多少基础数据，存为：codeNums;
        2-从stockinfo[date]表查前一天的数据，存为：stockinfo_second_date;
        3-分批去更新stockbase和stockinfo[date]表，每100条，调update_base_data_battch
        :return:
        """
        try:
            # 1、获取所有的code
            print(datetime.datetime.now())
            codeNums = stock_tools.get_code_nums()[0][0]
            stockinfo_second_date = stock_tools.get_latest_date_new(self.current_date)[0][0]

            existCodes = stock_tools.stock_need_update(self.current_date)
            existCodes_new = [x[0] for x in existCodes]

            # 计算需要循环的次数（每次取20条）
            for offset in range(100, codeNums, 100):
                someCode = stock_tools.get_some_code(offset, 100)
                for code in someCode:
                    # if code[0] not in existCodes_new:
                        print("更新" + str(code) + "数据开始")
                        # self.update_base_data_battch(code,stockinfo_second_date)
                        #
                        stock_tools.update_cycle_data(code, self.current_date,stockinfo_second_date)

        except Exception as e:
            logger.error(f"报错：get_zh_stocks方法异常：{e}")
            return None

    def update_base_data_battch(self, code,stockinfo_second_date):
        """
        1-data:根据code+date获取对应的价格；
        2-更新stockbase表的cycle_data、cycle_week_data字段
            ①当code为空等时，需要重新去获取day_history、week_history;
            ②当code不为空，直接去计算对应的day_history、week_history;
        3-更新stockinfo[date]表的日、周 周期数据（当最少有60天的数据时才去更新）
        :param code: 
        :param stockinfo_second_date: 
        :return: 
        """
        try:
            # 1-data:根据code+date获取对应的价格；
            data = stock_tools.get_stock_info_from_stockinfo(code[0],self.current_date)
            # 如果data为空，则返回
            if data is None:
                return None

            # 2 - 更新stockbase表的cycle_data、cycle_week_data字段
            #     ①当code为空等时，需要重新去获取day_history、week_history;
            #     ②当code不为空，直接去计算对应的day_history、week_history;
            if code[4] is None or code[4] == '' or code[4] == '[]' or int(ast.literal_eval(code[4])[-1][:10].replace("-", "")) < int(stockinfo_second_date):
                # 获取当前code的历史日周期数据  周周期数据
                day_history = stock_tools.get_stock_daily_history(code[1], self.current_date)
                week_history = stock_tools.get_stock_weekly_history(code[1])
            else:
                day_history = eval(code[4])
                week_history = eval(code[5])

                temp_list,now_time = [],datetime.datetime.now().strftime("%Y-%m-%d")
                new_day_data = f"{now_time},0.01,{data[0][1]}"
                temp_list.append(new_day_data)
                if day_history[-1].split(",")[0] != now_time:
                    day_history = day_history[1:] + temp_list
                else:
                    day_history = day_history[:-1] + temp_list

                # 2 取历史最新的一周的日期，再取当天日期，判断是否是同一周，如果是则更新最新的一周数据，否则则添加新的一周数据
                his_new_week = week_history[-1].split(",")[0]
                is_same_week = stock_tools.is_same_week(now_time,his_new_week)
                if is_same_week:
                    week_history = week_history[:-1] + temp_list
                else:
                    week_history = week_history[1:] + temp_list

            week_history = week_history[-100:] if len(week_history) >= 100 else week_history
            #将日周期数据更新至stockbase表中的cycle_data字段中
            stock_tools.update_stockbase_cycle_data(code[1], day_history,week_history)

            # 3-更新stockinfo[date]表的日、周 周期数据（当最少有60天的数据时才去更新）
            if len(day_history) > 60:
                # 4、处理日-周期数据  5、处理周-周期数据 6、拼接update SQL
                sql = stock_tools.update_stockinfo_date(data, day_history,week_history, self.current_date)
                # 执行update   SQL
                msg = utils.update_data(sql)
                logger.info("更新" + str(code[:4]) + ",执行结果：" + str(msg) + "\n更新info表的sql:" + sql)
        except Exception as e:
            logger.error(str(e))
            print(str(code[:4]) + "更新数据报错：" + str(e))

    def update_data_result(self):
        """更新盘后数据：涨停结果、sign标记"""
        try:
            # 1、更新盘后涨跌停结果
            stock_tools.update_limit_result(self.current_date)
            logger.info("第四步：更新盘后涨跌停结果--完成")
            # 2、更新粗选+精选的sign标记
            stock_tools.get_stocks_codes(self.current_date)
            logger.info("第四步：导出粗选+精选完成")
            # 3、更新十字星的sign标记
            stock_tools.get_ten_star(self.current_date)
            logger.info("第四步：导出十字星完成")
        except Exception as e:
            logger.info("第四步：更新盘后涨跌停结果 +sign标记--报错" + str(e))

    def create_stockinfo_table(self, table_name):
        """创建stockinfo表"""
        try:
            pass
        except Exception as e:
            logger.error(f"创建表 {table_name} 时出错: {e}")

    def test(self):

        # 1更新基础数据
        logger.info("第二步:更新基础数据 ,调用self.update_base_data()方法")
        self.update_base_data()
        # # 4更新盘后涨跌停结果 +sign标记
        # logger.info("第四步：更新盘后涨跌停结果 +sign标记")
        # self.update_data_result()


if __name__ == '__main__':
    ass = AnalysisStocks()
    tf = stock_tools.check_isBusinessTime()
    if tf:
        ass.test()
    else:
        logger.info("Today is not business day!!!")
