# -*- coding: utf-8 -*-
# @Author     : yangkang
"""
每天早上定时发送早间新闻
"""
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append('/opt/project/stock')
import datetime
from app.common import stock_tools
from app.common import utils
from app.common.logger import logger
from app.config.env_conf import ENV_INFO


class SendMorningNews:
    def __init__(self):
        self.date = utils.get_current_datetime()[:8]
    def send_morning_news(self):
        '''将从news表中查出的新闻  通过邮件发送'''
        try:
            #从库里查询晚间新闻汇总
            start_time =  (datetime.datetime.now() - datetime.timedelta(days=1)).replace(hour=22, minute=0, second=0, microsecond=0).strftime("%Y-%m-%d %H:%M:%S")
            res = stock_tools.get_morning_news(start_time)
            mail_data = {
                "sender": "akaliyk@163.com",
                "recivers": ENV_INFO["mails"]["mailto_list"],
                # "recivers": ['964497701@qq.com'],
                "subject": "早间新闻汇总（精简版）",
                "mainText": f"早间新闻共{len(res)}条（昨日晚间22:00~~当前）(倒序显示)\n",
            }
            for i in res:
                mail_data["mainText"] += f"{str(i[0])[11:]}~~【{i[1]}】\n"

            result = utils.send_morning_newss_mail(mail_data)
            logger.info("早间新闻汇总（精简版）：发送邮件完成")
            return result
        except Exception as e:
            logger.error("早间新闻汇总（精简版）：发送邮件报错："+str(e))
            return False

    def send_morning_prompt_news(self):
        '''将从news表中查出的新闻  通过邮件发送'''
        try:
            #从库里查询晚间新闻汇总
            now = datetime.datetime.now()
            now_time = f"{now.month}月{now.day}日"
            news_time = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S')
            res = stock_tools.get_morning_prompt_news(news_time)
            mail_data = {
                "sender": "akaliyk@163.com",
                # "recivers": ENV_INFO["mails"]["mailto_list"],
                "recivers": ['964497701@qq.com','f_fengpeng@163.com'],
                "subject": f"{now_time}早间新闻速递",
                "mainText": f"creative_news评分及详细内容：{res[0][5]}\n\n{res[0][4]}\n\n\n相关关键词为：{res[0][1]}\n\n\nsummary_news评分及详细内容：{res[0][3]}\n\n{res[0][2]}\n\n问题内容为：{res[0][6]}",
            }

            result = utils.send_morning_newss_mail(mail_data)
            logger.info("早间新闻速递：发送邮件完成")
            return result
        except Exception as e:
            logger.error("早间新闻速递：发送邮件报错："+str(e))
            return False

    def test(self):
        """调用的主方法"""
        # 早间新闻汇总（精简版）
        logger.info("早间新闻汇总（精简版）")
        self.send_morning_news()
        logger.info("全球早间新闻速递")
        self.send_morning_prompt_news()

    def test_demo(self):
        """调用的主方法"""
        self.send_morning_news()


if __name__ == '__main__':
    smn = SendMorningNews()
    smn.test()
    # smn.test_demo()
    # smn.manyword()