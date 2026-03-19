# -*- coding: utf-8 -*-
# @Author     : yangkang
import threading
from datetime import datetime
from app.common.logger import logger
from app.api.fund.fund_tool import queryHistoryDataByCode,queryHistoryDoneDataByCode, getRateArea, insertHistoryDoneDataByCode, updateHistoryDoneDataFirstByCode, updateHistoryDoneDataByCode,deleteHistoryRecordByCode
from app.common import utils
from concurrent.futures import ThreadPoolExecutor

class CreateFundModelChange():
    def __init__(self):
        self.date = utils.get_current_datetime()
        self.lock = threading.Lock()

    def addRecord(self, code, his_data, rate,rates, i,quantity,total_num, buy_sell, type):
        '''新插入第一条记录，或者没有可卖数量的'''
        '''
        1.初始购买一定数量的ETF  数量为：Initial=30000
        2.根据持有数量去判断该执行哪种rate_area涨跌区间
            a.[0,30000]     --  [0.98146-1.03]
            b.[30000,60000] --  [0.97-1.03] or [0.98146-1.01854]
            c.[60000,90000] --  [0.97-1.01854]
            d.[90000,···]   --  [0.95-1.03]
        '''
        try:
            rate_change = rate
            # 新增quantity判断逻辑
            if int(total_num) < 30000:
                rate_change = rates[2]
            elif int(total_num) < 60000:
                rate_change = rates[1]
                # rate_change = rates[3]
            elif int(total_num) < 90000:
                rate_change = rates[0]
            else:
                rate_change = rates[5]

            # 3 如果为空则将第一条记录插入，
            with self.lock:
                insert_result = insertHistoryDoneDataByCode(code, his_data, rate, buy_sell,quantity)
                print("第-" + str(i) + "-条分时数据，操作结果：" + str(insert_result) + "")
                logger.info(f"第-{i}-条分时数据，操作结果：{insert_result}")

                # 更新当前插入的数据
                if type == "first":
                    update_result = updateHistoryDoneDataFirstByCode(code, rate[1],rate_change)
                elif type == "second" or type == "three":
                    update_result = updateHistoryDoneDataByCode(code, rate[1],rate_change)

                # 查询历史操作记录，查询最新一条记录
                his_done = queryHistoryDoneDataByCode(code, rate[1],'model')
                return his_done
        except Exception as e:
            logger.error(e)

    def createModelByRateCode(self, code,quantity, rate,rates, his_data):
        '''根据code 创建模型'''
        try:
            his_done = queryHistoryDoneDataByCode(code, rate[1],'model')
            print("his_done：" + str(his_done))

            # #2 迭代codeHisData,逐行判断是否操作
            for i in range(len(his_data)):
                if his_done and datetime.strptime(his_data[i][0], "%Y-%m-%d %H:%M:%S") <= his_done[12]:
                    continue

                # 3 如果为空则将第一条记录插入，
                if his_done is None or len(his_done) == 0:
                    his_done = self.addRecord(code, his_data[i], rate,rates, i,quantity,quantity, buy_sell="B", type="first")
                    continue
                # 如果valid=0
                elif his_done[4] == 0:
                    # 当前价格≤his_done['min_price']  或者   当前价格≥his_done['max_price']
                    if his_data[i][1] <= his_done[6] or his_data[i][1] >= his_done[5]:
                        print('第：' + str(i + 1) + '个，buy：' + str(his_data[i]))
                        his_done = self.addRecord(code, his_data[i], rate,rates, i,10000.00,10000.00, buy_sell="B", type="second")
                    else:
                        continue
                # 如果valid=1  说明有可用的操作记录、可操作数量
                elif his_done[4] == 1:
                    # 当前价格≤his_done['min_price']
                    if his_data[i][1] <= his_done[6]:
                        print('第：' + str(i + 1) + '个，buy：' + str(his_data[i]))
                        his_done = self.addRecord(code, his_data[i], rate,rates, i,10000.00,float(his_done[9])+10000.00, buy_sell="B", type="three")
                    # 当前价格≥his_done['max_price']
                    elif his_data[i][1] >= his_done[5]:
                        print('第：' + str(i + 1) + '个，sell：' + str(his_data[i]))
                        his_done = self.addRecord(code, his_data[i], rate,rates, i,10000.00,float(his_done[9])-10000.00, buy_sell="S", type="three")
                    else:
                        continue
        except Exception as e:
            logger.error(e)

    def createModelByCode(self, params):
        try:
            # 从rate_area表获取id,code,name,down,up,level  （code 等同于 rate_code）
            rates = getRateArea()
            # rates = rates[9:]
            # 1 根据fund 代码从fund_history_data表查历史分时数据
            his_data = queryHistoryDataByCode(params['code'],params['start_date'],params['end_date'])
            his_data = his_data[507:]
            for rate in rates[1:4]:
            # for rate in rates[3:4]:
                print("当前创建的模型："+str(rate))
                self.createModelByRateCode(params['code'],params['quantity'], rate,rates, his_data)
        except Exception as e:
            logger.error(e)

    def createModel(self,params):
        try:
            # 是否重新计算  如果重新计算，则删除历史记录
            isDelete = params['recalculate']
            if isDelete:
                deleteHistoryRecordByCode(params['code'])
            self.createModelByCode(params)
            return {"result":"success"}
        except Exception as e:
            logger.error(e)
            return {"result": "fail"}

    def test(self):
        try:
            # codes = ['562510','515210','159688','510050','510300','159949']
            codes = ['562510']
            # isDelete = True
            # start_date = '2023-01-01'
            # end_date = '2026-01-01'
            params = {'code': '562510', 'quantity': '30000', 'start_date': '', 'end_date': '', 'recalculate': 'True', 'calculated_data': []}
            for code in codes:
                # 是否重新计算  如果重新计算，则删除历史记录
                isDelete = params['recalculate']
                if isDelete:
                    deleteHistoryRecordByCode(code)
                self.createModelByCode(params)
        except Exception as e:
            logger.error(e)

if __name__ == '__main__':
    cfm = CreateFundModelChange()
    print(datetime.now())
    cfm.test()
    print(datetime.now())
