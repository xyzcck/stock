# -*- coding: utf-8 -*-
# @Author     : yangkang
# MySQL配置
# -*- coding: utf-8 -*-
# 数据库信息

DATABASES = {
    "stock": {
        "host": "124.221.70.2",
        "port": 3306,
        "username": "root",
        "password": "Xyz_940520",
        "database": "stock"
    },
    "fund": {
        "host": "124.221.70.2",
        "port": 3306,
        "username": "root",
        "password": "Xyz_940520",
        "database": "fund"
    },
    "weibo": {
        "host": "124.221.70.2",
        "port": 3306,
        "username": "root",
        "password": "Xyz_940520",
        "database": "weibo"
    },
    "history_stock2": {
        "host": "124.71.84.91",
        "port": 3306,
        "username": "root",
        "password": "Xyz_940520",
        "database": "stock"
    },
    "history_stock1": {
        "host": "114.115.218.164",
        "port": 3306,
        "username": "root",
        "password": "Wq98!76qW",
        "database": "stock"
    },
    "IM": {
        "ADMIN": {
            "host": "10.255.244.121",
            "port": 3306,
            "username": None,
            "password": None
        },
        "kefu_ai": {
            "host": "10.255.244.121",
            "port": 3306,
            "username": "message_test",
            "password": "message_test"
        },
        "workspace": {
            "host": "10.255.244.121",
            "port": 3306,
            "username": "workspace_user",
            "password": "workspace_test"
        },
        "IM_messages": {
            "host": "10.255.244.121",
            "port": 3306,
            "username": "message_test",
            "password": "message_test"
        }
    }
}

# FTP
FTP_SERVER = "10.255.209.109"
FTP_PORT = 21
FTP_TIMEOUT = 60
FTP_ENCODING = 'gbk'
FTP_BUFFER_SIZE = 1024

# Exchange邮件
EX_SERVER = "mail.dangdang.com"
# EX_PORT=443
EX_FROM = "duanqizhong@dangdang.com"
EX_PASSWORD = "YUzhen264477"
MAIL_SUFFIX = "@dangdang.com"

# 邮件服务器
SMTP_SERVER = "smtp.outlook.office365.com"
SMTP_PORT = 443
SMTP_FROM = "duanqizhong@dangdang.com"
SMTP_PASSWORD = "YUzhen264477"

# ai  API key: sk-24eca7ad81234a9b89499a4c15a06741
DEEPSEEK_API_KEY = "sk-24eca7ad81234a9b89499a4c15a06741"
# ai  url
DEEPSEEK_URL = "https://api.deepseek.com/chat/completions"
DEEPSEEK_V1_URL = "https://api.deepseek.com/v1"




