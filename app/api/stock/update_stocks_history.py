# -*- coding: utf-8 -*-
# @Author     : yangkang
"""
1、更新收盘数据-通过历史数据更新
"""

import akshare as ak
from app.common.db import DB
from app.config.db_conf import DATABASES
import requests

class UpdateStocks:
    def __init__(self):
        pass

    def get_sh_stocks(self):
        try:
            stocks_sh = ak.stock_sh_a_spot_em()
            print(stocks_sh)
        except Exception as e:
            print(e)

    def get_sz_stocks(self):
        try:
            stocks_sz = ak.stock_sz_a_spot_em()
            print(stocks_sz)
        except Exception as e:
            print(e)

    def get_bj_stocks(self):
        try:
            stocks_bj = ak.stock_bj_a_spot_em()
            print(stocks_bj)
        except Exception as e:
            print(e)

    def get_stock_code_history(self,stock_code):
        """获取stock历史数据"""
        try:
            url = f"http://push2his.eastmoney.com/api/qt/stock/kline/get?secid={stock_code[1]}&ut=7eea3edcaed734bea9cbfc24409ed989&fields1=f1%2Cf2%2Cf3%2Cf4%2Cf5%2Cf6&fields2=f51%2Cf53%2Cf54%2Cf55%2Cf56%2Cf57%2Cf58%2Cf59%2Cf60%2Cf61%2Cf110%2Cf114&klt=101&fqt=0&beg=20251010&end=20251023&_=1623766962675"
            payload = {}
            headers = {}
            response = requests.request("GET", url, headers=headers, data=payload)
            print(response.json())
            pt = response.json()["data"]["klines"]
            return response.json()["data"]["klines"]
        except Exception as e:
            print(e)

    def get_stock_codes(self):
        """获取stock列表"""
        try:
            sql = f"""SELECT code,secid from stockbase s order by code"""
            db = DB(DATABASES["stock"])
            print(sql)
            res = db.query(sql)
            db.close()
            # print(res)
            return res['data']
        except Exception as e:
            print(e)

    def update_stock_data(self,stock_code):
        """根据stock列表，更新stock数据"""
        """2025-10-23,5.39,5.57,5.58,5.36,198830,109063215.88,4.07,2.96,0.16,3.97"""
        """ "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61", """
        """  f51:date,f53:price,f54:price_highest,f55:price_lowest,f57:trading_vol,f58:price_amplitude,f59:rise_rate,f60:rise_num,f61:exchange_rate """
        """INSERT INTO stock.stockinfo202510
(id, `date`, code, name, price, rise_rate, rise_num, business_vol, trading_vol, price_amplitude, price_highest, price_lowest, yestoday_price_close, qrr, exchange_rate, pe, pb, market_cap, circulating_market_cap, rate_change, price_change_5min, price_change_60day, price_change_year_begin, defind1, defind2, defind3, defind4, defind5, defind6, defind7, defind8, defind9, defind10, defind11, defind12, defind13, defind14, defind15, defind16, defind17, defind18, defind19, defind20, last_changed_date, creation_date)
VALUES(0, '', '', '', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '', '');"""

        try:
            code_history_data = self.get_stock_code_history(stock_code)
            for code_his in code_history_data:
                code_history = code_his.split(",")
                sql = f"""INSERT INTO stock.stockinfo202510 
                (date, code, price, price_highest, price_lowest,business_vol, trading_vol, price_amplitude, rise_rate,rise_num,exchange_rate)
                VALUES('{code_history[0]}', '{stock_code[0]}', {code_history[1]}, {code_history[2]}, {code_history[3]}, {code_history[4]}, {code_history[5]}, {code_history[6]}, {code_history[7]}, {code_history[8]}, {code_history[9]})"""
                db = DB(DATABASES["stock"])
                res = db.insert(sql)
                print(sql)
        except Exception as e:
            print(e)


    def test(self):
        #1、获取stock列表
        stock_codes = self.get_stock_codes()
        #2、根据stock列表，更新stock数据
        for stock_code in stock_codes:
            self.update_stock_data(stock_code)


if __name__ == '__main__':
    us = UpdateStocks()
    us.test()