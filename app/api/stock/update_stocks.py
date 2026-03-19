# -*- coding: utf-8 -*-
# @Author     : yangkang
"""
【完成】1获取到当日数据，存到stockinfo202510表中（通过akshare获取）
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

class UpdateStocks:
    def __init__(self):
        # 获取当前日期
        self.current_date = datetime.datetime.now().strftime("%Y%m%d")
        # self.current_date = '20251031'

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

    def get_zh_stocks(self):
        """调akshare库的接口获取数据"""
        try:
            stocks_file = f"{self.file_addr_path}stock_zh_a_spot_em{self.current_date}.xlsx"
            stocks_sh = None

            # 检查文件是否存在
            if os.path.exists(stocks_file):
                # 如果文件存在，直接从文件读取数据
                logger.info(f"从文件 {stocks_file} 读取数据")
                stocks_sh = pd.read_excel(stocks_file, dtype={'代码': str})
                # 检查数据量，如果小于5000条则重新获取
                if len(stocks_sh) < 5000:
                    logger.info(f"文件数据量不足（{len(stocks_sh)}条），重新调用接口获取数据")
                    stocks_sh = None

            # 如果没有数据或数据量不足，调用接口获取数据
            if stocks_sh is None:
                logger.info("调用 ak.stock_zh_a_spot_em() 接口获取数据")
                stocks_sh = ak.stock_zh_a_spot_em()
                # 将数据导出到Excel文件
                stocks_sh.to_excel(stocks_file, index=False)
                logger.info(f"数据保存到文件 {stocks_file}")

            logger.info(stocks_sh.head(5))
            return stocks_sh
        except Exception as e:
            logger.error(f"报错：get_zh_stocks方法异常：{e}")
            return None

    def save_stocks_data(self, stocks_data):
        """保存数据至stockinfo表"""
        """根据当前所在年月，自动判断存在对应的尾号的表，如果表存在则直接存入，表不存在则先创建表再存入"""
        try:
            # 根据当前年月生成表名
            table_name = f"stockinfo{self.current_date[:6]}"
            logger.info(f"当前数据存入表名：{table_name}")

            # 检查表是否存在，如果不存在则创建
            if not self.check_table_exists(table_name):
                logger.info(f"表 {table_name} 不存在，创建表")
                self.create_stockinfo_table(table_name)

            for index, row in stocks_data.iloc[::-1].iterrows():
                # 从DataFrame中提取数据
                # 计算涨停价、跌停价
                yestoday_price_close = row.get('昨收', 0) if pd.notna(row.get('昨收', 0)) else 0
                price_raise_limit,price_down_limit = stock_tools.calculate_price_by_code(row.get('代码', ''),yestoday_price_close)

                # 当前时间
                now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                # 连接数据库
                db = DB(DATABASES["stock"])
                # 构建SQL语句 - 使用INSERT ... ON DUPLICATE KEY UPDATE
                sql = f"""
                        INSERT INTO {table_name} (
                            date, code, name, price, rise_rate, rise_num, business_vol, trading_vol,
                            price_amplitude, price_highest, price_lowest, yestoday_price_close,
                            qrr, exchange_rate, pe, pb, market_cap, circulating_market_cap,
                            rate_change, price_change_5min, price_change_60day, price_change_year_begin,
                            price_raise_limit,price_down_limit,last_changed_date, creation_date
                        ) VALUES (
                            '{self.current_date}','{row.get('代码', '')}','{row.get('名称', '')}',
                            {row.get('最新价', 0) if pd.notna(row.get('最新价', 0)) else 0},
                            {row.get('涨跌幅', 0) if pd.notna(row.get('涨跌幅', 0)) else 0},
                            {row.get('涨跌额', 0) if pd.notna(row.get('涨跌额', 0)) else 0},
                            {row.get('成交量', 0) if pd.notna(row.get('成交量', 0)) else 0},
                            {row.get('成交额', 0) if pd.notna(row.get('成交额', 0)) else 0},
                            {row.get('振幅', 0) if pd.notna(row.get('振幅', 0)) else 0},
                            {row.get('最高', 0) if pd.notna(row.get('最高', 0)) else 0},
                            {row.get('最低', 0) if pd.notna(row.get('最低', 0)) else 0},
                            {row.get('昨收', 0) if pd.notna(row.get('昨收', 0)) else 0},
                            {row.get('量比', 0) if pd.notna(row.get('量比', 0)) else 0},
                            {row.get('换手率', 0) if pd.notna(row.get('换手率', 0)) else 0},
                            {row.get('市盈率-动态', 0) if pd.notna(row.get('市盈率-动态', 0)) else 0},
                            {row.get('市净率', 0) if pd.notna(row.get('市净率', 0)) else 0},
                            {row.get('总市值', 0) if pd.notna(row.get('总市值', 0)) else 0},
                            {row.get('流通市值', 0) if pd.notna(row.get('流通市值', 0)) else 0},
                            {row.get('涨速', 0) if pd.notna(row.get('涨速', 0)) else 0},
                            {row.get('5分钟涨跌', 0) if pd.notna(row.get('5分钟涨跌', 0)) else 0},
                            {row.get('60日涨跌幅', 0) if pd.notna(row.get('60日涨跌幅', 0)) else 0},
                            {row.get('年初至今涨跌幅', 0) if pd.notna(row.get('年初至今涨跌幅', 0)) else 0},
                            {price_raise_limit},
                            {price_down_limit},
                            '{now}','{now}'
                        ) ON DUPLICATE KEY UPDATE
                            code = VALUES(code),
                            name = VALUES(name),
                            price = VALUES(price),
                            rise_rate = VALUES(rise_rate),
                            rise_num = VALUES(rise_num),
                            business_vol = VALUES(business_vol),
                            trading_vol = VALUES(trading_vol),
                            price_amplitude = VALUES(price_amplitude),
                            price_highest = VALUES(price_highest),
                            price_lowest = VALUES(price_lowest),
                            yestoday_price_close = VALUES(yestoday_price_close),
                            qrr = VALUES(qrr),
                            exchange_rate = VALUES(exchange_rate),
                            pe = VALUES(pe),
                            pb = VALUES(pb),
                            market_cap = VALUES(market_cap),
                            circulating_market_cap = VALUES(circulating_market_cap),
                            rate_change = VALUES(rate_change),
                            price_change_5min = VALUES(price_change_5min),
                            price_change_60day = VALUES(price_change_60day),
                            price_change_year_begin = VALUES(price_change_year_begin),
                            price_raise_limit = VALUES(price_raise_limit),
                            price_down_limit = VALUES(price_down_limit),
                            last_changed_date = VALUES(last_changed_date),
                            creation_date = VALUES(creation_date)
                        """
                res = db.insert(sql, 'stock')
                logger.info(f"代码：{row.get('代码', '')},更新数据执行结果：{res}")
                print(f"代码：{row.get('代码', '')},更新数据执行结果：{res}")
        except Exception as e:
            logger.error(f"报错：save_stocks_data方法异常：{e}")

    def check_table_exists(self, table_name):
        """检查表是否存在"""
        try:
            db = DB(DATABASES["stock"])
            sql = f"SHOW TABLES LIKE '{table_name}'"
            result = db.query(sql, 'stock')
            logger.info(f"检查表是否存在时结果: {result}")
            return len(result["data"]) > 0
        except Exception as e:
            logger.error(f"检查表是否存在时出错: {e}")
            return False

    def create_stockinfo_table(self, table_name):
        """创建stockinfo表"""
        try:
            db = DB(DATABASES["stock"])
            sql = f"""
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
              `sign` bigint DEFAULT NULL COMMENT '标记:十字星=1，精选=2，粗选=3，\r\n十字星+精选=4，\r\n十字星+粗选=5',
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
              `defind15` decimal(12,2) DEFAULT NULL COMMENT '自定义字段15',
              `defind16` decimal(12,2) DEFAULT NULL COMMENT '自定义字段16',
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
            res = db.execute(sql, 'stock')
            logger.info(f"表 {table_name} 创建成功,创建表执行结果：{res}")
        except Exception as e:
            logger.error(f"创建表 {table_name} 时出错: {e}")

    def test(self):

        # 1设置默认文件目录
        logger.info("第一步:根据当前系统,设置默认文件目录,调用self.get_path_by_sys()方法")
        self.get_path_by_sys()
        # 2获取数据
        logger.info("第二步:调akshare库的接口获取数据,调用self.get_zh_stocks()方法")
        stocks_data = self.get_zh_stocks()
        # 3保存数据
        logger.info("第三步:保存数据至stockinfo202510表,调用self.save_stocks_data(stocks_data)方法")
        self.save_stocks_data(stocks_data)


if __name__ == '__main__':
    us = UpdateStocks()
    tf = stock_tools.check_isBusinessTime()
    if tf:
        us.test()
    else:
        logger.info("Today is not business day!!!")
