# -*- coding: utf-8 -*-
# @Author     : yangkang

import logging
import time,datetime
from logging.handlers import TimedRotatingFileHandler
import platform

#创建一个logger
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# 创建一个handler，用于写入日志文件，每天滚动一次
# host_os = get_host_os()
host_os = platform.system()
if host_os == 'Linux':
    handler = TimedRotatingFileHandler(f'/opt/project/stock/logs/info.{datetime.date.today()}.log',when='midnight',interval=1,backupCount=7)
else:
    handler = TimedRotatingFileHandler(f'D:/yangkang/stock/logs/info.{datetime.date.today()}.log',when='D',interval=1,backupCount=7)
handler.setLevel(logging.INFO)

# 创建一个formatter，并设置handler使用该formatter
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
handler.setFormatter(formatter)

# 给logger添加handler
logger.addHandler(handler)





