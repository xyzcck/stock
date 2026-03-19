
from app.common.db import DB
from app.config.db_conf import DATABASES
class FundBase:

    def __init__(self):
        pass
    def get_fund_info(self,code):
        '''获取fund详情'''
        try:
            db = DB(DATABASES["fund"])
            sql = f"""SELECT date,code,name,in_out,creation_date from fund.codes;"""
            res = db.query(sql)
            return res['data']
        except Exception as e:
            print(e)
            return None

if __name__ == '__main__':
    fb = FundBase()
    fb.get_fund_info('000001')