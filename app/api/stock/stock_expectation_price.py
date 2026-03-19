# -*- coding: utf-8 -*-
# @Author     : yangkang
'''
1、指定stock池
2、获取stock的历史stockinfo数据
3、当前价--5--10--20--30--60--120
'''
import argparse
import sys,os
from pandas.core.config_init import pc_max_info_rows_doc
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append('/opt/project/stock')
from app.common import utils
from app.common.logger import logger
import requests,json
from app.tools import stock_tool
from app.common import stock_tools
from concurrent.futures import ThreadPoolExecutor



class StockExpectationPrice():
    def __init__(self):
        self.date = utils.get_current_datetime()
        self.headers = {
            "Accept": "*/*",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Cookie": "",
            "Referer": "https://quote.eastmoney.com/zixuan/?from=home",
        }

    def get_stockinfo_history(self,code):
        '''获取历史数据'''
        try:
            sql = f"""select CAST(price as FLOAT),CAST(price_5day as FLOAT),CAST(price_10day as FLOAT),CAST(price_20day as FLOAT),CAST(price_30day as FLOAT),CAST(price_60day as FLOAT) from stockinfo{self.date[:6]} where code = '{code}' order by `date` DESC  limit 31"""
            conditions = "CAST(price as FLOAT),CAST(price_5day as FLOAT),CAST(price_10day as FLOAT),CAST(price_20day as FLOAT),CAST(price_30day as FLOAT),CAST(price_60day as FLOAT),date"
            data = stock_tool.get_stockinfo_by_code(code,self.date[:8],conditions)
            # data = utils.get_initial_data(sql)['data']
            # print(data)
            days_dict, days_list = {}, [1, 5, 10, 20,30]
            if data[0][2] is None:
                for i in range(len(data)):
                    if i in days_list:
                        days_dict[i] = data[i]
            else:
                for i in range(len(data)):
                    if i + 1 in days_list:
                        days_dict[i + 1] = data[i]
            logger.info("历史各周期数据：" + str(days_dict))
            # loginfo.info("历史各周期数据："+str(days_dict))
            return days_dict
        except Exception as e:
            logger.error(str(e))

    def expectation_stock_prices(self,code, days_dict):
        '''price :最新价'''
        try:
            except_stock_prices, days_list = {}, [5, 10, 20,30]
            stock_data = stock_tool.get_sz_new_price(code) if int(code) < 600000 else stock_tool.get_sh_new_price(code)
            price,rate = float(stock_data['now']),float(stock_data['deltaPercent'])
            except_stock_prices[1] = price
            except_stock_prices['rate'] = rate
            for i in range(len(days_list)):
                except_stock_prices[days_list[i]] = round(
                    ((days_dict[1][i + 1] * days_list[i]) - days_dict[days_list[i]][0] + price) / days_list[i], 2)
            # print(except_stock_prices)
            return except_stock_prices
        except Exception as e:
            logger.error(str(e))
            return  {}

    def expectation_prices_by_code(self,codes):
        '''1根据code获取各周期数据；2根据各周期数据获取期望周期价'''
        # 期望的周期价格  集合  以code为维度
        except_code_days = {}
        # 根据code迭代
        def process_code(code):
            try:
                # 根据code查stockinfo表，查近20日的历史数据
                days_dict = self.get_stockinfo_history(code)
                # 根据code和历史数据，去计算期望的周期价格
                except_prices = self.expectation_stock_prices(code, days_dict)
                return code, except_prices
            except Exception as e:
                logger.error(f"处理code {code} 时出错: {str(e)}")
                return code, {}

        # 使用线程池并发处理
        with ThreadPoolExecutor(max_workers=10) as executor:  # 可根据实际情况调整线程数
            results = executor.map(process_code, codes)

        # 收集结果
        for code, except_prices in results:
            except_code_days[code] = except_prices
            logger.info("当前期望周期价：" + str(except_code_days))

        return except_code_days

    def getZixuanCodes(self,groupid):
        '''获取自选的code   # URL  ：g=1 -- 全部   g=11--短线   g=37--长线   g=21--十字星   g=22--regular   g=15--codes  g=42--AI筛选   g=27--放量'''
        try:
            # 3、查询需要添加自选的用户列表
            eastmoney_info = stock_tools.query_stock_user_info()
            self.headers['Cookie'] = eastmoney_info['yangkang']['cookie']
            codes = []
            url = f"https://myfavor.eastmoney.com/v4/webouter/gstkinfos"
            params = {
                "appkey": "d41d8cd98f00b204e9800998ecf8427e",
                "cb": "jQuery33107648874507322558_1698995929481",
                "g": groupid,
                "_": "1698995929571"
            }
            res = requests.get(url=url,params=params, headers=self.headers).text
            res_json = json.loads(res.split("(")[1].split(")")[0])
            # 获取自选的code列表，根据groupid决定取多少个
            if groupid == '1':
                stock_nums = min(7, len(res_json["data"]["stkinfolist"]))
                for rj in res_json["data"]["stkinfolist"][:stock_nums]:
                    codes.append(rj["security"][2:8])
            else:
                for rj in res_json["data"]["stkinfolist"]:
                    codes.append(rj["security"][2:8])
            logger.info("查询自选codes为：" + str(codes))
            return codes
        except Exception as e:
            logger.error(str(e))
            return ['000001','600000']

    def test(self,code=None, groupid='1'):
        try:
            if code:
                # 期望的周期价格  集合  以code为维度
                except_code_days = {}
                # 根据code查stockinfo表，查近30日的历史数据
                days_dict = self.get_stockinfo_history(code)
                # 根据code和历史数据，去计算期望的周期价格
                except_prices = self.expectation_stock_prices(code, days_dict)
                except_code_days[code] = except_prices
                logger.info("当前期望周期价：" + str(except_code_days))
            else:
                codes = self.getZixuanCodes(groupid)
                except_code_days = self.expectation_prices_by_code(codes)
                logger.info("当前期望周期价：" + str(except_code_days))
            return except_code_days
        except Exception as e:
            logger.error(e)



if __name__ == '__main__':
    sep = StockExpectationPrice()
    sep.test('600561')
    # sep.test()
