# -*- coding: utf-8 -*-
# @Author     : yangkang

from app import create_app

app = create_app()

if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=8888)
# flask默认是没有开启debug模式的，开启debug模式，可以帮助我们查找代码里面的错误  124.221.70.2
# host = '127.0.0.1' 表示设置的ip，如果需要连接手机等设备，可以将手机和电脑连接同一个热点，将host设置成对应的ip
# port 为端口号，可自行设置