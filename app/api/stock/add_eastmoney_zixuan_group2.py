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

    def query_codes_group_tostr(self,groupid):
        '''查当前用户下  不同分组下的codes'''
        # URL  ：g=1 -- 全部   g=11--短线   g=37--长线   g=21--十字星   g=22--regular   g=15--codes  g=42--AI筛选   g=27--放量
        try:
            groupCodes_str = ""
            url = f"https://myfavor.eastmoney.com/v4/webouter/gstkinfos?appkey=d41d8cd98f00b204e9800998ecf8427e&cb=jQuery33107648874507322558_1698995929481&g={groupid}&_=1698995929571"
            res = requests.get(url=url, headers=self.headers).text
            res_json = json.loads(res.split("(")[1].split(")")[0])
            for rj in res_json["data"]["stkinfolist"]:
                # print(rj["security"][:8])
                code = rj["security"][:8].replace("$", "%24") + "%2C"
                # print(code)
                groupCodes_str += code
            logger.info(groupCodes_str)
            return groupCodes_str
        except Exception as e:
            logger.error(str(e))
            return ""

    def delete_zixuan_group(self, groupid, groupCodes_str):
        '''根据分组下的字段，删除自选'''
        '''
        深市：0和3开头的，参考0%24000001  000001
        上市：6开头的，参考1%24600600   600600
        URL  ：g=21--十字星   g=22--regular   g=15--codes
        '''
        try:
            url = f"https://myfavor.eastmoney.com/v4/webouter/dslot?appkey=d41d8cd98f00b204e9800998ecf8427e&cb=jQuery331026848723396214824_1698993528080&g={groupid}&scs={groupCodes_str}"
            res = requests.get(url=url, headers=self.headers)
            # print("倒数第-" + str(len(codes) - i) + "-个，添加的code为：" + codes[i][0] + "，添加的结果：" + res.text)
            logger.info(res.text)
        except Exception as e:
            logger.error(str(e))

    def add_zixuan_group(self, groupid, codes, east_info):
        '''根据分组下的字段，添加自选'''
        '''
        深市：0和3开头的，参考0%24000001  000001
        上市：6开头的，参考1%24600600   600600
        URL  ：g=21--十字星   g=22--regular   g=15--codes
        '''
        try:
            print("当前添加的分组为：" + str(groupid))
            with ThreadPoolExecutor(50) as executor:
                futures = [executor.submit(self.update_zixuan, i,codes,groupid,east_info) for i in range(len(codes))]
        except Exception as e:
            logger.error(str(e))

    def update_zixuan(self,i,codes,groupid,east_info):
        '''更新自选'''
        try:
            if int(codes[i]) < 600000:
                url = f"https://myfavor.eastmoney.com/v4/webouter/as?appkey=d41d8cd98f00b204e9800998ecf8427e&cb=jQuery33107394879279037585_1698741576828&g={groupid}&sc=0%24{codes[i]}"
            elif int(codes[i]) < 688000:
                url = f"https://myfavor.eastmoney.com/v4/webouter/as?appkey=d41d8cd98f00b204e9800998ecf8427e&cb=jQuery33107394879279037585_1698741576828&g={groupid}&sc=1%24{codes[i]}"
            else:
                if east_info == 'yangkang':
                    url = f"https://myfavor.eastmoney.com/v4/webouter/as?appkey=d41d8cd98f00b204e9800998ecf8427e&cb=jQuery33107394879279037585_1698741576828&g={groupid}&sc=1%24{codes[i]}"
                else:
                    return False
            res = requests.get(url=url, headers=self.headers)
            print("添加的code为：" + codes[i] + "，添加的结果：" + res.text)
        except Exception as e:
            logger.error(e)

    def test(self, codes,groupid):
        """调用的主方法"""
        try:
            # 3、查询需要添加自选的用户列表
            east_info = 'yangkang'
            eastmoney_info = stock_tools.query_stock_user_info()
            self.headers['Cookie'] = eastmoney_info[east_info]['cookie']

            # 查询当前用户的分组数据
            groupCodes_str = self.query_codes_group_tostr(groupid)
            logger.info("更新前的分组数据为：" + str(groupCodes_str))

            logger.info("分组--" + groupid + "--开始删除")
            self.delete_zixuan_group(groupid, groupCodes_str)
            logger.info("分组--" + groupid + "--已删除完成")
            #
            logger.info("分组--" + groupid + "--开始添加")
            self.add_zixuan_group(groupid, codes, east_info)
            logger.info("分组--" + groupid + "--已添加完成")

            return {"status": "success", "message": "分组已更新完成"}

        except Exception as e:
            logger.error(str(e))
            return {"status": "false", "message": str(e)}


if __name__ == '__main__':
    uz = UpdateZixuan()
    tf = stock_tools.check_isBusinessTime()
    if tf:
        codes = ['000001', '600600','300739']
        groupid = '27'
        uz.test(codes,groupid)
        # uz.args_run()
    else:
        utils.printLog("Today is not business day!!!")
