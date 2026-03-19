# -*- coding: utf-8 -*-
# @Author     : yangkang
from flask import Flask
from app.views.index import index_bp
from app.views.fund import fund_bp
from app.views.stockbase import stockbase_bp
from app.views.stock import stock_bp
from app.views.ai import ai_bp
from app.views.weibo import weibo_bp
from app.views.redbook import redbook_bp
import pymysql


def create_app():
    ''''''
    app = Flask(__name__)

    app.register_blueprint(index_bp)
    app.register_blueprint(stockbase_bp)
    app.register_blueprint(fund_bp)
    app.register_blueprint(stock_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(weibo_bp)
    app.register_blueprint(redbook_bp)

    # 配置MySQL连接
    app.config['MYSQL_HOST'] = '124.221.70.2'
    app.config['MYSQL_USER'] = 'root'
    app.config['MYSQL_PASSWORD'] = 'Xyz_940520'
    app.config['MYSQL_DB'] = 'fund'

    mysql = pymysql.connect(
        host=app.config['MYSQL_HOST'],
        user=app.config['MYSQL_USER'],
        password=app.config['MYSQL_PASSWORD'],
        db=app.config['MYSQL_DB']
    )

    @app.teardown_appcontext
    def close_db(error):
        """确保每次请求结束时关闭数据库连接"""
        if mysql.open:
            mysql.close()


    return app