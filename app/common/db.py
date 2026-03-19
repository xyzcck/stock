# -*- coding: utf-8 -*-
# @Author     : yangkang
# 需导入pymysql，自行下载包
import pymysql

class DB():

    def __init__(self, conn):
        self.conn = conn
        self.db = None

    def connect(self, database=None):
        if database is None:
            if "database" in self.conn and len(self.conn["database"]):
                database = self.conn["database"]
        try:
            self.db = pymysql.connect(host=self.conn["host"],
                                      port=int(self.conn["port"]),
                                      user=self.conn["username"],
                                      passwd=self.conn["password"],
                                      db=database)
        except Exception as e:
            print(str(e))
            self.db = None

    def close(self):
        try:
            self.db.close()
        except Exception as e:
            pass


    def query(self, sql, database=None, return_type=None):
        """DQL"""
        infos = {
            "status": False,
            "data": None
        }

        if not self.db:
            self.connect(database)
            if not self.db:
                infos[
                    "msg"] = f"connect error! please check {self.conn['host']}:{self.conn['port']} {self.conn['username']}"
                return infos

        if return_type == "json":
            with self.db.cursor(cursor=pymysql.cursors.DictCursor) as cursor:
                try:
                    cursor.execute(sql)
                    infos["data"] =cursor.fetchall()
                    infos["status"] = True
                except Exception as e:
                    infos["msg"] = str(e)
        else:
            with self.db.cursor() as cursor:
                try:
                    cursor.execute(sql)
                    infos["data"] =cursor.fetchall()
                    infos["status"] = True
                except Exception as e:
                    infos["msg"] = str(e)
        return infos

    def update(self, sql, database=None):
        """DML"""
        infos = {
            "status": False,
            "msg": ''
        }

        if not self.db:
            self.connect(database)
            if not self.db:
                infos[
                    "msg"] = f"connect error! please check {self.conn['host']}:{self.conn['port']} {self.conn['username']}"
                return infos

        with self.db.cursor() as cursor:
            try:
                cursor.execute(sql)
                infos["status"] = True
                self.commit()
                self.close()
            except Exception as e:
                infos["msg"] = str(e)

        return infos

    def insert(self, sql, database=None):
        """DML"""
        infos = {
            "status": False,
            "msg": ''
        }
        if not self.db:
            self.connect(database)
            if not self.db:
                infos["msg"] = f"connect error! please check {self.conn['host']}:{self.conn['port']} {self.conn['username']}"
                return infos
        with self.db.cursor() as cursor:
            try:
                cursor.execute(sql)
                infos["status"] = True
                self.commit()
                self.close()
            except Exception as e:
                infos["msg"] = str(e)
        return infos

    def delete(self, sql, database=None):
        """DML"""
        infos = {
            "status": False,
            "msg": ''
        }

        if not self.db:
            self.connect(database)
            if not self.db:
                infos[
                    "msg"] = f"connect error! please check {self.conn['host']}:{self.conn['port']} {self.conn['username']}"
                return infos

        with self.db.cursor() as cursor:
            try:
                cursor.execute(sql)
                infos["status"] = True
                self.commit()
            except Exception as e:
                infos["msg"] = str(e)

        return infos

    def execute(self, sql, database=None):
        """DDL/DML - 执行SQL语句（包括DDL）"""
        infos = {
            "status": False,
            "msg": ''
        }
        if not self.db:
            self.connect(database)
            if not self.db:
                infos[
                    "msg"] = f"connect error! please check {self.conn['host']}:{self.conn['port']} {self.conn['username']}"
                return infos
        with self.db.cursor() as cursor:
            try:
                cursor.execute(sql)
                infos["status"] = True
                # DDL语句通常不需要commit，但为了兼容性保留
                self.commit()
                self.close()
            except Exception as e:
                infos["msg"] = str(e)
        return infos

    def commit(self):
        """TCL"""
        try:
            self.db.commit()
            self.close()
        except Exception as e:
            pass

    def rollback(self):
        """TCL"""
        try:
            self.db.rollback()
            self.close()
        except Exception as e:
            pass

