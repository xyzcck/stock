"""
数据库连接池管理 + 安全的 SQL 执行
修复 SQL 注入漏洞，使用参数化查询
"""
import pymysql
from pymysql.cursors import DictCursor
from pymysql.converters import escape_string
from dbutils.pooled_db import PooledDB
from contextlib import contextmanager
from typing import List, Dict, Any, Optional, Tuple, Union
import logging

from app.config.settings import config

logger = logging.getLogger(__name__)

class DatabasePool:
    """数据库连接池管理器"""
    _pools = {}
    
    @classmethod
    def get_pool(cls, db_name: str = 'stock'):
        """获取或创建连接池"""
        if db_name not in cls._pools:
            db_config = config.database
            cls._pools[db_name] = PooledDB(
                creator=pymysql,
                host=db_config.host,
                port=db_config.port,
                user=db_config.user,
                password=db_config.password,
                database=db_config.database,
                charset=db_config.charset,
                mincached=5,      # 初始空闲连接数
                maxcached=20,     # 最大空闲连接数
                maxshared=10,     # 最大共享连接数
                maxconnections=config.database.max_overflow,  # 最大连接数
                blocking=True,    # 连接池满时阻塞等待
                maxusage=None,    # 连接最大使用次数
                setsession=[],    # 会话设置
                ping=1,           # 检查连接是否有效
                cursorclass=DictCursor
            )
            logger.info(f"数据库连接池已创建: {db_name}")
        return cls._pools[db_name]
    
    @classmethod
    @contextmanager
    def get_connection(cls, db_name: str = 'stock'):
        """获取数据库连接的上下文管理器"""
        pool = cls.get_pool(db_name)
        conn = None
        try:
            conn = pool.connection()
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"数据库操作失败: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    @classmethod
    @contextmanager
    def get_cursor(cls, db_name: str = 'stock', cursorclass=DictCursor):
        """获取数据库游标的上下文管理器"""
        with cls.get_connection(db_name) as conn:
            cursor = conn.cursor(cursorclass)
            try:
                yield cursor
                conn.commit()
            except Exception as e:
                conn.rollback()
                logger.error(f"SQL 执行失败: {e}")
                raise
            finally:
                cursor.close()

class StockRepository:
    """股票数据仓储 - 安全的 CRUD 操作"""
    
    def __init__(self, db_name: str = 'stock'):
        self.db_name = db_name
    
    # ==================== 概念相关操作 ====================
    
    def get_all_concepts(self) -> List[Dict]:
        """获取所有概念"""
        with DatabasePool.get_cursor(self.db_name) as cursor:
            sql = "SELECT id, concept_code, concept_name FROM stock.stock_concept"
            cursor.execute(sql)
            return cursor.fetchall()
    
    def batch_upsert_concepts(self, concepts: List[Dict]) -> int:
        """
        批量插入/更新概念数据
        使用参数化查询防止 SQL 注入
        """
        if not concepts:
            return 0
        
        with DatabasePool.get_cursor(self.db_name) as cursor:
            sql = """
                INSERT INTO stock.stock_concept (
                    concept_code, concept_name, defind10, defind11, defind12, 
                    defind13, defind14, defind15, defind16, defind17, defind18,
                    last_changed_date, creation_date
                ) VALUES (
                    %(concept_code)s, %(concept_name)s, NULL, NULL, NULL,
                    NULL, NULL, NULL, NULL, NULL, NULL,
                    NOW(), NOW()
                )
                ON DUPLICATE KEY UPDATE 
                    concept_name = VALUES(concept_name),
                    last_changed_date = NOW()
            """
            # 批量执行
            cursor.executemany(sql, concepts)
            return cursor.rowcount
    
    def update_stock_concepts(self, stock_code: str, concept_ids: List[int]) -> bool:
        """
        更新股票所属概念
        """
        with DatabasePool.get_cursor(self.db_name) as cursor:
            sql = """
                UPDATE stock.stockbase 
                SET concepts = %(concepts)s 
                WHERE code = %(code)s
            """
            cursor.execute(sql, {
                'concepts': str(concept_ids),
                'code': stock_code
            })
            return cursor.rowcount > 0
    
    # ==================== 股票信息相关操作 ====================
    
    def check_table_exists(self, table_name: str) -> bool:
        """检查表是否存在 - 安全的表名处理"""
        # 验证表名格式，只允许 stockinfo + 年月 格式
        if not table_name.startswith('stockinfo') or not table_name[9:].isdigit():
            raise ValueError(f"非法的表名格式: {table_name}")
        
        with DatabasePool.get_cursor(self.db_name) as cursor:
            # 使用参数化查询，但表名不能参数化，需要白名单验证
            sql = f"SHOW TABLES LIKE '{table_name}'"
            cursor.execute(sql)
            return cursor.fetchone() is not None
    
    def create_stockinfo_table(self, table_name: str) -> None:
        """创建 stockinfo 表 - 安全的表名处理"""
        # 验证表名格式
        if not table_name.startswith('stockinfo') or not table_name[9:].isdigit():
            raise ValueError(f"非法的表名格式: {table_name}")
        
        with DatabasePool.get_cursor(self.db_name) as cursor:
            # 使用 f-string 因为表名已经过验证
            sql = f"""
                CREATE TABLE IF NOT EXISTS `{table_name}` (
                    `id` bigint NOT NULL AUTO_INCREMENT,
                    `date` varchar(14) DEFAULT NULL COMMENT '日期',
                    `code` varchar(6) DEFAULT NULL COMMENT '证券代码',
                    `name` varchar(20) DEFAULT NULL COMMENT '证券名称',
                    `price` decimal(12,2) DEFAULT NULL COMMENT '最新价',
                    `rise_rate` decimal(12,2) DEFAULT NULL COMMENT '涨跌幅',
                    `rise_num` decimal(12,2) DEFAULT NULL COMMENT '涨跌额',
                    `business_vol` decimal(20,2) DEFAULT NULL COMMENT '成交量',
                    `trading_vol` decimal(20,2) DEFAULT NULL COMMENT '成交额',
                    `price_amplitude` decimal(12,2) DEFAULT NULL COMMENT '振幅',
                    `price_highest` decimal(12,2) DEFAULT NULL COMMENT '最高价',
                    `price_lowest` decimal(12,2) DEFAULT NULL COMMENT '最低价',
                    `yestoday_price_close` decimal(12,2) DEFAULT NULL COMMENT '昨收',
                    `qrr` decimal(12,2) DEFAULT NULL COMMENT '量比',
                    `exchange_rate` decimal(12,2) DEFAULT NULL COMMENT '换手率',
                    `pe` decimal(12,2) DEFAULT NULL COMMENT '市盈率',
                    `pb` decimal(12,2) DEFAULT NULL COMMENT '市净率',
                    `market_cap` decimal(30,2) DEFAULT NULL COMMENT '总市值',
                    `circulating_market_cap` decimal(30,2) DEFAULT NULL COMMENT '流通市值',
                    `rate_change` decimal(12,2) DEFAULT NULL COMMENT '涨速',
                    `price_change_5min` decimal(12,2) DEFAULT NULL COMMENT '5分钟涨跌',
                    `price_change_60day` decimal(12,2) DEFAULT NULL COMMENT '60日涨跌幅',
                    `price_change_year_begin` decimal(12,2) DEFAULT NULL COMMENT '年初至今涨跌幅',
                    `price_raise_limit` decimal(12,2) DEFAULT NULL COMMENT '涨停价',
                    `price_down_limit` decimal(12,2) DEFAULT NULL COMMENT '跌停价',
                    `sign` bigint DEFAULT NULL COMMENT '标记',
                    `price_5day` decimal(12,2) DEFAULT NULL,
                    `price_10day` decimal(12,2) DEFAULT NULL,
                    `price_20day` decimal(12,2) DEFAULT NULL,
                    `price_30day` decimal(12,2) DEFAULT NULL,
                    `price_60day` decimal(12,2) DEFAULT NULL,
                    `price_120day` decimal(12,2) DEFAULT NULL,
                    `price_250day` decimal(12,2) DEFAULT NULL,
                    `price_5week` decimal(12,2) DEFAULT NULL,
                    `price_10week` decimal(12,2) DEFAULT NULL,
                    `price_20week` decimal(12,2) DEFAULT NULL,
                    `price_30week` decimal(12,2) DEFAULT NULL,
                    `price_60week` decimal(12,2) DEFAULT NULL,
                    `price_120week` decimal(12,2) DEFAULT NULL,
                    `last_changed_date` datetime DEFAULT NULL,
                    `creation_date` datetime DEFAULT NULL,
                    PRIMARY KEY (`id`),
                    UNIQUE KEY `idx_code_date` (`code`,`date`),
                    KEY `index_date` (`date`),
                    KEY `index_code` (`code`)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """
            cursor.execute(sql)
            logger.info(f"表 {table_name} 创建成功")
    
    def batch_upsert_stockinfo(self, table_name: str, stocks_data: List[Dict]) -> int:
        """
        批量插入/更新股票信息 - 完全参数化查询
        """
        if not stocks_data:
            return 0
        
        # 验证表名
        if not table_name.startswith('stockinfo') or not table_name[9:].isdigit():
            raise ValueError(f"非法的表名格式: {table_name}")
        
        with DatabasePool.get_cursor(self.db_name) as cursor:
            sql = f"""
                INSERT INTO {table_name} (
                    date, code, name, price, rise_rate, rise_num, business_vol, trading_vol,
                    price_amplitude, price_highest, price_lowest, yestoday_price_close,
                    qrr, exchange_rate, pe, pb, market_cap, circulating_market_cap,
                    rate_change, price_change_5min, price_change_60day, price_change_year_begin,
                    price_raise_limit, price_down_limit, last_changed_date, creation_date
                ) VALUES (
                    %(date)s, %(code)s, %(name)s, %(price)s, %(rise_rate)s, %(rise_num)s,
                    %(business_vol)s, %(trading_vol)s, %(price_amplitude)s, %(price_highest)s,
                    %(price_lowest)s, %(yestoday_price_close)s, %(qrr)s, %(exchange_rate)s,
                    %(pe)s, %(pb)s, %(market_cap)s, %(circulating_market_cap)s,
                    %(rate_change)s, %(price_change_5min)s, %(price_change_60day)s,
                    %(price_change_year_begin)s, %(price_raise_limit)s, %(price_down_limit)s,
                    NOW(), NOW()
                ) ON DUPLICATE KEY UPDATE
                    name = VALUES(name),
                    price = VALUES(price),
                    rise_rate = VALUES(rise_rate),
                    rise_num = VALUES(rise_num),
                    business_vol = VALUES(business_vol),
                    trading_vol = VALUES(trading_vol),
                    price_amplitude = VALUES(price_amplitude),
                    price_highest = VALUES(price_highest),
                    price_lowest = VALUES(price_lowest),
                    yestoday_price_close = VALUES(yestoday_price_close),
                    qrr = VALUES(qrr),
                    exchange_rate = VALUES(exchange_rate),
                    pe = VALUES(pe),
                    pb = VALUES(pb),
                    market_cap = VALUES(market_cap),
                    circulating_market_cap = VALUES(circulating_market_cap),
                    rate_change = VALUES(rate_change),
                    price_change_5min = VALUES(price_change_5min),
                    price_change_60day = VALUES(price_change_60day),
                    price_change_year_begin = VALUES(price_change_year_begin),
                    price_raise_limit = VALUES(price_raise_limit),
                    price_down_limit = VALUES(price_down_limit),
                    last_changed_date = NOW()
            """
            cursor.executemany(sql, stocks_data)
            return cursor.rowcount
    
    def get_stock_base_codes(self, offset: int = 0, limit: int = 100) -> List[Tuple]:
        """分页获取股票基础代码"""
        with DatabasePool.get_cursor(self.db_name) as cursor:
            sql = """
                SELECT code, secid, code_no, name, cycle_data, cycle_week_data 
                FROM stock.stockbase 
                ORDER BY code_no 
                LIMIT %(limit)s OFFSET %(offset)s
            """
            cursor.execute(sql, {'limit': limit, 'offset': offset})
            return cursor.fetchall()
    
    def get_all_code_count(self) -> int:
        """获取股票总数"""
        with DatabasePool.get_cursor(self.db_name) as cursor:
            sql = "SELECT COUNT(*) as count FROM stock.stockbase"
            cursor.execute(sql)
            result = cursor.fetchone()
            return result['count'] if result else 0
    
    def get_codes_need_update(self, date: str) -> List[Tuple]:
        """获取需要更新的股票代码"""
        table_name = f"stockinfo{date[:6]}"
        
        # 验证表名
        if not table_name.startswith('stockinfo') or not table_name[9:].isdigit():
            raise ValueError(f"非法的表名格式: {table_name}")
        
        with DatabasePool.get_cursor(self.db_name) as cursor:
            sql = f"""
                SELECT code FROM stock.{table_name} 
                WHERE date = %(date)s AND price_5day IS NOT NULL
            """
            cursor.execute(sql, {'date': date})
            return cursor.fetchall()
    
    def update_stockbase_cycle_data(self, code: str, day_history: List[str], week_history: List[str]) -> bool:
        """更新股票周期数据"""
        with DatabasePool.get_cursor(self.db_name) as cursor:
            sql = """
                UPDATE stock.stockbase 
                SET cycle_data = %(day_history)s, 
                    cycle_week_data = %(week_history)s
                WHERE code = %(code)s
            """
            cursor.execute(sql, {
                'day_history': str(day_history),
                'week_history': str(week_history),
                'code': code
            })
            return cursor.rowcount > 0
    
    def get_stock_info_by_code_date(self, code: str, date: str) -> Optional[Dict]:
        """根据代码和日期获取股票信息"""
        table_name = f"stockinfo{date[:6]}"
        
        # 验证表名
        if not table_name.startswith('stockinfo') or not table_name[9:].isdigit():
            raise ValueError(f"非法的表名格式: {table_name}")
        
        with DatabasePool.get_cursor(self.db_name) as cursor:
            sql = f"""
                SELECT * FROM stock.{table_name}
                WHERE code = %(code)s AND date = %(date)s
                LIMIT 1
            """
            cursor.execute(sql, {'code': code, 'date': date})
            return cursor.fetchone()

# 兼容旧版 DB 类接口
class DB:
    """兼容旧版接口的数据库类"""
    
    def __init__(self, db_config: Dict):
        self.db_config = db_config
        self.conn = None
    
    def connect(self, db_name: str = 'stock'):
        """获取连接（实际从连接池获取）"""
        self.conn = DatabasePool.get_pool(db_name).connection()
        return self
    
    def close(self):
        """关闭连接（实际归还连接池）"""
        if self.conn:
            self.conn.close()
            self.conn = None
    
    def query(self, sql: str, params: Union[Dict, Tuple, List] = None) -> Dict:
        """查询 - 安全的参数化查询"""
        try:
            with self.conn.cursor(DictCursor) as cursor:
                cursor.execute(sql, params)
                data = cursor.fetchall()
                return {'status': True, 'data': data}
        except Exception as e:
            logger.error(f"查询失败: {e}, SQL: {sql}")
            return {'status': False, 'error': str(e)}
    
    def insert(self, sql: str, params: Union[Dict, Tuple, List] = None) -> Dict:
        """插入 - 安全的参数化查询"""
        try:
            with self.conn.cursor() as cursor:
                cursor.execute(sql, params)
                self.conn.commit()
                return {'status': True, 'rowcount': cursor.rowcount}
        except Exception as e:
            self.conn.rollback()
            logger.error(f"插入失败: {e}, SQL: {sql}")
            return {'status': False, 'error': str(e)}
    
    def update(self, sql: str, params: Union[Dict, Tuple, List] = None) -> Dict:
        """更新 - 安全的参数化查询"""
        try:
            with self.conn.cursor() as cursor:
                cursor.execute(sql, params)
                self.conn.commit()
                return {'status': True, 'rowcount': cursor.rowcount}
        except Exception as e:
            self.conn.rollback()
            logger.error(f"更新失败: {e}, SQL: {sql}")
            return {'status': False, 'error': str(e)}
    
    def execute(self, sql: str, params: Union[Dict, Tuple, List] = None) -> Dict:
        """执行任意 SQL"""
        try:
            with self.conn.cursor() as cursor:
                cursor.execute(sql, params)
                self.conn.commit()
                return {'status': True, 'rowcount': cursor.rowcount}
        except Exception as e:
            self.conn.rollback()
            logger.error(f"执行失败: {e}, SQL: {sql}")
            return {'status': False, 'error': str(e)}
