# -*- coding: utf-8 -*-
# @Author     : yangkang
import requests

from app.common.db import DB
from app.config.db_conf import DATABASES
from app.config.env_conf import ENV_INFO
from app.common import utils
import time, json
from app.common.logger import logger
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt

# 设置中文字体
plt.rcParams['font.family'] = 'STXINGKA'  # 使用 SimHei 字体
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题
db = DB(DATABASES["stock"])


def getSecidByCode(code):
    '''根据fund的code 获取secid'''
    try:
        sql = f"""select secid from fund.funds where code in ({code})"""
        res = db.query(sql, "fund")
        return res['data'][0][0]
    except Exception as e:
        logger.error(e)


def getFundHistoryTimeData(secid):
    ''' 根据fund  code获取历史 分时数据'''
    try:
        # secid = 1.562510
        # pos = 10   #当天多少条成交数据
        base_url = "https://push2.eastmoney.com/api/qt/stock/details/get"
        params = {
            "fields1": "f1,f2,f3,f4",
            "fields2": "f51,f52,f53,f54,f55",
            "fltt": "2",
            "cb": "jQuery3510999833879681014_1713426247800",
            "pos": "10000",
            "secid": secid,
            "ut": "fa5fd1943c7b386f172d6893dbfba10b",
            "wbp2u": "8478385681697158|0|1|0|web",
            "_": "1713426247801"
        }
        hisData = requests.get(url=base_url, params=params).text
        hisData_json = json.loads(hisData.split("(")[1].split(")")[0])
        return hisData_json['data']
    except Exception as e:
        logger.error(e)


def add_fund_history_data_his_data(code,fundDate):
    ''' 根据历史分时数据 插入数据库中fund.fund_history_data'''
    try:
        #code,fundDate
        secid = getSecidByCode(code)
        #  根据secid 调天天基金网的接口，查对应的当天分时数据
        hisData = getFundHistoryTimeData(secid)

        db = DB(DATABASES["fund"])
        for i in range(len(hisData['details'])):
            td = hisData['details'][i].split(',')
            print(td)
            if td[0] <= '09:20:00':
                continue
            elif td[0] < '09:30:00':
                td2 = hisData['details'][i + 1].split(',')
                if td2[0] >= '09:30:00':
                    sign = 1
                else:
                    continue
            else:
                sign = 2
            date = datetime.combine(fundDate, datetime.strptime(f"{td[0]}", "%H:%M:%S").time()).strftime(
                "%Y-%m-%d %H:%M:%S")
            code, do_price, do_num = hisData['code'], td[1], td[2]
            sql = f"""INSERT INTO fund.history_data_{code}
                (code, `date`, do_price, do_num, sign, defind2, defind3, defind4, defind5, defind6, defind7, defind8, defind9, defind10, last_changed_date, creation_date)
                VALUES('{code}', '{date}', {do_price}, {do_num}, {sign}, 0, 0, 0, 0, 0, 0, 0, 0, 0, null, '{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time()))}');
                 """
            res = db.insert_fund_history(sql)
            logger.info("code:" + str(hisData['code']) + ",分时时间：" + str(date) + ",sql执行结果：" + str(res))
        db.commit()
        db.close()
    except Exception as e:
        logger.error(e)


def queryHistoryDataByCode(code,start_date=None,end_date=None):
    '''根据fund 代码从fund_history_data表查历史分时数据'''
    try:
        db = DB(DATABASES["fund"])
        sql = f"""select date,do_price,do_num,sign from fund.history_data_{code} where code = '{code}'"""
        if start_date is not None and start_date != '':
            sql = sql + f" and date >= '{start_date}'"
        if end_date is not None and end_date != '':
            sql = sql + f" and date <= '{end_date} 23:59:59'"
        sql = sql + " order by date;"
        res = db.query(sql)['data']
        print("根据fund代码+start_date+end_date从fund_history_data表查历史分时数据,查询sql为："+sql)
        logger.info("根据fund代码+start_date+end_date从fund_history_data表查历史分时数据,查询sql为："+sql)
        return res
    except Exception as e:
        logger.error(e)
        return None


def queryHistoryDoneDataByCode(code, rate_code,query_type):
    '''根据fund 代码从fund_done表查历史操作数据'''
    try:
        db = DB(DATABASES["fund"])
        # and valid = 1                       order by date desc limit 1;
        if query_type == 'model':
            sql_his_done = f"""select code,date,do_price,rate_code,valid,maxdone_price,mindone_price,buy_sell,do_num,total_num,do_amount,total_amount,creation_date from fund.fund_done fd where code = '{code}' and rate_code = '{rate_code}' order by date desc,creation_date desc;"""
        elif query_type == 'actual':
            sql_his_done = f"""select code,date,do_price,rate_code,valid,maxdone_price,mindone_price,buy_sell,do_num,total_num,do_amount,total_amount,creation_date from fund.fund_done_actual fd where code = '{code}' and rate_code = '{rate_code}' order by date desc,creation_date desc;"""
        else:
            sql_his_done = f"""select code,date,creation_date,do_price,buy_sell,profit,rate_code,aver_buy_prices from fund.fund_done fd where code = '{code}' and rate_code = '{rate_code}' order by date desc,creation_date desc;"""
        res = db.query(sql_his_done)
        his_done = ()
        if len(res['data']) > 0 and (query_type == 'model' or query_type == 'actual'):
            his_done = res['data'][0]
        elif len(res['data']) > 0 and query_type == 'strend':
            his_done = res['data']
        return his_done
    except Exception as e:
        logger.error(e)
        return ()


def insertHistoryDoneDataByCode(code,his_data,rate,buy_sell,quantity):
    '''根据fund 代码从fund_done表查历史操作数据'''
    try:
        db = DB(DATABASES["fund"])
        # and valid = 1                       order by date desc limit 1;
        sql = f"""INSERT INTO fund.fund_done
                        (code, `date`, do_price, maxdone_price, mindone_price, buy_sell, do_num, sell_num, total_num, do_amount, sell_amount, total_amount, valid, aver_buy_prices, profit, rate_code, defind4, defind5, defind6, defind7, defind8, defind9, defind10, last_changed_date, creation_date)
                        VALUES('{code}', '{his_data[0][:10]}', {float(his_data[1])}, 0.00, 0.00, '{buy_sell}', {float(quantity)}, 0.00, 0.00, 0.00, 0.00, 0.00, 0, 0.00, 0.00, '{rate[1]}', 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, NULL, '{his_data[0]}');"""
        res = db.insert(sql)
        logger.info("code:" + str(code) + ",新增sql为：" + sql + ",sql执行结果：" + str(res))
        return res
    except Exception as e:
        logger.error(e)
        return None



def updateHistoryDoneDataFirstByCode(code, rate_code,rate_change):
    '''根据fund 代码从fund_done表查历史操作数据'''
    try:
        db = DB(DATABASES["fund"])
        # and valid = 1                       order by date desc limit 1;
        # sql = f"""with hisdone as (
        #         SELECT code,date,do_price,rate_code,valid,maxdone_price,mindone_price,buy_sell,do_num,total_num,do_amount,total_amount
        #             from fund.fund_done
        #             where code = '{code}' and rate_code = '{rate_code}'
        #             order by date desc
        #     ),ratearea as (
        #         select ra.id,ra.code,ra.name,ra.down,ra.up,ra.level from hisdone hd1
        #             left join fund.rate_area ra on ra.code = hd1.rate_code
        #     ),hisdonenums as (
        #         SELECT code,COUNT(*) as hisnums from fund.fund_done where code = '{code}' and rate_code = '{rate_code}'
        #     ),hisdoneprice as (
        #         SELECT code,AVG(do_price) as aver_buy_prices from fund.fund_done where code = '{code}' and rate_code = '{rate_code}' and buy_sell ='B'
        #     )
        #     UPDATE fund.fund_done fd
        #         left join ratearea ra2 on fd.rate_code = ra2.code
        #         left join hisdonenums hdn on fd.code = hdn.code
        #         left join hisdoneprice hdp on fd.code = hdp.code
        #         SET
        #             fd.maxdone_price=ROUND(fd.do_price * ra2.up, 3),
        #             fd.mindone_price=ROUND(fd.do_price * ra2.down, 3),
        #             fd.buy_sell=fd.buy_sell,
        #             fd.do_num=fd.do_num,
        #             fd.total_num=CASE
        #                 when hdn.hisnums < 2 then fd.do_num
        #             END,
        #             fd.do_amount=fd.do_price * fd.do_num,
        #             fd.total_amount=fd.do_price * fd.do_num,
        #             fd.valid=CASE
        #                 when fd.buy_sell = 'B' then 1
        #             END,
        #             fd.aver_buy_prices=hdp.aver_buy_prices,
        #             fd.profit=fd.profit
        #         WHERE fd.code = '{code}' and fd.rate_code = '{rate_code}';"""
        sql = f"""with hisdone as (
                        SELECT code,date,do_price,rate_code,valid,maxdone_price,mindone_price,buy_sell,do_num,total_num,do_amount,total_amount 
                            from fund.fund_done
                            where code = '{code}' and rate_code = '{rate_code}' 
                            order by date desc
                    ),hisdonenums as (
                        SELECT code,COUNT(*) as hisnums from fund.fund_done where code = '{code}' and rate_code = '{rate_code}' 
                    ),hisdoneprice as (
                        SELECT code,AVG(do_price) as aver_buy_prices from fund.fund_done where code = '{code}' and rate_code = '{rate_code}' and buy_sell ='B'
                    )
                    UPDATE fund.fund_done fd
                        left join hisdonenums hdn on fd.code = hdn.code
                        left join hisdoneprice hdp on fd.code = hdp.code
                        SET  
                            fd.maxdone_price=ROUND(fd.do_price * {rate_change[4]}, 3), 
                            fd.mindone_price=ROUND(fd.do_price * {rate_change[3]}, 3), 
                            fd.buy_sell=fd.buy_sell, 
                            fd.do_num=fd.do_num,
                            fd.total_num=CASE 
                                when hdn.hisnums < 2 then fd.do_num
                            END,
                            fd.do_amount=fd.do_price * fd.do_num, 
                            fd.total_amount=fd.do_price * fd.do_num,
                            fd.valid=CASE 
                                when fd.buy_sell = 'B' then 1
                            END, 
                            fd.aver_buy_prices=hdp.aver_buy_prices, 
                            fd.profit=fd.profit
                        WHERE fd.code = '{code}' and fd.rate_code = '{rate_code}';"""
        res = db.update(sql)
        logger.info("code:" + str(code) + ",更新sql为：" + sql + ",sql执行结果：" + str(res))
        return res
    except Exception as e:
        logger.error(e)
        return None


def updateHistoryDoneDataByCode(code, rate_code,rate_change):
    '''根据fund 代码从fund_done表查历史操作数据'''
    try:
        db = DB(DATABASES["fund"])
        # and valid = 1                       order by date desc limit 1;
        # sql = f"""with hisdonesecond as (
        #         SELECT code,date,do_price,rate_code,total_num as total_num_sec,total_amount as total_amount_sec
        #             from fund.fund_done
        #             where code = '{code}' and rate_code = '{rate_code}'
        #             order by date desc,creation_date desc limit 1,1
        #     ),hisdone as (
        #         SELECT fd.code,fd.date,fd.do_price,fd.rate_code,fd.valid,fd.maxdone_price,fd.mindone_price,fd.buy_sell,fd.do_num,fd.total_num,fd.do_amount,fd.total_amount,fd.profit,fd.creation_date
        #             from fund.fund_done fd
        #             where code = '{code}' and rate_code = '{rate_code}'
        #             order by date desc,creation_date desc limit 1
        #     ),fund_stats AS (
        #         SELECT code,COUNT(*) as hisnums,
        #             AVG(CASE WHEN buy_sell = 'B' THEN do_price END) as aver_buy_prices,
        #             SUM(CASE WHEN buy_sell = 'B' THEN do_amount END) as sum_buy_amount,
        #             AVG(CASE WHEN buy_sell = 'S' THEN do_price END) as aver_sell_prices,
        #             SUM(CASE WHEN buy_sell = 'S' THEN do_amount END) as sum_sell_amount
        #         FROM fund.fund_done WHERE code = '{code}' AND rate_code = '{rate_code}' GROUP BY code
        #     ),final_data as (
        #         select hd.code as code,
        #             ROUND(hd.do_price * ra2.up, 3) as maxdone_price,
        #             ROUND(hd.do_price * ra2.down, 3) as mindone_price,
        #             CASE
        #                 when hd.buy_sell = 'S' then hds.total_num_sec-hd.do_num
        #                 when hd.buy_sell = 'B' then hds.total_num_sec+hd.do_num
        #             END as total_num,
        #             hd.do_price * hd.do_num as do_amount,
        #             CASE
        #                 when hd.buy_sell = 'S' then (hds.total_num_sec-hd.do_num)*hd.do_price
        #                 when hd.buy_sell = 'B' then (hds.total_num_sec+hd.do_num)*hd.do_price
        #             END as total_amount,
        #             CASE
        #             when hd.buy_sell = 'B' then 1
        #             when hd.buy_sell = 'S' and hds.total_num_sec-hd.do_num=0 then 0
        #                 else 1
        #             END as valid,
        #             fs.aver_buy_prices as aver_buy_prices,
        #             CASE
        #                 when hd.buy_sell = 'S' then hds.total_num_sec*hd.do_price + fs.sum_sell_amount - fs.sum_buy_amount
        #                 when hd.buy_sell = 'B' and (fs.sum_sell_amount is NULL or fs.sum_sell_amount = 0) then (hds.total_num_sec+hd.do_num)*hd.do_price - fs.sum_buy_amount-hd.do_num*hd.do_price
        #                 when hd.buy_sell = 'B' then hds.total_num_sec*hd.do_price + fs.sum_sell_amount - fs.sum_buy_amount
        #             END as profit
        #         from hisdone hd
        #         left join fund.rate_area ra2 on hd.rate_code = ra2.code
        #         left join hisdonesecond hds on hd.code = hds.code
        #         left join fund_stats fs on hd.code = fs.code
        #         WHERE hd.code = '{code}' and hd.rate_code = '{rate_code}' order by hd.date desc,hd.creation_date desc limit 1
        #     )select * from final_data;"""
        sql = f"""with hisdonesecond as (
                        SELECT code,date,do_price,rate_code,total_num as total_num_sec,total_amount as total_amount_sec
                            from fund.fund_done
                            where code = '{code}' and rate_code = '{rate_code}' 
                            order by date desc,creation_date desc limit 1,1
                    ),hisdone as (
                        SELECT fd.code,fd.date,fd.do_price,fd.rate_code,fd.valid,fd.maxdone_price,fd.mindone_price,fd.buy_sell,fd.do_num,fd.total_num,fd.do_amount,fd.total_amount,fd.profit,fd.creation_date
                            from fund.fund_done fd
                            where code = '{code}' and rate_code = '{rate_code}' 
                            order by date desc,creation_date desc limit 1
                    ),fund_stats AS (
                        SELECT code,COUNT(*) as hisnums,
                            AVG(CASE WHEN buy_sell = 'B' THEN do_price END) as aver_buy_prices,
                            SUM(CASE WHEN buy_sell = 'B' THEN do_amount END) as sum_buy_amount,
                            AVG(CASE WHEN buy_sell = 'S' THEN do_price END) as aver_sell_prices,
                            SUM(CASE WHEN buy_sell = 'S' THEN do_amount END) as sum_sell_amount
                        FROM fund.fund_done WHERE code = '{code}' AND rate_code = '{rate_code}' GROUP BY code
                    ),final_data as (
                        select hd.code as code, 
                            ROUND(hd.do_price * {rate_change[4]}, 3) as maxdone_price,
                            ROUND(hd.do_price * {rate_change[3]}, 3) as mindone_price,
                            CASE 
                                when hd.buy_sell = 'S' then hds.total_num_sec-hd.do_num
                                when hd.buy_sell = 'B' then hds.total_num_sec+hd.do_num
                            END as total_num,
                            hd.do_price * hd.do_num as do_amount,
                            CASE 
                                when hd.buy_sell = 'S' then (hds.total_num_sec-hd.do_num)*hd.do_price
                                when hd.buy_sell = 'B' then (hds.total_num_sec+hd.do_num)*hd.do_price
                            END as total_amount,
                            CASE 
                            when hd.buy_sell = 'B' then 1
                            when hd.buy_sell = 'S' and hds.total_num_sec-hd.do_num=0 then 0
                                else 1
                            END as valid,
                            fs.aver_buy_prices as aver_buy_prices,
                            CASE 
                                when hd.buy_sell = 'S' then hds.total_num_sec*hd.do_price + fs.sum_sell_amount - fs.sum_buy_amount
                                when hd.buy_sell = 'B' and (fs.sum_sell_amount is NULL or fs.sum_sell_amount = 0) then (hds.total_num_sec+hd.do_num)*hd.do_price - fs.sum_buy_amount-hd.do_num*hd.do_price
                                when hd.buy_sell = 'B' then hds.total_num_sec*hd.do_price + fs.sum_sell_amount - fs.sum_buy_amount
                            END as profit
                        from hisdone hd
                        left join hisdonesecond hds on hd.code = hds.code
                        left join fund_stats fs on hd.code = fs.code
                        WHERE hd.code = '{code}' and hd.rate_code = '{rate_code}' order by hd.date desc,hd.creation_date desc limit 1
                    )select * from final_data;"""
        data = db.query(sql)['data']
        logger.info("code:" + str(code) + ",查询sql为：" + sql + ",sql执行结果：" + str(data))
        print("code:" + str(code) + ",查询sql为：" + ",sql执行结果：" + str(data))
        if data:
            data = data[0]
            sql_update = f"""update fund.fund_done fd
            set
                fd.maxdone_price={data[1]},fd.mindone_price = {data[2]},fd.total_num={data[3]},fd.do_amount={data[4]},
                fd.total_amount={data[5]},fd.valid={data[6]},fd.aver_buy_prices={data[7]},fd.profit={data[8]}
                WHERE fd.code = '{code}' and fd.rate_code = '{rate_code}' order by fd.date desc,fd.creation_date desc limit 1"""
            res = db.update(sql_update)
            logger.info("code:" + str(code) + ",更新sql为：" + sql_update + ",sql执行结果：" + str(res))
            print("code:" + str(code) + ",更新sql为：" +sql_update + ",sql执行结果：" + str(res))
            return res
        else:
            data = {}
    except Exception as e:
        logger.error(e)
        return None


def insertActualDoneDataByCode(params):
    '''根据fund 代码从fund_done表查历史操作数据'''
    try:
        db = DB(DATABASES["fund"])
        # and valid = 1                       order by date desc limit 1;
        sql = f"""INSERT INTO fund.fund_done_actual
                        (code, `date`, do_price, maxdone_price, mindone_price, buy_sell, do_num, sell_num, total_num, do_amount, sell_amount, total_amount, valid, aver_buy_prices, profit, rate_code, defind4, defind5, defind6, defind7, defind8, defind9, defind10, last_changed_date, creation_date)
                        VALUES('{params['code']}', '{params['operation_date']}', {float(params['price'])}, 0.00, 0.00, '{params['bs']}', {float(params['quantity'])}, 0.00, 0.00, 0.00, 0.00, 0.00, 0, 0.00, 0.00, '{params['operation_rate_code']}', 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, NULL, '{get_current_datetime()}');"""
        res = db.insert(sql)
        logger.info("code:" + str(params['code']) + ",新增sql为：" + sql + ",sql执行结果：" + str(res))
        return res
    except Exception as e:
        logger.error(e)
        return None


def updateActualDoneDataFirstByCode(code, rate_code):
    '''根据fund 代码从fund_done表查历史操作数据'''
    try:
        db = DB(DATABASES["fund"])
        # and valid = 1                       order by date desc limit 1;
        sql = f"""with hisdone as (
                SELECT code,date,do_price,rate_code,valid,maxdone_price,mindone_price,buy_sell,do_num,total_num,do_amount,total_amount 
                    from fund.fund_done_actual
                    where code = '{code}' and rate_code = '{rate_code}' 
                    order by date desc
            ),ratearea as (
                select ra.id,ra.code,ra.name,ra.down,ra.up,ra.level from hisdone hd1
                    left join fund.rate_area ra on ra.code = hd1.rate_code
            ),hisdonenums as (
                SELECT code,COUNT(*) as hisnums from fund.fund_done_actual where code = '{code}' and rate_code = '{rate_code}' 
            ),hisdoneprice as (
                SELECT code,AVG(do_price) as aver_buy_prices from fund.fund_done_actual where code = '{code}' and rate_code = '{rate_code}' and buy_sell ='B'
            )
            UPDATE fund.fund_done_actual fd
                left join ratearea ra2 on fd.rate_code = ra2.code
                left join hisdonenums hdn on fd.code = hdn.code
                left join hisdoneprice hdp on fd.code = hdp.code
                SET  
                    fd.maxdone_price=ROUND(fd.do_price * ra2.up, 3), 
                    fd.mindone_price=ROUND(fd.do_price * ra2.down, 3), 
                    fd.buy_sell=fd.buy_sell, 
                    fd.do_num=fd.do_num,
                    fd.total_num=CASE 
                        when hdn.hisnums < 2 then fd.do_num
                    END,
                    fd.do_amount=fd.do_price * fd.do_num, 
                    fd.total_amount=fd.do_price * fd.do_num,
                    fd.valid=CASE 
                        when fd.buy_sell = 'B' then 1
                    END, 
                    fd.aver_buy_prices=hdp.aver_buy_prices, 
                    fd.profit=fd.profit
                WHERE fd.code = '{code}' and fd.rate_code = '{rate_code}';"""
        res = db.update(sql)
        logger.info("code:" + str(code) + ",更新sql为：" + sql + ",sql执行结果：" + str(res))
        return res
    except Exception as e:
        logger.error(e)
        return None


def updateActualDoneDataByCode(code, rate_code):
    '''根据fund 代码从fund_done表查历史操作数据'''
    try:
        db = DB(DATABASES["fund"])
        # and valid = 1                       order by date desc limit 1;
        sql = f"""with hisdonesecond as (
                SELECT code,date,do_price,rate_code,total_num as total_num_sec,total_amount as total_amount_sec
                    from fund.fund_done_actual
                    where code = '{code}' and rate_code = '{rate_code}' 
                    order by date desc,creation_date desc limit 1,1
            ),hisdone as (
                SELECT fd.code,fd.date,fd.do_price,fd.rate_code,fd.valid,fd.maxdone_price,fd.mindone_price,fd.buy_sell,fd.do_num,fd.total_num,fd.do_amount,fd.total_amount,fd.profit,fd.creation_date
                    from fund.fund_done_actual fd
                    where code = '{code}' and rate_code = '{rate_code}' 
                    order by date desc,creation_date desc limit 1
            ),fund_stats AS (
                SELECT code,COUNT(*) as hisnums,
                    AVG(CASE WHEN buy_sell = 'B' THEN do_price END) as aver_buy_prices,
                    SUM(CASE WHEN buy_sell = 'B' THEN do_amount END) as sum_buy_amount,
                    AVG(CASE WHEN buy_sell = 'S' THEN do_price END) as aver_sell_prices,
                    SUM(CASE WHEN buy_sell = 'S' THEN do_amount END) as sum_sell_amount
                FROM fund.fund_done_actual WHERE code = '{code}' AND rate_code = '{rate_code}' GROUP BY code
            ),final_data as (
                select hd.code as code, 
                    ROUND(hd.do_price * ra2.up, 3) as maxdone_price,
                    ROUND(hd.do_price * ra2.down, 3) as mindone_price,
                    CASE 
                        when hd.buy_sell = 'S' then hds.total_num_sec-hd.do_num
                        when hd.buy_sell = 'B' then hds.total_num_sec+hd.do_num
                    END as total_num,
                    hd.do_price * hd.do_num as do_amount,
                    CASE 
                        when hd.buy_sell = 'S' then (hds.total_num_sec-hd.do_num)*hd.do_price
                        when hd.buy_sell = 'B' then (hds.total_num_sec+hd.do_num)*hd.do_price
                    END as total_amount,
                    CASE 
                    when hd.buy_sell = 'B' then 1
                    when hd.buy_sell = 'S' and hds.total_num_sec-hd.do_num=0 then 0
                        else 1
                    END as valid,
                    fs.aver_buy_prices as aver_buy_prices,
                    CASE 
                        when hd.buy_sell = 'S' then hds.total_num_sec*hd.do_price + fs.sum_sell_amount - fs.sum_buy_amount
                        when hd.buy_sell = 'B' and (fs.sum_sell_amount is NULL or fs.sum_sell_amount = 0) then (hds.total_num_sec+hd.do_num)*hd.do_price - fs.sum_buy_amount-hd.do_num*hd.do_price
                        when hd.buy_sell = 'B' then hds.total_num_sec*hd.do_price + fs.sum_sell_amount - fs.sum_buy_amount
                    END as profit
                from hisdone hd
                left join fund.rate_area ra2 on hd.rate_code = ra2.code
                left join hisdonesecond hds on hd.code = hds.code
                left join fund_stats fs on hd.code = fs.code
                WHERE hd.code = '{code}' and hd.rate_code = '{rate_code}' order by hd.date desc,hd.creation_date desc limit 1
            )select * from final_data;"""
        data = db.query(sql)['data']
        logger.info("code:" + str(code) + ",查询sql为：" + sql + ",sql执行结果：" + str(data))
        print("code:" + str(code) + ",查询sql为：" + ",sql执行结果：" + str(data))
        if data:
            data = data[0]
            sql_update = f"""update fund.fund_done_actual fd
            set
                fd.maxdone_price={data[1]},fd.mindone_price = {data[2]},fd.total_num={data[3]},fd.do_amount={data[4]},
                fd.total_amount={data[5]},fd.valid={data[6]},fd.aver_buy_prices={data[7]},fd.profit={data[8]}
                WHERE fd.code = '{code}' and fd.rate_code = '{rate_code}' order by fd.date desc,fd.creation_date desc limit 1"""
            res = db.update(sql_update)
            logger.info("code:" + str(code) + ",更新sql为：" + sql_update + ",sql执行结果：" + str(res))
            print("code:" + str(code) + ",更新sql为：" +sql_update + ",sql执行结果：" + str(res))
            return res
        else:
            data = {}
    except Exception as e:
        logger.error(e)
        return None



def getRateArea():
    '''获取下次最大、最小操作区间'''
    try:
        sql = f"""select id,code,name,down,up,level  from fund.rate_area order by LEVEL LIMIT 6;"""
        rates = db.query(sql)['data']
        logger.info("从fund.rate_area表查询最大最小操作区间,查询sql为：" + sql + ",sql执行结果：" + str(rates))
        return rates
    except Exception as e:
        logger.error(e)

def clearHistoryDone(code):
    '''根据code 清理历史操作记录'''
    try:
        db = DB(DATABASES["fund"])
        sql = f"""delete from fund.fund_done where code in ('{code}');"""
        res = db.delete(sql)
        return res
    except Exception as e:
        logger.error(e)

def process_data(data, key):
    """
    处理数据并返回 DataFrame
    """
    try:
        #  f"""select code,date,creation_date,do_price,buy_sell,profit,rate_code,aver_buy_prices from fund.fund_done fd where code = '{code}' and rate_code = '{rate_code}' order by date desc,creation_date desc;"""
        #code,date,CAST(creation_date AS CHAR),CAST(do_price AS CHAR),buy_sell,CAST(profit AS CHAR),rate_code,CAST(aver_buy_prices AS CHAR)
        columns = ['code', 'date', 'creation_date', 'do_price', 'buy_sell', 'profit', 'rate_code', 'aver_buy_prices']
        df = pd.DataFrame(data, columns=columns)

        # 将 'date' 列转换为 datetime 类型
        df['date'] = pd.to_datetime(df['date'])
        # 将 'price' 列转换为 float 类型
        df['do_price'] = pd.to_numeric(df['do_price'], errors='coerce')
        # 将 'price' 列转换为 float 类型
        df['profit'] = pd.to_numeric(df['profit'], errors='coerce')
        # 将 'buy_sell' 列转换为 str 类型
        df['buy_sell'] = df['buy_sell'].astype(str)

        # 检查是否有 NaN 值
        if df['do_price'].isnull().any():
            logger.error(f"{key} 中的价格列存在无法转换为数值的值")
            return None
        if df['profit'].isnull().any():
            logger.error(f"{key} 中的 profit 列存在无法转换为数值的值")
            return None

        # 按日期排序
        df = df.sort_values(by='creation_date')
        return df
    except Exception as e:
        logger.error(f"处理 {key} 数据失败: {e}")
        return None

def makeFundStrendImage(code,data):
    '''绘制 趋势图'''
    try:
        plt.figure(figsize=(16, 8), dpi=80)
        # 定义不同的标记符号
        markers = ['o', 'x', '^', 's', 'D', '*', 'p', 'h', '+', 'v', '<', '>', '1', '2', '3', '4', '8', 'P', 'X', 'd',
                   '|', '_']

        for key, value in data.items():
            df = process_data(value, key)
            if df is not None:
                # 获取下一个标记符号
                marker = markers.pop(0) if markers else 'o'

                # 绘制数据的折线
                plt.plot(df['date'], df['do_price'], marker=marker, ms=5, label=key)

                # 在每个标记位置添加文本说明
                for date, do_price,buy_sell, profit in zip(df['date'], df['do_price'], df['buy_sell'], df['profit']):
                    # 确保 buy_sell 是字符串类型
                    buy_sell_str = buy_sell if isinstance(buy_sell, str) else str(buy_sell)
                    plt.annotate(f'({do_price:.3f}, {buy_sell_str}, {profit:.0f})', (date, do_price), textcoords="offset points",
                                 xytext=(0, 10), ha='center')

        # 添加标签和标题
        plt.title('date-price')
        plt.xlabel('date')
        plt.ylabel('price')
        plt.grid(True)
        plt.legend()
        # 旋转日期标签以便更好地显示
        plt.xticks(rotation=30)
        # 显示图形
        plt.tight_layout()
        plt.show()

    except Exception as e:
        logger.error(f"绘制折线图失败: {e}")


# makeFundStrendImage('159688',{})


def get_current_datetime(serial=False):
    """获取当前时间---返回日期格式根据实际定义"""
    if serial:
        date_format = "%Y%m%d%H%M%S"
    else:
        # date_format = "%Y-%m-%d %H:%M:%S"
        date_format = "%Y%m%d%H%M%S"
    return time.strftime(date_format, time.localtime())


def check_current_datetime():
    '''校验当前时间是不是在交易时间，1交易日，2交易时间'''
    current_datetime = get_current_datetime()
    # current_datetime = '20211231140000'
    am_area = [f'{current_datetime[:8]}093000', f'{current_datetime[:8]}113000']
    pm_area = [f'{current_datetime[:8]}130000', f'{current_datetime[:8]}150000']
    if int(current_datetime) >= int(am_area[0]) and int(current_datetime) <= int(am_area[1]):
        return True
    elif int(current_datetime) >= int(pm_area[0]) and int(current_datetime) <= int(pm_area[1]):
        return True
    else:
        return False

def deleteHistoryRecordByCode(code):
    '''根据fund 代码从fund_done表删除历史操作数据'''
    try:
        db = DB(DATABASES["fund"])
        # and valid = 1                       order by date desc limit 1;
        sql = f"""DELETE from fund.fund_done fd where  code = '{code}';"""
        res = db.delete(sql)
        logger.info("code:" + str(code) + ",根据fund 代码从fund_done表删除历史操作数据sql为：" + sql + ",sql执行结果：" + str(res))
        return res
    except Exception as e:
        logger.error(e)
        return None




# def insert_new_price(sql: object) -> object:
#     '''插入新成交数据'''
#     db = DB(DATABASES["stock"])
#     db.connect("stock")
#     data = db.insert(sql)
#     db.commit()
#     db.close()
#     return data
#
#
# def get_new_price(secid):
#     '''1获取实时价格--(3s获取一次，不能保证拿到所有实时价格)'''
#     url = f"{ENV_INFO['dfcf']['url']}/api/qt/stock/get"
#     data = {
#         "secid": secid,
#         "fields": "[f43,f169,f170,f46,f60,f84,f116,f44,f45,f171,f126,f47,f48,f168,f164,f49,f161,f55,f92,f59,f152,f167,f50,f86,f71,f172,f191,f192,f51,f52]",
#         "type": "CT",
#         # "cmd": "1598612",
#         "sty": "FDPBPFB",
#         "st": "z",
#         "js": "((x))",
#     }
#     rep = utils.get_param(url, data)
#     return rep

# def add_new_fund(code, name, date, in_out, buy_nums):
#     '''根据code name 日期等 往funds表中插入一条新数据，如果表中已存在，则跳过'''
#     try:
#         res_funds = query_funds(code)
#         if len(res_funds["data"]) == 0:
#             sql = f"""INSERT INTO fund.funds
#                 (code, name, `date`, in_out, buy_nums, defind2, defind3, defind4, defind5, defind6, defind7, defind8, defind9, defind10, defind11, defind12, defind13, defind14, defind15, defind16, defind17, defind18, defind19, defind20, last_changed_date, creation_date)
#                 VALUES('{code}', '{name}', '{date}', {in_out}, {buy_nums}, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, '2023-11-14 14:02:17.0');
#                 """
#             res = db.insert(sql, "fund")
#             return res
#         else:
#             return code + "在funds表中已存在！"
#     except Exception as e:
#         print(str(e))
#
#
# def query_funds(code):
#     '''根据code从funds表中查询数据'''
#     try:
#         sql = f"""select * from fund.funds where code = {code}"""
#         res = db.query(sql, "fund")
#         return res
#     except Exception as e:
#         print(str(e))








