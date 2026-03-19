# -*- coding: utf-8 -*-
# @Author     : yangkang
"""
1、获取所有code
2、根据code查详情
3、存入库中
"""
import sys,os
import json
import requests
sys.path.append('/opt/project/stock')
from app.common import stock_tools
from app.common import utils
import argparse
from app.common.logger import logger
from concurrent.futures import ThreadPoolExecutor


class UpdateZixuan:

    def __init__(self):
        # self.date = utils.get_current_datetime()[:8]
        self.date = '20231102'
        self.headers = {
            "Accept": "*/*",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Cookie": "",
            "Referer": "https://quote.eastmoney.com/zixuan/?from=home",
        }
        self.groupCodes = {}

    def query_codes_group_tostr(self):
        '''查当前用户下  不同分组下的codes'''
        # URL  ：g=1 -- 全部   g=11--短线   g=37--长线   g=21--十字星   g=22--regular   g=15--codes  g=42--AI筛选   g=27--放量
        try:
            for sign in self.groupCodes.keys():
                if self.groupCodes[sign][0] == None:
                    # del self.groupCodes[sign]
                    continue
                url = f"https://myfavor.eastmoney.com/v4/webouter/gstkinfos?appkey=d41d8cd98f00b204e9800998ecf8427e&cb=jQuery33107648874507322558_1698995929481&g={self.groupCodes[sign][0]}&_=1698995929571"
                res = requests.get(url=url, headers=self.headers).text
                res_json = json.loads(res.split("(")[1].split(")")[0])
                for rj in res_json["data"]["stkinfolist"]:
                    # print(rj["security"][:8])
                    code = rj["security"][:8].replace("$", "%24") + "%2C"
                    # print(code)
                    self.groupCodes[sign][1] += code
                logger.info(self.groupCodes[sign][1])
            return self.groupCodes
        except Exception as e:
            logger.error(str(e))
            return self.groupCodes

    def delete_zixuan_group(self, group, group_list):
        '''根据分组下的字段，删除自选'''
        '''
        深市：0和3开头的，参考0%24000001  000001
        上市：6开头的，参考1%24600600   600600
        URL  ：g=21--十字星   g=22--regular   g=15--codes
        '''
        try:
            url = f"https://myfavor.eastmoney.com/v4/webouter/dslot?appkey=d41d8cd98f00b204e9800998ecf8427e&cb=jQuery331026848723396214824_1698993528080&g={group_list[0]}&scs={group_list[1]}"
            res = requests.get(url=url, headers=self.headers)
            # print("倒数第-" + str(len(codes) - i) + "-个，添加的code为：" + codes[i][0] + "，添加的结果：" + res.text)
            logger.info(res.text)
        except Exception as e:
            logger.error(str(e))

    def query_codes_group(self):
        '''查不同分组下的codes
        # URL  g=1 -- 全部   g=11--短线   g=37--长线   g=21--十字星   g=22--regular   g=15--codes  g=42--AI筛选   g=27--放量
        '''
        # 不同分组对应的sign标记
        signs = [["ten_star", "(1,4,5)"], ["ai_chose", "(3,5)"], ["big_vol", "(3,5)"], ["regular", "(2,4)", "13"], ["codes", "(3,5)", "11"]]
        try:
            for sign in signs:
                # if sign[0] != 'ai_chose' and sign[0] != 'big_vol':
                #     continue
                if sign[0] == 'big_vol':
                    sql = f"""SELECT code from stock.stockinfo{self.date[0:6]} si
                        where si.date = '{self.date[:4]}-{self.date[4:6]}-{self.date[6:]}'
                            AND si.rise_rate >= 5
                          AND si.code < 900000
                          AND INSTR(si.name, 'ST') = 0
                            AND si.price_60week > 0
                          AND si.price >= 1
                          AND si.price_5day > 0
                          AND si.business_vol > 0
                            AND si.price >= si.price_60week
                            AND (
                                (si.rise_rate >= 5 and si.qrr >= 1.5)
                                or (si.raiseordown_limit = 1)
                            ) order by code desc"""
                elif sign[0] == 'ai_chose':
                    sql = f"""SELECT si.code,si.date,si.selected_days,si.level from stock.stockinfo{self.date[0:6]} si
                        where si.date = '{self.date[:4]}-{self.date[4:6]}-{self.date[6:]}'
                            and si.selected_days is not null
                            and si.`level` is not null
                            order by si.level desc; """
                else:
                    sql = f"""select si.code from stock.stockinfo{self.date[0:6]} si where si.date = '{self.date[:4]}-{self.date[4:6]}-{self.date[6:]}' and si.sign in {sign[1]} order by si.rise_rate;"""
                res = list(stock_tools.get_data_fromDB(sql))

                self.groupCodes[sign[0]] = list(res)
            return self.groupCodes
        except Exception as e:
            logger.info(str(e))
            return self.groupCodes

    def query_codes_group_by_sign(self, sign):
        '''根据sign查codes'''
        try:
            # nums = len(originalRes)
            # while nums > 500:
            # sql解释：①、日期为当天，
            # ②、sign标志为2、3；
            # ③、统计近20天内，收盘价大于5日均线的天数，是否大于days_above_5day_avg（可配变量）；
            # ④、筛选出近20天内，最大最小值之差小于30%；
            # ⑤、流通市值小于200亿；均线并排向上；当日的涨幅大于-5%
            sql = f"""
                WITH recent_dates AS (
                    SELECT DISTINCT date
                    FROM stockinfo
                    WHERE date >= DATE_SUB(CURDATE(), INTERVAL 20 DAY)),
                code_stats AS (
                    SELECT si.code,
                           COUNT(CASE WHEN si.price > si.price_5day THEN 1 END) AS days_above_5day_avg
                    FROM stockinfo si
                    JOIN recent_dates rd ON si.date = rd.date
                    GROUP BY si.code),
                code_rate AS (
                    SELECT code, MAX(price_highest) AS max_score, MIN(price_lowest) AS min_score
                    from stockinfo s
                    where  DATE_FORMAT(str_to_date(date, '%Y%m%d'), '%Y-%m-%d') >= CURDATE() - INTERVAL 20 DAY
                    GROUP BY code)
                SELECT si.code,sb.secid,si.sign from stock.stockinfo si 
                join code_rate cr on si.code=cr.code 
                left join code_stats cs on cs.code = si.code
                left join stock.stockbase sb on si.code = sb.code
                where  si.date = '{self.date}' and si.sign in (2,3)
                    and cs.days_above_5day_avg >= {sign[2]}
                    and (cr.max_score -cr.min_score)/ cr.min_score < 0.3
                    and si.circulation_value <20000000000
                    and si.price_60day >= si.price_250day
                    and si.price_30day >= si.price_120day
                    and si.price_20day >= si.price_60day
                    and si.price_10day >= si.price_30day
                    and si.price_5day >= si.price_20day
                    and si.price >= si.price_20day
                    and si.price >= si.price_60week
                    and si.rise_rate > -5;
                """
            res = stock_tools.get_data_fromDB(sql)
            logger.info(str(sign) + "分组数据为：" + str(res))
            return res
        except Exception as e:
            logger.error(str(e))

    def add_zixuan_group(self, group, codes, groupid,east_info):
        '''根据分组下的字段，添加自选'''
        '''
        深市：0和3开头的，参考0%24000001  000001
        上市：6开头的，参考1%24600600   600600
        URL  ：g=21--十字星   g=22--regular   g=15--codes
        '''
        try:
            print("当前添加的分组为：" + group)
            with ThreadPoolExecutor(50) as executor:
                futures = [executor.submit(self.update_zixuan, i,codes,groupid,east_info) for i in range(len(codes))]
        except Exception as e:
            logger.error(str(e))

    def update_zixuan(self,i,codes,groupid,east_info):
        '''更新自选'''
        try:
            if int(codes[i][0]) < 600000:
                url = f"https://myfavor.eastmoney.com/v4/webouter/as?appkey=d41d8cd98f00b204e9800998ecf8427e&cb=jQuery33107394879279037585_1698741576828&g={groupid}&sc=0%24{codes[i][0]}"
            elif int(codes[i][0]) < 688000:
                url = f"https://myfavor.eastmoney.com/v4/webouter/as?appkey=d41d8cd98f00b204e9800998ecf8427e&cb=jQuery33107394879279037585_1698741576828&g={groupid}&sc=1%24{codes[i][0]}"
            else:
                if east_info == 'yangkang':
                    url = f"https://myfavor.eastmoney.com/v4/webouter/as?appkey=d41d8cd98f00b204e9800998ecf8427e&cb=jQuery33107394879279037585_1698741576828&g={groupid}&sc=1%24{codes[i][0]}"
                else:
                    return False
            res = requests.get(url=url, headers=self.headers)
            # logger.info("添加的code为：" + codes[i][0] + "，添加的结果：" + res.text)
        except Exception as e:
            logger.error(e)

    def test(self, add_date):
        """调用的主方法"""
        try:
            # 1、根据add_date日期判断，选择哪天的数据
            if add_date == "20231102":
                self.date = utils.get_current_datetime()[:8]
            else:
                self.date = add_date
            logger.info("当前添加的日期为：" + self.date)

            # 2、获取今天需要添加的code，不同分组下的code,secid
            groupCodes = self.query_codes_group()

            # 3、查询需要添加自选的用户列表
            eastmoney_info = stock_tools.query_stock_user_info()

            for east_info in eastmoney_info:
                # if east_info == "yangkang":
                #     continue
                logger.info("当前更新分组用户为：" + east_info)
                self.headers['Cookie'] = eastmoney_info[east_info]['cookie']
                self.groupCodes = eastmoney_info[east_info]['groupCodes']
                # 查询当前用户的分组数据
                groupCodes_str = self.query_codes_group_tostr()
                logger.info("更新前的分组数据为：" + str(groupCodes_str))

                for group in groupCodes_str.keys():
                    # if group != 'ai_chose':
                    #     continue
                    if group in ['short_term', 'long_term'] or self.groupCodes[group][0] is None:
                        continue
                    logger.info("分组--" + group + "--开始删除")
                    self.delete_zixuan_group(group, groupCodes_str[group])
                    logger.info("分组--" + group + "--已删除完成")

                    logger.info("分组--" + group + "--开始添加")
                    self.add_zixuan_group(group, groupCodes[group], self.groupCodes[group][0],east_info)
                    logger.info("分组--" + group + "--已添加完成")

        except Exception as e:
            logger.error(str(e))

    def args_run(self):
        '''传参'''
        parser = argparse.ArgumentParser(description="创建临时表数据")
        parser.add_argument("--add_date", type=str, help="add_date", default="20231103", required=True)
        # 将参数值读取出来
        args = parser.parse_args()
        add_date = args.add_date
        utils.printLog(add_date)
        self.test(add_date)


if __name__ == '__main__':
    uz = UpdateZixuan()
    tf = stock_tools.check_isBusinessTime()
    if tf:
        uz.test('20260210')
        # uz.args_run()
    else:
        utils.printLog("Today is not business day!!!")
