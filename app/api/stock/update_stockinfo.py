# -*- coding: utf-8 -*-
# @Author     : yangkang
"""
【当前只完成了深市的数据统计、分析、汇总】
1根据当前系统,设置默认文件目录
2设置时间范围（默认取当天数据，如果自定义时间范围，会去切割时间段，循环去获取保存数据）
3获取深市数据，并保存至stockinfo[date]表
4根据收盘数据，更新stockinfo[date]表的其他数据
5更新自选
6发送邮件：信息汇总+高振幅数据
"""
import sys, os
import time
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append('/opt/project/stock')
import pandas as pd
from app.common.logger import logger
from app.common import utils
from app.tools import stock_tool
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor
from app.config.env_conf import ENV_INFO
from app.api.stock import add_eastmoney_zixuan_group
import random
from datetime import datetime
from dateutil.relativedelta import relativedelta


class UpdateStockInfo:
    def __init__(self):
        # 获取当前日期
        self.current_date = datetime.now().strftime("%Y%m%d")
        self.format_date = f"{self.current_date[:4]}-{self.current_date[4:6]}-{self.current_date[6:]}"


    def get_path_by_sys(self):
        """根据当前系统   设置默认目录"""
        try:
            host_os = utils.get_host_os()
            self.file_addr_path = "D:\yangkang\stock\data\stocks_file\\"
            if host_os == 'Linux':
                logger.info("当前系统为Linux")
                self.file_addr_path = "/opt/project/stock/data/stocks_file/"
        except Exception as e:
            logger.error(str(e))
            logger.error("当前系统不支持")
    def get_sz_stocks(self):
        """
        获取深市数据
        1-URL：https://www.szse.cn/market/trend/index.html
        :return:
        """
        try:
            # 框定时间范围
            stocks_file = f"{self.file_addr_path}szse_stocks_data{self.begin_date}_{self.end_date}.xlsx"
            sz_data = None

            # 检查文件是否存在
            if os.path.exists(stocks_file):
                # 如果文件存在，直接从文件读取数据
                logger.info(f"从文件 {stocks_file} 读取数据")
                sz_data = pd.read_excel(stocks_file, dtype={'证券代码': str})
                # 检查数据量，如果小于5000条则重新获取
                if len(sz_data) < 2000:
                    logger.info(f"文件数据量不足（{len(sz_data)}条），重新调用接口获取数据")
                    sz_data = None
            # 如果没有数据或数据量不足，调用接口获取数据
            if sz_data is None:
                logger.info("调用深市接口 获取深市数据并保存为Excel文件")
                sz_data = stock_tool.get_sz_stocks_battch(stocks_file,self.begin_date,self.end_date)
            logger.info(sz_data.head(5))
            return sz_data
        except Exception as e:
            logger.error(f"报错：get_zh_stocks方法异常：{e}")
            return None

    def process_single_row(self, index_row, table_name):
        """处理单行数据"""
        index, row = index_row
        try:
            # 从DataFrame中提取数据
            # 计算涨停价、跌停价
            yestoday_price_close = row.get('前收', 0) if pd.notna(row.get('前收', 0)) else 0
            price = row.get('今收', 0) if pd.notna(row.get('今收', 0)) else 0
            price_raise_limit, price_down_limit = stock_tool.calculate_price_by_code(row.get('证券代码', ''),
                                                                                     yestoday_price_close)
            # 拼装数据
            insert_data = {
                "index": index,
                "date": row.get('交易日期', 0) if pd.notna(row.get('交易日期', 0)) else 0,
                "table_name": table_name,
                "price_raise_limit": price_raise_limit,
                "price_down_limit": price_down_limit,
                "now_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "row": row,
                "price": price,
                "yestoday_price_close": yestoday_price_close,
                "rise_num": round(price - yestoday_price_close, 2)
            }
            res = stock_tool.insert_data_to_stockinfo(insert_data)
            return res
        except Exception as e:
            logger.error(f"处理行数据时出错，索引 {index}: {e}")
            return None

    def save_sz_stocks(self,sz_data):
        """保存数据至stockinfo表"""
        """根据当前所在年月，自动判断存在对应的尾号的表，如果表存在则直接存入，表不存在则先创建表再存入"""
        try:
            # 根据当前年月生成表名
            table_name = f"stockinfo{self.current_date[:6]}"
            logger.info(f"当前数据存入表名：{table_name}")

            # 检查表是否存在，如果不存在则创建
            if not stock_tool.check_table_exists(table_name):
                logger.info(f"表 {table_name} 不存在，创建表")
                result = stock_tool.create_stockinfo_table(table_name)
                # 如果创建失败，直接结束
                if result["status"] == False:
                    logger.error(f"创建表 {table_name} 失败，程序结束")
                    return  # 或者使用 sys.exit() 强制退出

            # 使用线程池处理数据
            with ThreadPoolExecutor(max_workers=10) as executor:
                # 准备数据
                data_to_process = [(index, row) for index, row in sz_data.iterrows()]
                # 提交任务
                futures = [executor.submit(self.process_single_row, item, table_name) for item in data_to_process]
                # 等待完成
                for future in concurrent.futures.as_completed(futures):
                    try:
                        result = future.result()
                    except Exception as e:
                        logger.error(f"线程执行出错: {e}")
                #总数
                total = len(data_to_process)
                print(f"处理完成，总数：{total}")
            # # 遍历DataFrame，将数据插入数据库
            # for index, row in sz_data.iterrows():
            #     # 从DataFrame中提取数据
            #     code = row.get('证券代码', '')
            #     # 计算涨停价、跌停价
            #     yestoday_price_close = row.get('前收', 0) if pd.notna(row.get('前收', 0)) else 0
            #     price = row.get('今收', 0) if pd.notna(row.get('今收', 0)) else 0
            #     price_raise_limit, price_down_limit = stock_tool.calculate_price_by_code(row.get('证券代码', ''),yestoday_price_close)
            #     # 拼装数据
            #     insert_data = {
            #         "index":index,
            #         "date":row.get('交易日期', 0) if pd.notna(row.get('交易日期', 0)) else 0,
            #         "table_name":table_name,
            #         "price_raise_limit": price_raise_limit,
            #         "price_down_limit": price_down_limit,
            #         "now_date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            #         "row": row,
            #         "price": price,
            #         "yestoday_price_close": yestoday_price_close,
            #         "rise_num": round(price - yestoday_price_close, 2)
            #     }
            #     res = stock_tool.insert_data_to_stockinfo(insert_data)
        except Exception as e:
            logger.error(f"报错：save_sz_stocks：{e}")

    def update_sz_stocks(self):
        """
        1-从最新的stockinfo表查sz的数量，然后循环处理
        2-循环数据-
        :return:
        """
        """更新数据至stockinfo表"""
        try:
            # 1-从最新的stockinfo表查sz的数量，然后循环处理
            table_name = f"stockinfo{self.current_date[:6]}"
            sz_codes = stock_tool.get_sz_stocks_from_stockinfo(table_name, self.current_date)
            logger.info(f"从最新的stockinfo表查sz的数量:{len(sz_codes)}")

            def process_single_stock(code_tuple):
                """处理单只股票的数据更新"""
                try:
                    code = code_tuple[0]
                    # 根据code去stockinfo的所有表中查询对应的数据
                    code_stock_data = stock_tool.get_stockinfo_by_code(code, self.current_date)
                    # 根据历史数据，计算各周期价格
                    zhouqi_data = stock_tool.calculate_zhouqi_price_by_code(code_stock_data)
                    # 更新stockinfo表中的周期价格数据
                    stock_tool.update_stockinfo_zhouqi_data(zhouqi_data, table_name)
                    logger.info(f"code:{code},日期{self.current_date}处理完成")
                    print(f"code:{code},日期{self.current_date}处理完成")
                    return True
                except Exception as e:
                    logger.error(f"处理股票{code_tuple[0]}时出错: {e}")
                    return False

            # 使用线程池处理数据
            with ThreadPoolExecutor(max_workers=10) as executor:
                # 准备数据
                data_to_process = sz_codes
                # 提交任务
                futures = [executor.submit(process_single_stock, code_tuple) for code_tuple in data_to_process]
                # 等待完成
                for future in concurrent.futures.as_completed(futures):
                    try:
                        result = future.result()
                    except Exception as e:
                        logger.error(f"线程执行出错: {e}")
                # 总数
                total = len(data_to_process)
                logger.info(f"处理完成，总数：{total}")
        except Exception as e:
            logger.error(f"报错：update_sz_stocks：{e}")

    def update_sh_stocks(self):
        """
        1-从最新的stockinfo表查sh的数量，然后循环处理
        2-循环数据-
        :return:
        """
        """更新数据至stockinfo表"""
        try:
            # 1-从最新的stockinfo表查sz的数量，然后循环处理
            table_name = f"stockinfo{self.current_date[:6]}"
            sh_codes = stock_tool.get_sh_stocks_from_stockinfo(table_name, self.current_date)
            logger.info(f"从最新的stockinfo表查sh的数量:{len(sh_codes)}")

            def process_single_stock(code_tuple):
                """处理单只股票的数据更新"""
                try:
                    code = code_tuple[0]
                    # 根据code去stockinfo的所有表中查询对应的数据  获取历史数据
                    code_stock_data = stock_tool.get_stockinfo_by_code(code, self.current_date)
                    # 根据历史数据计算周期价格
                    zhouqi_data = stock_tool.calculate_zhouqi_price_by_code(code_stock_data)
                    # 更新stockinfo表中的周期价格数据
                    stock_tool.update_stockinfo_zhouqi_data(zhouqi_data, table_name)
                    logger.info(f"code:{code},日期{self.current_date}处理完成")
                    print(f"code:{code},日期{self.current_date}处理完成")
                    return True
                except Exception as e:
                    logger.error(f"处理股票{code_tuple[0]}时出错: {e}")
                    return False

            # 使用线程池处理数据
            with ThreadPoolExecutor(max_workers=10) as executor:
                # 准备数据
                data_to_process = sh_codes
                # 提交任务
                futures = [executor.submit(process_single_stock, code_tuple) for code_tuple in data_to_process]
                # 等待完成
                for future in concurrent.futures.as_completed(futures):
                    try:
                        result = future.result()
                    except Exception as e:
                        logger.error(f"线程执行出错: {e}")
                # 总数
                total = len(data_to_process)
                logger.info(f"处理完成，总数：{total}")
        except Exception as e:
            logger.error(f"报错：update_sz_stocks：{e}")

    def get_sh_stocks(self):
        """
        获取沪市数据
        1-URL：https://yunhq.sse.com.cn:32042/v1/sh1/list/exchange/equity
        :return:
        """
        try:
            # 框定时间范围
            sh_stocks_file = f"{self.file_addr_path}sh_stocks_data{self.current_date}.xlsx"
            sh_data = None

            # 检查文件是否存在
            if os.path.exists(sh_stocks_file):
                # 如果文件存在，直接从文件读取数据
                logger.info(f"从文件 {sh_stocks_file} 读取数据")
                sh_data = pd.read_excel(sh_stocks_file, dtype={'证券代码': str})
                # 检查数据量，如果小于5000条则重新获取
                if len(sh_data) < 2000:
                    logger.info(f"文件数据量不足（{len(sh_data)}条），重新调用接口获取数据")
                    sh_data = None
            # sh_data，调用接口获取数据
            if sh_data is None:
                logger.info("调用沪市接口 获取沪市数据并保存为Excel文件")
                sh_data = stock_tool.get_sh_stocks_battch(sh_stocks_file,self.begin_date,self.end_date)
            logger.info(sh_data.head(5))
            return sh_data
        except Exception as e:
            logger.error(f"报错：get_sh_stocks方法异常：{e}")
            return None

    def save_sh_stocks(self,sh_data):
        """保存数据至stockinfo表"""
        """根据当前所在年月，自动判断存在对应的尾号的表，如果表存在则直接存入，表不存在则先创建表再存入"""
        try:
            # 根据当前年月生成表名
            table_name = f"stockinfo{self.current_date[:6]}"
            logger.info(f"当前数据存入表名：{table_name}")

            # 检查表是否存在，如果不存在则创建
            if not stock_tool.check_table_exists(table_name):
                logger.info(f"表 {table_name} 不存在，创建表")
                result = stock_tool.create_stockinfo_table(table_name)
                # 如果创建失败，直接结束
                if result["status"] == False:
                    logger.error(f"创建表 {table_name} 失败，程序结束")
                    return  # 或者使用 sys.exit() 强制退出

            # 使用线程池处理数据
            with ThreadPoolExecutor(max_workers=10) as executor:
                # 准备数据
                data_to_process = [(index, row) for index, row in sh_data.iterrows()]
                # 提交任务
                futures = [executor.submit(self.process_single_row, item, table_name) for item in data_to_process]
                # 等待完成
                for future in concurrent.futures.as_completed(futures):
                    try:
                        result = future.result()
                    except Exception as e:
                        logger.error(f"线程执行出错: {e}")
                #总数
                total = len(data_to_process)
                print(f"处理完成，总数：{total}")
        except Exception as e:
            logger.error(f"报错：save_sz_stocks：{e}")

    def update_sign_stockinfo(self):
        """
        给stock的sign打标记
        :return:
        """
        try:
            # 2、更新粗选+精选的sign标记
            stock_tool.get_stocks_codes(self.current_date)
            logger.info("导出粗选+精选完成")
            # 3、更新十字星的sign标记
            stock_tool.get_ten_star(self.current_date)
            logger.info("导出十字星完成")
            # 4、更新selected_days
            stock_tool.update_stock_selected_days(self.current_date)
            logger.info("更新selected_days字段-完成")
            # 5、更新level
            stock_tool.update_stock_level(self.current_date)
            logger.info("更新level字段-完成")
            # 6、汇总效应数据至stock_effect_data表
            stock_tool.insert_make_effect_data(self.current_date,self.format_date)
        except Exception as e:
            logger.error(f"报错：update_sign_stockinfo：{e}")

    def stock_sendMail(self):
        '''将导出后的文件（codes+picture）通过邮件发送'''
        try:
            #从库里查询效应数据
            regular_nums, codes_nums, tenstar_nums = stock_tool.get_make_effect_data(self.current_date)

            mail_data = {
                "sender": "akaliyk@163.com",
                "recivers": ENV_INFO["mails"]["mailto_list"],
                # "recivers": ['964497701@qq.com'],
                "subject": "stock_codes+效应数据折线图",
                "mainText": f"数据已恢复更新，优先查看顺序：\n小十字星-codes_ten_star: {tenstar_nums},\n精选-codes_regular_5day: {regular_nums},\n粗选-codes: {codes_nums},\n\nlimit-news:\n",
            }
            # 从库里查询 天地板、地天板新闻  查询当天的新闻
            news = stock_tool.get_limit_news(datetime.now().strftime("%Y-%m-%d"))
            # 往mail_data["mainText"]增加文案，如果有新闻，则循环添加文案，如果没有，则添加暂无
            mail_data["mainText"] += '\n'.join(new[0] for new in news) if news else "暂无"

            # 从库里查询 高振幅的数据
            codes_amplitude = stock_tool.get_codes_amplitude(datetime.now().strftime("%Y-%m-%d"))
            # 往mail_data["mainText"]增加文案，如果有新闻，则循环添加文案，如果没有，则添加暂无
            mail_data["mainText"] += "\n\n高振幅排行榜：\n代码\t名称\t振幅(%)\t涨跌幅(%)\t标识\n"
            mail_data["mainText"] += '\n'.join(f"{ca[0]}\t{ca[1]}\t{ca[2]}\t{ca[3]}\t{ca[4]}" for ca in codes_amplitude) if codes_amplitude else "暂无"
            result = utils.common_sendMail_linux(mail_data)
            logger.info("第六步：发送邮件--信息汇总+折线图完成")
            return result
        except Exception as e:
            logger.error("第六步：发送邮件--信息汇总+折线图--报错："+str(e))
            return False

    def update_zixuan(self):
        '''6判断邮件发送结果，如果发送成功，则走下一步去替换自选；如果失败，则跳过'''
        logger.info("第五步：更新自选列表--开始")
        uz = add_eastmoney_zixuan_group.UpdateZixuan()
        uz.test(self.current_date)
        logger.info("第五步：更新自选列表--结束")


    def deal_sz_data(self):
        """处理sz数据"""
        try:
            # 2设置时间范围（默认取当天数据，如果自定义时间范围，会去切割时间段，循环去获取保存数据）
            # self.begin_date = '20240601'
            self.begin_date = self.current_date
            self.end_date = self.current_date
            date_ranges = stock_tool.split_date_range(self.begin_date, self.end_date)
            logger.info(f"第二步:设置时间范围，时间段列表: {date_ranges}")
            print(f"第二步:设置时间范围，时间段列表: {date_ranges}")

            # 3获取深市数据，并保存至stockinfo[date]表
            for begin_date, end_date in date_ranges[::-1]:
                self.begin_date, self.end_date = begin_date, end_date
                # 3获取深市数据
                logger.info(
                    f"第三步-1:获取深市数据,处理时间段: {begin_date} 到 {end_date},调用self.get_sz_stocks()方法")
                print(f"第三步-1:获取深市数据,处理时间段: {begin_date} 到 {end_date},调用self.get_sz_stocks()方法")
                sz_data = self.get_sz_stocks()
                # 3保存数据
                logger.info(
                    f"第三步-2:保存数据至stockinfo{self.current_date[:6]}表,调用self.save_sz_stocks(sz_data)方法")
                print(f"第三步-2:保存数据至stockinfo{self.current_date[:6]}表,调用self.save_sz_stocks(sz_data)方法")
                self.save_sz_stocks(sz_data)

            logger.info("第四步:根据收盘数据，更新stockinfo[date]表的其他数据,调用self.update_sz_stocks()方法")
            print("第四步:根据收盘数据，更新stockinfo[date]表的其他数据,调用self.update_sz_stocks()方法")
            self.update_sz_stocks()
            # 批量更新数据，指定时间范围
            # dates = ['20251105','20251104','20251103','20251031','20251030','20251029','20251028','20251027','20251024','20251023','20251022','20251021','20251020']
            # for date in dates:
            #     self.current_date = date
            #     self.update_sz_stocks()
            # self.current_date = '20251106'
        except Exception as e:
            logger.error(f"报错：deal_sz_data：{e}")

    def deal_sh_data(self):
        """处理sh数据"""
        try:
            # 3获取沪市数据，并保存至stockinfo[date]表
            self.begin_date, self.end_date = self.current_date,self.current_date
            # 3获取沪市数据
            logger.info(f"第三步-1:获取沪市数据,处理时间段: {self.begin_date} 到 {self.end_date},调用self.get_sh_stocks()方法")
            print(f"第三步-1:获取沪市数据,处理时间段: {self.begin_date} 到 {self.end_date},调用self.get_sh_stocks()方法")
            sh_data = self.get_sh_stocks()
            # 3保存数据
            logger.info(f"第三步-2:保存数据至stockinfo{self.current_date[:6]}表,调用self.save_sh_stocks(sh_data)方法")
            print(f"第三步-2:保存数据至stockinfo{self.current_date[:6]}表,调用self.save_sh_stocks(sh_data)方法")
            self.save_sh_stocks(sh_data)

            logger.info("第四步:根据收盘数据，更新stockinfo[date]表的其他数据,调用self.update_sh_stocks()方法")
            print("第四步:根据收盘数据，更新stockinfo[date]表的其他数据,调用self.update_sh_stocks()方法")
            self.update_sh_stocks()
        except Exception as e:
            logger.error(f"报错：deal_sz_data：{e}")

    def get_sh_history(self):
        try:
            # 拿到 所需要更新的code列表
            # codes = ['600000']
            codes = stock_tool.get_sh_codes_from_db()
            for code in codes:
                time.sleep(random.uniform(0, 3))
                # 从东财获取数据
                # df_code = stock_tool.get_sh_history_data(code[0],code[1], "20240601", "20251110")
                # 从新浪获取数据
                df_code = stock_tool.get_sh_history_data_sina(code[0], code[1], "20240601", "20251110")
                # 准备数据
                data_to_process = [(index, row) for index, row in df_code.iterrows()]
                # 使用线程池处理数据，每个任务单独计算table_name
                with ThreadPoolExecutor(max_workers=10) as executor:
                    # 为每个数据项创建独立的任务，传入item和计算table_name所需的函数
                    futures = []
                    for item in data_to_process:
                        index, row = item
                        # 为每个任务单独计算table_name
                        table_name = f"stockinfo{str(row.get('交易日期')).replace('-', '')[:6]}"
                        futures.append(executor.submit(self.process_single_row, item, table_name))
                    # 等待完成
                    for future in concurrent.futures.as_completed(futures):
                        try:
                            result = future.result()
                        except Exception as e:
                            logger.error(f"线程执行出错: {e}")
                # 总数
                total = len(data_to_process)
                print(f"处理完成，总数：{total}")
        except Exception as e:
            logger.error(f"报错：get_sh_history：{e}")

    def test(self):

        # 1设置默认文件目录
        logger.info("第一步:根据当前系统,设置默认文件目录,调用self.get_path_by_sys()方法")
        print("第一步:根据当前系统,设置默认文件目录,调用self.get_path_by_sys()方法")
        self.get_path_by_sys()

        # 获取深市数据，保存至stockinfo[date]表
        self.deal_sz_data()

        #获取沪市数据，保存至stockinfo[date]表
        self.deal_sh_data()

        # 5汇总数据，给数据sign打标
        logger.info("第五步：汇总数据，给数据sign打标,调用self.update_sign_stockinfo()方法")
        print("第五步：汇总数据，给数据sign打标,调用self.update_sign_stockinfo()方法")
        self.update_sign_stockinfo()

        # 6更新自选列表
        result = "success"
        logger.info("第六步：更新自选列表,调用self.update_zixuan()方法")
        print("第六步：更新自选列表,调用self.update_zixuan()方法")
        if result == "success":
            self.update_zixuan()

        # 7发送邮件：信息汇总+高振幅数据
        logger.info("第七步：发送邮件--信息汇总+折线图,调用self.stock_sendMail()方法")
        print("第七步：发送邮件--信息汇总+折线图,调用self.stock_sendMail()方法")
        result = self.stock_sendMail()

    def test_demo(self):
        """补充历史数据"""
        self.current_date = '20260302'

        # previous_month_str = (datetime.strptime(self.current_date[:6], "%Y%m") - relativedelta(months=1)).strftime("%Y%m")
        # stock_tool.update_stock_selected_days(self.current_date)
        # stock_tool.update_stock_level(self.current_date)
        self.update_zixuan()


        # self.format_date = f"{self.current_date[:4]}-{self.current_date[4:6]}-{self.current_date[6:]}"
        # table_name = f"stockinfo{self.current_date[:6]}"
        # date = self.format_date
        # stock_tool.insert_make_effect_data(self.current_date, self.format_date)
        # print("补充历史数据完成")
        #
        # # self.get_sh_history()
        # # self.current_date = '20251112'
        # for date in ['20251111', '20251110', '20251107','20251106','20251105', '20251104', '20251103', '20251031', '20251030', '20251029']:
        #     self.current_date = date
        #     self.deal_sh_data()


if __name__ == '__main__':
    usi = UpdateStockInfo()
    tf = stock_tool.check_isBusinessTime()
    if tf:
        usi.test()
        # usi.test_demo()
    else:
        logger.info("Today is not business day!!!")
