# -*- coding: utf-8 -*-
"""
股票数据更新模块
修复内容：
1. 使用参数化查询防止 SQL 注入
2. 使用连接池管理数据库连接
3. 使用新的 Repository 模式
4. 统一配置管理
"""
import os
import sys
import pandas as pd
import akshare as ak
import datetime
from typing import List, Dict, Optional
import logging

# 添加项目路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config.settings import config
from app.infrastructure.persistence.database import StockRepository, DatabasePool
from app.common import stock_tools
from app.common.logger import logger


class UpdateStocks:
    """股票数据更新器"""
    
    def __init__(self):
        self.current_date = datetime.datetime.now().strftime("%Y%m%d")
        self.repo = StockRepository()
        self.data_dir = config.app.data_dir / 'stocks_file'
        self.data_dir.mkdir(parents=True, exist_ok=True)
    
    def get_zh_stocks(self) -> Optional[pd.DataFrame]:
        """
        获取 A 股实时数据
        优先从缓存文件读取，否则调用 AKShare 接口
        """
        stocks_file = self.data_dir / f"stock_zh_a_spot_em{self.current_date}.xlsx"
        
        try:
            # 检查缓存文件
            if stocks_file.exists():
                logger.info(f"从缓存文件读取数据: {stocks_file}")
                stocks_df = pd.read_excel(stocks_file, dtype={'代码': str})
                
                # 检查数据量
                if len(stocks_df) >= 5000:
                    logger.info(f"缓存数据有效，共 {len(stocks_df)} 条")
                    return stocks_df
                else:
                    logger.warning(f"缓存数据量不足 ({len(stocks_df)} 条)，重新获取")
            
            # 调用 AKShare 接口
            logger.info("调用 AKShare 接口获取数据...")
            stocks_df = ak.stock_zh_a_spot_em()
            
            # 保存到缓存
            stocks_df.to_excel(stocks_file, index=False)
            logger.info(f"数据已缓存到: {stocks_file}")
            
            return stocks_df
            
        except Exception as e:
            logger.error(f"获取股票数据失败: {e}")
            return None
    
    def _prepare_stock_data(self, row: pd.Series) -> Dict:
        """
        将 DataFrame 行转换为数据库记录格式
        """
        code = row.get('代码', '')
        yestoday_price = row.get('昨收', 0) if pd.notna(row.get('昨收')) else 0
        
        # 计算涨跌停价
        price_raise_limit, price_down_limit = stock_tools.calculate_price_by_code(
            code, yestoday_price
        )
        
        return {
            'date': self.current_date,
            'code': code,
            'name': row.get('名称', ''),
            'price': float(row.get('最新价', 0)) if pd.notna(row.get('最新价')) else 0,
            'rise_rate': float(row.get('涨跌幅', 0)) if pd.notna(row.get('涨跌幅')) else 0,
            'rise_num': float(row.get('涨跌额', 0)) if pd.notna(row.get('涨跌额')) else 0,
            'business_vol': float(row.get('成交量', 0)) if pd.notna(row.get('成交量')) else 0,
            'trading_vol': float(row.get('成交额', 0)) if pd.notna(row.get('成交额')) else 0,
            'price_amplitude': float(row.get('振幅', 0)) if pd.notna(row.get('振幅')) else 0,
            'price_highest': float(row.get('最高', 0)) if pd.notna(row.get('最高')) else 0,
            'price_lowest': float(row.get('最低', 0)) if pd.notna(row.get('最低')) else 0,
            'yestoday_price_close': float(yestoday_price),
            'qrr': float(row.get('量比', 0)) if pd.notna(row.get('量比')) else 0,
            'exchange_rate': float(row.get('换手率', 0)) if pd.notna(row.get('换手率')) else 0,
            'pe': float(row.get('市盈率-动态', 0)) if pd.notna(row.get('市盈率-动态')) else 0,
            'pb': float(row.get('市净率', 0)) if pd.notna(row.get('市净率')) else 0,
            'market_cap': float(row.get('总市值', 0)) if pd.notna(row.get('总市值')) else 0,
            'circulating_market_cap': float(row.get('流通市值', 0)) if pd.notna(row.get('流通市值')) else 0,
            'rate_change': float(row.get('涨速', 0)) if pd.notna(row.get('涨速')) else 0,
            'price_change_5min': float(row.get('5分钟涨跌', 0)) if pd.notna(row.get('5分钟涨跌')) else 0,
            'price_change_60day': float(row.get('60日涨跌幅', 0)) if pd.notna(row.get('60日涨跌幅')) else 0,
            'price_change_year_begin': float(row.get('年初至今涨跌幅', 0)) if pd.notna(row.get('年初至今涨跌幅')) else 0,
            'price_raise_limit': price_raise_limit,
            'price_down_limit': price_down_limit
        }
    
    def save_stocks_data(self, stocks_data: pd.DataFrame) -> int:
        """
        保存股票数据到数据库
        使用批量插入/更新，参数化查询
        """
        if stocks_data is None or stocks_data.empty:
            logger.error("股票数据为空")
            return 0
        
        try:
            # 生成表名
            table_name = config.get_stockinfo_table_name(self.current_date)
            logger.info(f"目标表名: {table_name}")
            
            # 检查表是否存在
            if not self.repo.check_table_exists(table_name):
                logger.info(f"表 {table_name} 不存在，创建新表")
                self.repo.create_stockinfo_table(table_name)
            
            # 准备数据
            records = []
            for _, row in stocks_data.iloc[::-1].iterrows():
                record = self._prepare_stock_data(row)
                records.append(record)
                
                # 每 100 条批量插入一次
                if len(records) >= 100:
                    rowcount = self.repo.batch_upsert_stockinfo(table_name, records)
                    logger.info(f"批量插入 {rowcount} 条记录")
                    records = []
            
            # 插入剩余数据
            if records:
                rowcount = self.repo.batch_upsert_stockinfo(table_name, records)
                logger.info(f"批量插入 {rowcount} 条记录")
            
            logger.info(f"数据保存完成，共 {len(stocks_data)} 条")
            return len(stocks_data)
            
        except Exception as e:
            logger.error(f"保存股票数据失败: {e}", exc_info=True)
            return 0
    
    def run(self) -> bool:
        """
        执行完整的更新流程
        """
        try:
            # 检查是否交易日
            if not stock_tools.check_isBusinessTime():
                logger.info("今天不是交易日，跳过更新")
                return False
            
            logger.info("=" * 50)
            logger.info(f"开始更新股票数据 - 日期: {self.current_date}")
            logger.info("=" * 50)
            
            # 1. 获取数据
            logger.info("步骤 1: 获取股票数据...")
            stocks_data = self.get_zh_stocks()
            if stocks_data is None:
                logger.error("获取数据失败")
                return False
            logger.info(f"获取到 {len(stocks_data)} 条股票数据")
            
            # 2. 保存数据
            logger.info("步骤 2: 保存数据到数据库...")
            saved_count = self.save_stocks_data(stocks_data)
            if saved_count == 0:
                logger.error("保存数据失败")
                return False
            
            logger.info("=" * 50)
            logger.info(f"更新完成 - 共保存 {saved_count} 条记录")
            logger.info("=" * 50)
            return True
            
        except Exception as e:
            logger.error(f"更新流程失败: {e}", exc_info=True)
            return False


# 兼容旧版接口
def main():
    """命令行入口"""
    updater = UpdateStocks()
    success = updater.run()
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
