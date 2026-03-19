# -*- coding: utf-8 -*-
# @Author     : yangkang

from flask import Blueprint,render_template,request
import app

fund_bp = Blueprint('fund',__name__)

# 其他路由和函数定义将在下面继续
def query_articles():
    with app.mysql.cursor() as cursor:
        sql = f"""select f.code,f.name,fd.do_price,fd.maxdone_price,fd.mindone_price from fund.funds f left join fund.fund_done fd 
            on f.code = fd.code 
            where fd.id in (select max(fd2.id) from fund.fund_done fd2 where fd2.code in (562510,515210) group by fd2.code);"""
        cursor.execute(sql)
        results = cursor.fetchall()
    return results

# def insert_article(title, content):
#     with mysql.cursor() as cursor:
#         sql = "INSERT INTO articles (title, content) VALUES (%s, %s)"
#         cursor.execute(sql, (title, content))
#         mysql.commit()
#
# def update_article(article_id, title, content):
#     with mysql.cursor() as cursor:
#         sql = "UPDATE articles SET title=%s, content=%s WHERE id=%s"
#         cursor.execute(sql, (title, content, article_id))
#         mysql.commit()
#
# def delete_article(article_id):
#     with mysql.cursor() as cursor:
#         sql = "DELETE FROM articles WHERE id=%s"
#         cursor.execute(sql, article_id)
#         mysql.commit()