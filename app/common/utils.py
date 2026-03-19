# -*- coding: utf-8 -*-
# 基础工具
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append('/opt/project/stock')
from app.config.env_conf import HEADERS
import requests,time,datetime
from app.common.db import DB
from app.config.db_conf import DATABASES
from app.config.env_conf import ENV_INFO
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import imageio
from app.common import stock_tools
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import logging,os,random
from tenacity import retry,wait_fixed
import platform
from app.common.logger import logger
# from fake_useragent import UserAgent

# 添加全局变量
# ua = UserAgent()
USER_AGENTS = [
     "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
     "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
     "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
     "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0",
     "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:89.0) Gecko/20100101 Firefox/89.0",
     "Mozilla/5.0 (X11; Linux i686; rv:89.0) Gecko/20100101 Firefox/89.0",
     "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/91.0.864.59",
     "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Edge/91.0.864.59"
 ]
user_agent = random.choice(USER_AGENTS)

def printLog(msg):
    '''打印日志'''
    # printLog(os.path.basename(__file__),msg)
    # utils.printLog(os.path.basename(__file__),msg)
    local_path = os.path.dirname(os.path.abspath(__file__))
    log_path = os.path.join(local_path,f'../logs/info.{datetime.date.today()}.log')
    logging.basicConfig(
        level=logging.INFO,
        filename=log_path,
        format='%(asctime)s - [line:%(lineno)d] - %(levelname)s: %(message)s'
    )
    logging.info(msg)

def stock_sendMail_common(subject,text,reciverName):
    '''将导出后的文件通过邮件发送'''
    # 创建一个带附件的实例
    msg = MIMEMultipart()
    msg['From'] = ENV_INFO["mails"]["sender"]  # 括号里的对应发件人邮箱昵称、发件人邮箱账号
    msg['To'] = reciverName  # 括号里的对应收件人邮箱昵称、收件人邮箱账号
    # msg['To'] = ';'.join(ENV_INFO["mails"]["mailto_list"] )  # 发送多人邮件写法
    msg['Subject'] = subject  # 邮件的主题，也可以说是标题

    # 创建正文，将文本文件添加到MIMEMultipart中
    msg.attach(MIMEText(text, 'plain', 'utf-8'))

    try:
        server = smtplib.SMTP(ENV_INFO["mails"]["smtp_server"], 25)  # 发件人邮箱中的SMTP服务器，默认端口是25
        server.login(ENV_INFO["mails"]["sender"], ENV_INFO["mails"]["password"])  # 括号中对应的是发件人邮箱账号、邮箱密码
        # server.set_debuglevel(1)  # 打印出和SMTP服务器交互的所有信息
        # server.sendmail(sender, reciver, msg.as_string())  # 括号中对应的是发件人邮箱账号、收件人邮箱账号、发送邮件msg.as_string()把MIMEText对象变成str
        server.sendmail(ENV_INFO["mails"]["sender"], reciverName,
                        msg.as_string())  # 第一个参数为发送者，第二个参数为接收者，可以添加多个例如：['hello@163.com','xxx@qq.com',]# 第三个参数为发送的内容
        server.quit()  # 关闭连接
        print('发送成功')
    except Exception:  # 如果 try 中的语句没有执行
        print('发送失败\t\n')


def stock_sendMail(subject,fileName):
    '''将导出后的文件通过邮件发送'''
    # 创建一个带附件的实例
    msg = MIMEMultipart()
    msg['From'] = ENV_INFO["mails"]["sender"]  # 括号里的对应发件人邮箱昵称、发件人邮箱账号
    # msg['To'] = ENV_INFO["mails"]["reciver"]   # 括号里的对应收件人邮箱昵称、收件人邮箱账号
    msg['To'] = ';'.join(ENV_INFO["mails"]["mailto_list"] )  # 发送多人邮件写法
    msg['Subject'] = subject  # 邮件的主题，也可以说是标题

    # 创建正文，将文本文件添加到MIMEMultipart中
    msg.attach(MIMEText('dear,附件是codes', 'plain', 'utf-8'))

    # 构造附件，传送当前目录下  文件
    filename_codes = f"/sto/data/code\{fileName}.xlsx"
    # filename_codes = "/opt/project/stock/sto/code/codes.xlsx"
    att1 = MIMEText(open(filename_codes, 'rb').read(), 'base64', 'utf-8')  # rb以二进制方式读取
    # att1["Content-Type"] = 'application/octet-stream'
    # filename为附件名称，可以任意写，写什么名字，邮件中显示什么名字
    att1["Content-Disposition"] = f'attachment; filename = "{fileName}.xlsx" '
    # 将附件添加到MIMEMultipart中
    msg.attach(att1)

    try:
        server = smtplib.SMTP(ENV_INFO["mails"]["smtp_server"], 25)  # 发件人邮箱中的SMTP服务器，默认端口是25
        server.login(ENV_INFO["mails"]["sender"], ENV_INFO["mails"]["password"])  # 括号中对应的是发件人邮箱账号、邮箱密码
        # server.set_debuglevel(1)  # 打印出和SMTP服务器交互的所有信息
        # server.sendmail(sender, reciver, msg.as_string())  # 括号中对应的是发件人邮箱账号、收件人邮箱账号、发送邮件msg.as_string()把MIMEText对象变成str
        server.sendmail(ENV_INFO["mails"]["sender"], ENV_INFO["mails"]["mailto_list"],
                        msg.as_string())  # 第一个参数为发送者，第二个参数为接收者，可以添加多个例如：['hello@163.com','xxx@qq.com',]# 第三个参数为发送的内容
        server.quit()  # 关闭连接
        print('发送成功')
    except Exception:  # 如果 try 中的语句没有执行
        print('发送失败\t\n')

def stock_sendMail_linux(subject):
    '''将导出后的文件通过邮件发送'''
    # 创建一个带附件的实例
    msg = MIMEMultipart()
    msg['From'] = ENV_INFO["mails"]["sender"]  # 括号里的对应发件人邮箱昵称、发件人邮箱账号
    # msg['To'] = ENV_INFO["mails"]["reciver"]   # 括号里的对应收件人邮箱昵称、收件人邮箱账号
    msg['To'] = ';'.join(ENV_INFO["mails"]["mailto_list"] )  # 发送多人邮件写法
    msg['Subject'] = subject  # 邮件的主题，也可以说是标题

    # 创建正文，将文本文件添加到MIMEMultipart中
    msg.attach(MIMEText('附件是codes，三个表文件，优先查看顺序：小十字星-codes_ten_star,精选-codes_regular_5day,粗选-codes', 'plain', 'utf-8'))

    # 构造附件，传送当前目录下  文件
    # filename_code = "D:\work\pythonProject\stock\sto\code\codes.xlsx"
    filename_codes = "/opt/project/stock/sto/code/codes.xlsx"
    att1 = MIMEText(open(filename_codes, 'rb').read(), 'base64', 'utf-8')  # rb以二进制方式读取
    # att1["Content-Type"] = 'application/octet-stream'
    # filename为附件名称，可以任意写，写什么名字，邮件中显示什么名字
    att1["Content-Disposition"] = 'attachment; filename = "codes.xlsx" '
    # 将附件添加到MIMEMultipart中
    msg.attach(att1)

    filename_codes_ten_star = "/opt/project/stock/sto/code/codes_ten_star.xlsx"
    att2 = MIMEText(open(filename_codes_ten_star, 'rb').read(), 'base64', 'utf-8')  # rb以二进制方式读取
    att2["Content-Disposition"] = 'attachment; filename = "codes_ten_star.xlsx" '
    msg.attach(att2)

    filename_codes_regular_5day = "/opt/project/stock/sto/code/codes_regular_5day.xlsx"
    att3 = MIMEText(open(filename_codes_regular_5day, 'rb').read(), 'base64', 'utf-8')  # rb以二进制方式读取
    att3["Content-Disposition"] = 'attachment; filename = "codes_regular_5day.xlsx" '
    msg.attach(att3)

    try:
        server = smtplib.SMTP(ENV_INFO["mails"]["smtp_server"], 25)  # 发件人邮箱中的SMTP服务器，默认端口是25
        server.login(ENV_INFO["mails"]["sender"], ENV_INFO["mails"]["password"])  # 括号中对应的是发件人邮箱账号、邮箱密码
        # server.set_debuglevel(1)  # 打印出和SMTP服务器交互的所有信息
        # server.sendmail(sender, reciver, msg.as_string())  # 括号中对应的是发件人邮箱账号、收件人邮箱账号、发送邮件msg.as_string()把MIMEText对象变成str
        server.sendmail(ENV_INFO["mails"]["sender"], ENV_INFO["mails"]["mailto_list"],
                        msg.as_string())  # 第一个参数为发送者，第二个参数为接收者，可以添加多个例如：['hello@163.com','xxx@qq.com',]# 第三个参数为发送的内容
        server.quit()  # 关闭连接
        printLog("邮件发送成功！\ncodes.xlsx\ncodes_ten_star.xlsx\ncodes_regular_5day.xlsx")
    except Exception:  # 如果 try 中的语句没有执行
        printLog('发送失败\t\n')


def common_sendMail_linux(mail_data):
    '''公共邮件发送摸板
    1发件人邮箱账号
    2收件人邮箱账号/多人邮箱账号列表
    3邮件主题（标题）
    4邮件正文内容
    5附件内容'''
    try:
        # 创建一个带附件的实例
        msg = MIMEMultipart()
        msg['From'] = mail_data["sender"]  # 括号里的对应发件人邮箱昵称、发件人邮箱账号
        msg['To'] = ';'.join(mail_data["recivers"])  # 发送多人邮件写法
        msg['Subject'] = mail_data["subject"]  # 邮件的主题，也可以说是标题
        # 创建正文，将文本文件添加到MIMEMultipart中
        msg.attach(MIMEText(mail_data["mainText"], 'plain', 'utf-8'))

        # 构造附件，传送当前目录下  文件
        # filename_code = "D:\work\pythonProject\stock\sto\code\codes.xlsx"
        if mail_data.get("attachments"):
            for att in mail_data["attachments"]:
                file_addr = att["file_addr"]
                attachment = MIMEText(open(file_addr, 'rb').read(), 'base64', 'utf-8')  # rb以二进制方式读取
                # filename为附件名称，可以任意写，写什么名字，邮件中显示什么名字
                attachment["Content-Disposition"] = f'attachment; filename = "{att["file_name"]}"'
                # 将附件添加到MIMEMultipart中
                msg.attach(attachment)
                logger.info(f"附件-" + str(att["file_name"]) + "添加成功！")

        server = smtplib.SMTP(ENV_INFO["mails"]["smtp_server"], 25)  # 发件人邮箱中的SMTP服务器，默认端口是25
        server.login(mail_data["sender"], ENV_INFO["mails"]["password"])  # 括号中对应的是发件人邮箱账号、邮箱密码
        # server.set_debuglevel(1)  # 打印出和SMTP服务器交互的所有信息
        # server.sendmail(sender, reciver, msg.as_string())  # 括号中对应的是发件人邮箱账号、收件人邮箱账号、发送邮件msg.as_string()把MIMEText对象变成str
        server.sendmail(mail_data["sender"], mail_data["recivers"],
                        msg.as_string())  # 第一个参数为发送者，第二个参数为接收者，可以添加多个例如：['hello@163.com','xxx@qq.com',]# 第三个参数为发送的内容
        server.quit()  # 关闭连接
        logger.info(f"邮件发送成功！")
        return "success"
    except Exception as e:
        logger.error("发送失败！失败原因：" + str(e))
        return "false"

def send_morning_newss_mail(mail_data):
    '''公共邮件发送摸板
    1发件人邮箱账号
    2收件人邮箱账号/多人邮箱账号列表
    3邮件主题（标题）
    4邮件正文内容'''
    try:
        # 创建一个带附件的实例
        msg = MIMEMultipart()
        msg['From'] = mail_data["sender"]  # 括号里的对应发件人邮箱昵称、发件人邮箱账号
        msg['To'] = ';'.join(mail_data["recivers"])  # 发送多人邮件写法
        msg['Subject'] = mail_data["subject"]  # 邮件的主题，也可以说是标题
        # 创建正文，将文本文件添加到MIMEMultipart中
        msg.attach(MIMEText(mail_data["mainText"], 'plain', 'utf-8'))

        server = smtplib.SMTP(ENV_INFO["mails"]["smtp_server"], 25)  # 发件人邮箱中的SMTP服务器，默认端口是25
        server.login(mail_data["sender"], ENV_INFO["mails"]["password"])  # 括号中对应的是发件人邮箱账号、邮箱密码
        # server.set_debuglevel(1)  # 打印出和SMTP服务器交互的所有信息
        # server.sendmail(sender, reciver, msg.as_string())  # 括号中对应的是发件人邮箱账号、收件人邮箱账号、发送邮件msg.as_string()把MIMEText对象变成str
        server.sendmail(mail_data["sender"], mail_data["recivers"],
                        msg.as_string())  # 第一个参数为发送者，第二个参数为接收者，可以添加多个例如：['hello@163.com','xxx@qq.com',]# 第三个参数为发送的内容
        server.quit()  # 关闭连接
        logger.info(f"邮件发送成功！")
        return "success"
    except Exception as e:
        logger.error("发送失败！失败原因：" + str(e))
        return "false"

def get_db_info(env):
    '''获取数据库信息'''
    assert env in ENV_INFO.keys(), f"ENV_INFO not found {env} config!"
    assert "db_info" in ENV_INFO.get(env).keys(), f"ENV_INFO {env} not found db_info config!"
    return ENV_INFO.get(env).get("db_info")


def get_domainname(env):
    '''获取URL地址'''
    assert env in ENV_INFO.keys(), f"ENV_INFO not found {env} config!"
    assert "domainname" in ENV_INFO.get(env).keys(), f"ENV_INFO {env} not found domainname config!"
    return ENV_INFO.get(env).get("domainname")


def get_default_user_info(env, user="default"):
    '''获取登录用户信息--user='''
    assert env in ENV_INFO.keys(), f"ENV_INFO not found {env} config!"
    assert "users" in ENV_INFO.get(env).keys(), f"ENV_INFO {env} not found users config!"
    assert user in ENV_INFO.get(env).get("users").keys(), f"ENV_INFO {env} users not found user={user} config!"
    return ENV_INFO.get(env).get("users").get(user)

def get_param(url,data=None,headers=None):
    """application/json: requests GET请求"""
    try:
        msg = requests.get(url=url,params=data,headers=headers,timeout=5).json()
    except Exception as e:
        print(str(e))
        return {}
    return msg

def post(url,cookies, data=None):
    """application/json: requests POST请求"""
    try:
        msg = requests.post(url=url,cookies=cookies,json=data, headers=HEADERS["json"]).json()
    except Exception as e:
        print(str(e))
        return {}
    return msg


def get(url, cookies,data=None):
    """application/json: requests GET请求"""
    try:
        msg = requests.get(url=url,cookies=cookies, json=data, headers=HEADERS["json"]).json()
    except Exception as e:
        print(str(e))
        return {}
    return msg


def form_post(op, url, data):
    """x-www-form-urlencoded: requests POST请求"""
    try:
        msg = op.session.post(url, data=data).json()
    except Exception as e:
        print(str(e))
        return {}
    return msg


def form_get(op, url, data=None):
    """x-www-form-urlencoded: requests GET请求"""
    try:
        msg = op.session.get(url, data=data).json()
    except Exception as e:
        print(str(e))
        return {}
    return msg


def session_post(op, url, data):
    """application/json: session POST请求"""
    try:
        msg = op.session.post(url, json=data, headers=HEADERS["json"]).json()
        return msg
    except Exception as e:
        print(str(e))
        return {}


def session_get(op, url, data):
    """application/json: session GET请求"""
    try:
        msg = op.session.get(url, json=data, headers=HEADERS["json"]).json()
        return msg
    except Exception as e:
        print(str(e))
        return {}


def session_form_post(op, url, data):
    """x-www-form-urlencoded: session POST请求"""
    try:
        msg = op.session.post(url, data=data).json()
        return msg
    except Exception as e:
        print(str(e))
        return {}


def session_form_get(op, url, data):
    """x-www-form-urlencoded: session GET请求"""
    try:
        msg = op.session.get(url, data=data).json()
        return msg
    except Exception as e:
        print(str(e))
        return {}


def muti_form_post(url, params, files):
    """muti-form"""
    try:
        msg = requests.post(url, data=params, files=files, headers=HEADERS["muti-form"]).json()
    except Exception as e:
        print(str(e))
        return {}
    return msg


def session_muti_form_post(op, url, params, files):
    """muti-form"""
    try:
        msg = op.session.post(url, data=params, files=files).json()
    except Exception as e:
        print(str(e))
        return {}
    return msg


def get_secidbycode(code):
    '''1根据code，获取secid'''
    if code[0] == "0":
        secid = f"4.{code}"
        return secid
    elif code[0] == "6" or code[0] == "5":
        secid = f"1.{code}"
        return secid
    else:
        secid = f"0.{code}"
        return secid


def get_initial_data(sql):
    '''获取初始数据'''
    db = DB(DATABASES["stock"])
    db.connect("stock")
    data = db.query(sql)
    db.close()
    return data

def insert_data(sql):
    '''插入新成交数据或新查询数据'''
    db = DB(DATABASES["stock"])
    db.connect("stock")
    data = db.insert(sql)
    db.commit()
    db.close()
    return data

def insert_much_data(sql):
    '''插入新成交数据或新查询数据'''
    db = DB(DATABASES["stock"])
    db.connect("stock")
    sql_list = sql.split(";")
    # print(sql_list)
    for sqlX in sql_list[:len(sql_list) - 1]:
        data = db.insert(sqlX)
        print(data)
    # data = db.insert(sql)
    db.commit()
    db.close()
    # return data

def update_much_data(sql):
    '''插入新成交数据或新查询数据'''
    db = DB(DATABASES["stock"])
    db.connect("stock")
    sql_list = sql.split(";")
    # print(sql_list)
    for sqlX in sql_list[:len(sql_list)-1]:
        data = db.update(sqlX)
        print(data)
    db.commit()
    db.close()
    # return data

def update_data(sql):
    '''插入新成交数据或新查询数据'''
    db = DB(DATABASES["stock"])
    db.connect("stock")
    try:
        data = db.update(sql)
        db.commit()
    finally:
        db.close()
    return data

def delete_data(sql):
    '''插入新成交数据或新查询数据'''
    db = DB(DATABASES["stock"])
    db.connect("stock")
    try:
        data = db.delete(sql)
        db.commit()
        db.close()
        printLog(data)
        return data
    except Exception as e:
        printLog(e)

@retry(wait=wait_fixed(3))
def get_new_price(secid):
    '''1获取实时价格--(3s获取一次，不能保证拿到所有实时价格)'''
    url = f"{ENV_INFO['dfcf']['url']}/api/qt/stock/get"
    try:
        data = {
           "fields":"[f42,f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f55,f57,f58,f60,f71,f92,f116,f117,f161,f164,f167,f168,f169,f170,f171]",
            "secid": secid,"type": "CT","sty": "FDPBPFB","st": "z","js": "((x))",
            # 'ut': 'fa5fd1943c7b386f172d6893dbfba10b',
            # 'cb': 'jQuery1124025058519324447044_1597137573647',
            # '_': int(time.time() * 1000) + random.randint(1, 100)
        }
        # 随机User-Agent和请求头
        headers = {
            'Connection': 'keep-alive',
            'User-Agent': user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'Accept-Language': 'zh-CN,zh;q=0.8,en-US;q=0.5,en;q=0.3',
            'Referer': 'http://quote.eastmoney.com/'
        }

        rep = get_param(url, data, headers)
        return rep
    except Exception as e:
        print(e)

def check_done(new_price,price_area):
    ''' 1判断new_price是否区间内，2返回是否done'''
    # new_price = 1600
    TF = check_current_datetime()
    if new_price <= price_area[0]:
        msg = "buy"
        print(msg)
        if TF is True:
            pre_price = price_area[0]
            return pre_price
        else:
            return new_price
    elif new_price >= price_area[1]:
        msg = "sell"
        print(msg)
        if TF is True:
            pre_price = price_area[1]
            return pre_price
        else:
            return new_price
    else:
        return new_price

def get_price_area(price_area,pre_price):
    '''根据pre_price获取建议操作area(list形式，0为下界，1为上界)'''
    price_area[0] = round(pre_price * 0.98146)
    price_area[1] = round(pre_price * 1.03)
    return price_area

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
    am_area = [f'{current_datetime[:8]}093000',f'{current_datetime[:8]}113000']
    pm_area = [f'{current_datetime[:8]}130000',f'{current_datetime[:8]}150000']
    if int(current_datetime) >= int(am_area[0]) and int(current_datetime) <= int(am_area[1]):
        return True
    elif int(current_datetime) >= int(pm_area[0]) and int(current_datetime) <= int(pm_area[1]):
        return True
    else:
        return False



def get_all_code(sql):
    '''1根据sql语句，查询，2返回list'''
    # sql = f"""select code from stockbase;"""
    db = DB(DATABASES["stock"])
    db.connect("stock")
    dbData = db.query(sql)
    assert dbData["status"] == True, "查询数据库失败"
    db.close()
    return dbData["data"]


# def get_new_price(code):
#     '''1根据code获取secid,2获取实时价格--(3s获取一次，不能保证拿到所有实时价格)'''
#     url = f"{ENV_INFO['dfcf']['url']}/api/qt/stock/get"
#     if code[0] == "0":
#         secid = f"4.{code}"
#     elif code[0] == "6":
#         secid = f"1.{code}"
#     else:
#         secid = f"0.{code}"
#     data = {
#         "fields": "[f11,f43,f46,f57,f58,f169,f170,f60,f84,f116,f44,f45,f171,f126,f47,f48,f168,f164,f49,f161,f55,f92,f59,f152,f167,f50,f86,f71,f172,f191,f192,f51,f52,f170]",
#         "secid": secid, "type": "CT", "cmd": "1598612", "sty": "FDPBPFB", "st": "z", "js": "((x))",
#     }
#     rep = get_param(url, data)
#     return rep

def insert_stockinfo(code):
    '''1获取今日信息，2将该条数据插入stockinfo表 '''
    data = get_new_price(code)
    sql = (f"""insert into stockbase(code,date,rise_num,rise_rate,exchange_rate)
        values('{data['f57']}','{get_current_datetime()}','{data['f169']}','{data['f170']}','{data['f168']}');""")

    return data

def fund(code):
    '''plot函数'''
    # df = pd.read_csv("../../data/stocks1.csv")
    sql = f"""SELECT * from found where code in ('{code}') ORDER BY date"""
    data = stock_tools.get_data_fromDB(sql)
    df = pd.DataFrame(data, columns=['1', '2', '3', '4', '5', '6', '7'])
    # print(df)
    x = np.array(df.index)
    print(x)
    y = np.array(df['5'])
    print(y)
    # marker='o'   给图加标记
    # linestyle='dotted'   绘图线加样式
    plt.plot(x, y, marker='*',linestyle='dotted')
    plt.show()
    print(df['5'].std())


def create_gif(image_list, gif_name, duration = 1.0):
    '''
    :param image_list: 这个列表用于存放生成动图的图片
    :param gif_name: 字符串，所生成gif文件名，带.gif后缀
    :param duration: 图像间隔时间
    :return:
    '''
    frames = []
    for image_name in image_list:
        frames.append(imageio.imread(image_name))

    imageio.mimsave(gif_name, frames, 'GIF', duration=duration)
    return

def get_host_os():
    """获取当前系统的类型"""
    # 系统类型  Windows  Linux
    try:
        host_os = platform.system()
        # #32位  64位
        # architecture = platform.architecture()
        # print(host_os)
        # print(os.name)
        # print(architecture)
        return host_os
    except Exception as e:
        logging.error(e)


# def main():
#     #这里放上自己所需要合成的图片
#     image_list = ['../data/images/1.jpg', '../data/images/2.jpg', '../data/images/3.jpg']
#     gif_name = 'new.gif'
#     duration = 1.5
#     create_gif(image_list, gif_name, duration)


get_new_price('0.300567')
# if __name__ == '__main__':
#     main()
