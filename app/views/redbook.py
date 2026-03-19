# -*- coding: utf-8 -*-
# @Author     : yangkang
from flask import Blueprint,render_template,request,jsonify
from app.api.redbook.red_book import RedBook
from app.common.logger import logger

redbook_bp = Blueprint('redbook',__name__)

@redbook_bp.route("/redbook")
def redbook():
    '''主页'''
    return render_template('redbook.html')

@redbook_bp.route("/redbook/genarate")
def redBookGenerate():
    '''爬取数据'''
    keyword  = request.args.get('keyword')
    print(keyword)

    rb = RedBook()
    data = rb.generateExcel(keyword)
    print('接口：/redbook/genarate,返回：' + str(data))
    logger.info('接口：/redbook/genarate,返回：'+str(data))

    # 返回标准化响应
    return jsonify({
        'status': 'success',
        'data': data,
        'message': '生成完成'
    })