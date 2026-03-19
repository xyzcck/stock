import sys, os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append('/opt/project/stock')
from app.common import utils
import datetime
import chinese_calendar
from app.common.logger import logger
def sendMailHotSearchEntertainment(question,content, reasoning_content):
    '''获取文娱热搜新闻  通过邮件发送'''
    try:
        # 从库里查询晚间新闻汇总
        now = datetime.datetime.now()
        now_time = f"{now.month}月{now.day}日"
        # news_time = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S')
        mail_data = {
            "sender": "akaliyk@163.com",
            # "recivers": ENV_INFO["mails"]["mailto_list"],
            "recivers": ['964497701@qq.com' ,'swallow_jy@163.com'],
            "subject": f"{now_time}\n娱乐显微镜",
            "mainText": f"生成内容：{content}\n\n\n问题及热搜词为：{question}\n\n\n生成内容的思考过程为：{reasoning_content}",
        }

        result = utils.send_morning_newss_mail(mail_data)
        logger.info("获取文娱热搜新闻  通过邮件发送成功")
        return result
    except Exception as e:
        logger.error("获取文娱热搜新闻：发送邮件报错： " +str(e))
        return False



def checkAppointTimeIsBusinessTime(appoint_time):
    """判断当天是否是交易日"""
    # 获取现在的时间
    dt = datetime.datetime.now().date()
    # print(weekno)
    # 判断是不是工作日
    # appoint_time = datetime.datetime.strptime(appoint_time, "%Y-%m-%d")
    if chinese_calendar.is_workday(appoint_time):
        if appoint_time.weekday() < 5:
            # print("交易日")
            return True
        else:
            # print("非交易日")
            return False
    else:
        # print("非交易日")
        return False