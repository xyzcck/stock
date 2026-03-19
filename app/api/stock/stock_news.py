from app.common.db import DB
from app.config.db_conf import DATABASES
from datetime import datetime
# import jieba
from collections import Counter
class StockNews():

    def __init__(self):
        pass

    def get_stock_news_recordds(self, start_time=None):
        '''获取stock新闻'''
        try:
            db = DB(DATABASES["stock"])
            sql = f"""SELECT show_time, title, content FROM stock.news n"""

            if start_time:
                sql = sql + f" WHERE show_time >= '{start_time}'"

            sql = sql + " ORDER BY id DESC"
            if not start_time:
                sql = sql + f" limit 100"
            print(sql)
            res = db.query(sql)
            db.close()
            # 格式化 show_time
            formatted_data = []
            for item in res['data']:
                show_time = item[0]
                if isinstance(show_time, datetime):
                    formatted_show_time = show_time.strftime('%Y-%m-%d %H:%M:%S')
                else:
                    formatted_show_time = show_time  # 如果已经是字符串，保持不变
                formatted_data.append((formatted_show_time,) + item[1:])
            return formatted_data
        except Exception as e:
            print(e)
            return None


if __name__ == '__main__':
    sn = StockNews()
    sn.get_stock_news_recordds('2025-01-17T00:00')
    # sn.get_stock_news_recordds()
