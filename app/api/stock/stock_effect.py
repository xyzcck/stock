from app.common.db import DB
from app.config.db_conf import DATABASES
from datetime import datetime
# import jieba
from collections import Counter
class StockEffect():

    def __init__(self):
        pass

    def get_stock_effect_data(self):
        '''获取stock新闻'''
        try:
            db = DB(DATABASES["stock"])
            # sql = f"""select date,regular_nums,codes_nums,tenstar_nums,raise_limit_nums,even_raise_limit_nums,down_limit_nums from stock.stock_effect_data sed where date >= '20250109' order by date;"""
            sql = f"""
                with stockturnover_temp as (
                    SELECT s1.date,
                        s1.all_day as hu_all_day,
                        s2.all_day as shen_all_day,
                        s3.all_day as hs_all_day
                    from stock.stockturnover s1
                    left join stock.stockturnover s2 on s1.date = s2.date
                    left join stock.stockturnover s3 on s1.date = s3.date
                    where s1.name = '沪市' and s2.name = '深市' and s3.name = '沪深总额'
                )
                SELECT sed.date,sed.regular_nums,sed.codes_nums,sed.tenstar_nums,sed.raise_limit_nums,sed.even_raise_limit_nums,sed.down_limit_nums,sed.up_rate_nums,sed.ping_rate_nums,sed.down_rate_nums,
                    stt.hu_all_day,stt.shen_all_day,stt.hs_all_day
                    from stock.stock_effect_data sed 
                    left join stockturnover_temp stt on sed.date = stt.date
                    where sed.date >= '20250109'  order by date;
                """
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
    se = StockEffect()
    # sn.get_stock_news_recordds('2025-01-17T00:00')
    se.get_stock_effect_data()
