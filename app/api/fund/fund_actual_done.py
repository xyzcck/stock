# -*- coding: utf-8 -*-
# @Author     : yangkang
import threading
from datetime import datetime
from app.common.logger import logger
from app.api.fund.fund_tool import queryHistoryDoneDataByCode, insertActualDoneDataByCode, updateActualDoneDataFirstByCode, updateActualDoneDataByCode
from app.common import utils
from app.common.db import DB
from app.config.db_conf import DATABASES
'''
本class  给实际执行的操作使用
'''
class CreateFundDone():
    def __init__(self):
        self.date = utils.get_current_datetime()
        self.lock = threading.Lock()

    def addRecord(self,params, type):
        '''新插入第一条记录，或者没有可卖数量的'''
        try:
            # params['code'], params['price'], params['operation_rate_code'], 1, buy_sell=params['bs'],
            with self.lock:
                insert_result = insertActualDoneDataByCode(params)
                print("新插入第一条记录，操作结果：" + str(insert_result) + "")
                logger.info(f"新插入第一条记录，操作结果：{insert_result}")

                # 更新当前插入的数据  #code, his_data[i], rate, i, buy_sell="B"
                if type == "first":
                    update_result = updateActualDoneDataFirstByCode(params['code'], params['operation_rate_code'])
                elif type == "second" or type == "three":
                    update_result = updateActualDoneDataByCode(params['code'], params['operation_rate_code'])

                # 查询历史操作记录，查询最新一条记录
                his_done = queryHistoryDoneDataByCode(params['code'], params['operation_rate_code'],'actual')
                return his_done
        except Exception as e:
            logger.error(e)

    def createDoneByRateCode(self, params):
        '''根据code 创建模型   code, rate'''
        try:
            his_done = queryHistoryDoneDataByCode(params['code'], params['operation_rate_code'],'actual')

            # 3 如果为空则将第一条记录插入，
            if his_done is None or len(his_done) == 0:
                his_done = self.addRecord(params, type="first")
            # 如果传的值为 buy   则买
            elif params['bs'] == "B":
                #code, his_data[i], rate, i, buy_sell="B"
                his_done = self.addRecord(params, type="second")
                # 如果当前价格>=最大价格，则插入一条记录
            # 如果传的值为 sell  则卖
            elif params['bs'] == "S":
                his_done = self.addRecord(params, type="three")
            return his_done
        except Exception as e:
            logger.error(e)
            return None

    def getFundActualDoneRecordsCode(self, code, rate):
        '''获取fund操作记录'''
        try:
            db = DB(DATABASES["fund"])
            sql = f"""select date,do_price,buy_sell,total_amount,profit,total_num from fund.fund_done_actual fd where code = '{code}' and rate_code ='{rate}';"""
            res = db.query(sql)
            db.close()
            return res['data']
        except Exception as e:
            print(e)
            return None

    def test(self):
        try:
            params = {
                'code': '562510',
                'price': '0.877',
                'bs': "B",
                'operation_date': '2025-01-24',
                'operation_rate_code': '0.97-1.03'
            }
            self.createDoneByRateCode(params)
        except Exception as e:
            logger.error(e)

if __name__ == '__main__':
    cfn = CreateFundDone()
    print(datetime.now())
    cfn.test()
    print(datetime.now())
