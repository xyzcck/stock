
from app.common.db import DB
from app.config.db_conf import DATABASES
from datetime import datetime
class FundDone:

    def __init__(self):
        pass
    def getFundDoneRecords(self,code):
        '''获取fund操作记录'''
        try:
            db = DB(DATABASES["fund"])
            sql = f"""select code,date,do_price,buy_sell,profit,rate_code,maxdone_price,mindone_price,aver_buy_prices,total_num,total_amount,creation_date from fund.fund_done fd;"""
            res = db.query(sql)
            db.close()
            # 格式化 creation_date
            formatted_data = []
            for item in res['data']:
                # 假设 creation_date 是一个 datetime 对象
                creation_date = item[11]
                if isinstance(creation_date, datetime):
                    formatted_creation_date = creation_date.strftime('%Y-%m-%d %H:%M:%S')
                else:
                    formatted_creation_date = creation_date  # 如果已经是字符串，保持不变

                formatted_data.append(item[:11] + (formatted_creation_date,))

            return formatted_data
        except Exception as e:
            print(e)
            return None

    def getFundRates(self):
        '''获取fund操作记录'''
        try:
            db = DB(DATABASES["fund"])
            sql = f"""select code from fund.rate_area order by LEVEL;"""
            res = db.query(sql)
            db.close()
            return res['data']
        except Exception as e:
            print(e)
            return None
    def getFundDoneRecordsCode(self,code,rate):
        '''获取fund操作记录'''
        try:
            db = DB(DATABASES["fund"])
            sql = f"""select date,do_price,buy_sell,total_amount,profit,total_num from fund.fund_done fd where code = '{code}' and rate_code ='{rate}';"""
            res = db.query(sql)
            db.close()
            return res['data']
        except Exception as e:
            print(e)
            return None

    def getFundDoneActualRecords(self,code):
        '''获取fund操作记录'''
        try:
            db = DB(DATABASES["fund"])
            sql = f"""select code,date,do_price,buy_sell,profit,rate_code,maxdone_price,mindone_price,aver_buy_prices,total_num,total_amount,creation_date from fund.fund_done_actual fd order by date desc,creation_date desc;"""
            res = db.query(sql)
            db.close()
            # 格式化 creation_date
            formatted_data = []
            for item in res['data']:
                # 假设 creation_date 是一个 datetime 对象
                creation_date = item[11]
                if isinstance(creation_date, datetime):
                    formatted_creation_date = creation_date.strftime('%Y-%m-%d %H:%M:%S')
                else:
                    formatted_creation_date = creation_date  # 如果已经是字符串，保持不变
                formatted_data.append(item[:11] + (formatted_creation_date,))
            return formatted_data
        except Exception as e:
            print(e)
            return None


if __name__ == '__main__':
    fb = FundDone()
    print(fb.getFundRates())