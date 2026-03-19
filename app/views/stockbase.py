# -*- coding: utf-8 -*-
# @Author     : yangkang
from flask import Blueprint,jsonify,render_template,request
from app.common import db

stockbase_bp = Blueprint('stockbase',__name__)

@stockbase_bp.route("/stockbase")
def stockbase():
    ''''''
    return render_template("stockbase.html")

@stockbase_bp.route("/stockbase/query")
def stockbase_query():
    '''stockbase查询'''
    sql = "SELECT * FROM stockbase"   # sql语句，可自行对应自己数据相应的表进行操作
    data = db.mydb.select_db(sql)  # 用mysql_operate文件中的db的select_db方法进行查询
    print("获取所有stock信息 == >> {}".format(data))  # 在pycharm下打印信息
    return jsonify(data)  # 在页面输出返回信息的json格式

# 表格数据
@stockbase_bp.get('/data')
def table():
    stock_name = request.args.get('stockName', type=str)
    stock_code = request.args.get('stockCode', type=str)
    filters = []
    if stock_name:
        filters.append(stock_name)
    if stock_code:
        filters.append(stock_code)
    roles = Role.query.filter(*filters).layui_paginate()
    return table_api(data=model_to_dicts(schema=RoleOutSchema, data=roles.items), count=roles.total)

