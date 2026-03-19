# -*- coding: utf-8 -*-
# @Author     : yangkang
from flask import Blueprint,render_template,request,jsonify
from app.api.fund.fund_done import FundDone
from app.common.logger import logger

index_bp = Blueprint('index',__name__)

@index_bp.route("/index")
def index():
    '''主页'''
    return render_template('stock/stockeffect.html')

