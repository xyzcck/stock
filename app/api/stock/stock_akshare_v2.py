# -*- coding: utf-8 -*-
"""
东方财富/AKShare 股票数据获取模块
修复内容：
1. 使用参数化查询防止 SQL 注入
2. 使用连接池管理数据库连接
3. 统一配置管理
"""
import akshare as ak
import requests
import pandas as pd
from typing import List, Dict, Any, Optional
import logging

from app.config.settings import config
from app.infrastructure.persistence.database import StockRepository, DatabasePool

logger = logging.getLogger(__name__)


class StockAkshare:
    """股票数据获取类"""
    
    def __init__(self):
        self.repo = StockRepository()
        self.api_config = config.api
    
    def get_stock_hot_rank_em(self) -> pd.DataFrame:
        """东方财富网站-股票热度"""
        return ak.stock_hot_rank_em()
    
    def get_stock_hot_search_baidu(self) -> pd.DataFrame:
        """百度股市通-热搜股票"""
        return ak.stock_hot_search_baidu(
            symbol="A股", 
            date="20240929", 
            time="今日"
        )
    
    def get_stock_keyword_em(self) -> pd.DataFrame:
        """东方财富-个股人气榜-热门关键词"""
        return ak.stock_hot_keyword_em(symbol="SZ000001")
    
    def get_stock_zt_pool_strong_em(self) -> pd.DataFrame:
        """东方财富网-行情中心-涨停板行情-强势股池"""
        return ak.stock_zt_pool_strong_em(date='20250310')
    
    def get_stock_market_activity_legu(self) -> pd.DataFrame:
        """赚钱效应分析数据"""
        return ak.stock_market_activity_legu()
    
    def get_stock_info_cjzc_em(self) -> pd.DataFrame:
        """财经早餐"""
        return ak.stock_info_cjzc_em()
    
    def get_stock_info_global_sina(self) -> pd.DataFrame:
        """新浪财经-全球财经快讯"""
        return ak.stock_info_global_sina()
    
    def _fetch_eastmoney_concepts(self) -> List[Dict]:
        """
        从东方财富获取概念数据
        内部方法，处理分页逻辑
        """
        url = f"{self.api_config.eastmoney_base_url}/qt/clist/get"
        all_items = []
        
        common_params = {
            "po": "1",
            "np": "2",
            "ut": "bd1d9ddb04089700cf9c27f6f7426281",
            "fltt": "2",
            "invt": "2",
            "fid": "f3",
            "fs": "m:90 t:3 f:!50",
            "fields": "f2,f3,f4,f8,f12,f14,f15,f16,f17,f18,f20,f21,f24,f25,f22,f33,f11,f62,f128,f124,f107,f104,f105,f136",
            "_": "1626075887768",
        }
        
        try:
            # 首次请求获取总数
            initial_params = {"pn": "1", "pz": "1"}
            response = requests.get(
                url, 
                params={**initial_params, **common_params},
                timeout=self.api_config.request_timeout
            )
            response.raise_for_status()
            
            data = response.json()
            total_count = data['data']['total']
            
            # 计算分页
            page_size = self.api_config.page_size
            total_pages = (total_count + page_size - 1) // page_size
            
            # 分页请求
            for page in range(1, total_pages + 1):
                params = {"pn": str(page), "pz": str(page_size)}
                response = requests.get(
                    url, 
                    params={**params, **common_params},
                    timeout=self.api_config.request_timeout
                )
                response.raise_for_status()
                
                data_json = response.json()
                items = list(data_json["data"]["diff"].values())
                all_items.extend(items)
                
            logger.info(f"成功获取 {len(all_items)} 个概念")
            return all_items
            
        except requests.RequestException as e:
            logger.error(f"获取概念数据失败: {e}")
            return []
        except Exception as e:
            logger.error(f"处理概念数据失败: {e}")
            return []
    
    def sync_concepts_to_db(self) -> int:
        """
        同步概念数据到数据库
        使用批量插入/更新，参数化查询
        """
        try:
            # 获取概念数据
            items = self._fetch_eastmoney_concepts()
            if not items:
                logger.warning("未获取到概念数据")
                return 0
            
            # 转换为标准格式
            concepts = []
            for item in items:
                concepts.append({
                    'concept_code': item.get('f12', ''),
                    'concept_name': item.get('f14', '')
                })
            
            # 批量插入/更新
            rowcount = self.repo.batch_upsert_concepts(concepts)
            logger.info(f"成功同步 {rowcount} 个概念到数据库")
            return rowcount
            
        except Exception as e:
            logger.error(f"同步概念数据失败: {e}", exc_info=True)
            return 0
    
    def _fetch_concept_stocks(self, concept_code: str) -> List[Dict]:
        """
        获取概念成分股
        """
        url = f"{self.api_config.eastmoney_base_url}/qt/clist/get"
        all_codes = []
        
        common_params = {
            "po": "1",
            "np": "2",
            "ut": "bd1d9ddb04089700cf9c27f6f7426281",
            "fltt": "2",
            "invt": "2",
            "fid": "f3",
            "fs": f"b:{concept_code} f:!50",
            "fields": "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,f24,f25,f22,f11,f62,f128,f136,f115,f152,f45",
            "_": "1626081702127",
        }
        
        try:
            # 首次请求获取总数
            initial_params = {"pn": "1", "pz": "1"}
            response = requests.get(
                url, 
                params={**initial_params, **common_params},
                timeout=self.api_config.request_timeout
            )
            response.raise_for_status()
            
            data = response.json()
            total_count = data['data']['total']
            
            # 计算分页
            page_size = self.api_config.page_size
            total_pages = (total_count + page_size - 1) // page_size
            
            # 分页请求
            for page in range(1, total_pages + 1):
                params = {"pn": str(page), "pz": str(page_size)}
                response = requests.get(
                    url, 
                    params={**params, **common_params},
                    timeout=self.api_config.request_timeout
                )
                response.raise_for_status()
                
                data_json = response.json()
                items = list(data_json["data"]["diff"].values())
                all_codes.extend(items)
            
            return all_codes
            
        except Exception as e:
            logger.error(f"获取概念 {concept_code} 成分股失败: {e}")
            return []
    
    def sync_concept_stocks_to_db(self, limit: int = None) -> Dict[str, List[int]]:
        """
        同步概念成分股到数据库
        
        Args:
            limit: 限制处理的概念数量，用于测试
        """
        try:
            # 获取所有概念
            concepts = self.repo.get_all_concepts()
            if not concepts:
                logger.warning("数据库中无概念数据")
                return {}
            
            if limit:
                concepts = concepts[:limit]
            
            # 构建股票-概念映射
            stock_concepts: Dict[str, List[int]] = {}
            
            for concept in concepts:
                concept_id = concept['id']
                concept_code = concept['concept_code']
                concept_name = concept['concept_name']
                
                try:
                    logger.info(f"正在获取概念 {concept_name} 的成分股...")
                    stocks = self._fetch_concept_stocks(concept_code)
                    
                    if not stocks:
                        logger.warning(f"概念 {concept_name} 无成分股数据")
                        continue
                    
                    # 处理成分股
                    for stock in stocks:
                        stock_code = stock.get('f12')
                        if not stock_code:
                            continue
                        
                        if stock_code in stock_concepts:
                            stock_concepts[stock_code].append(concept_id)
                        else:
                            stock_concepts[stock_code] = [concept_id]
                            
                except Exception as e:
                    logger.error(f"处理概念 {concept_name} 失败: {e}")
                    continue
            
            # 批量更新数据库
            logger.info(f"开始更新 {len(stock_concepts)} 只股票的概念数据...")
            for stock_code, concept_ids in stock_concepts.items():
                try:
                    self.repo.update_stock_concepts(stock_code, concept_ids)
                except Exception as e:
                    logger.error(f"更新股票 {stock_code} 概念失败: {e}")
            
            logger.info("概念成分股同步完成")
            return stock_concepts
            
        except Exception as e:
            logger.error(f"同步概念成分股失败: {e}", exc_info=True)
            return {}


# 兼容旧版接口
class StockAkshareOld:
    """兼容旧版接口的包装类"""
    
    def __init__(self):
        self._new = StockAkshare()
    
    def get_stock_board_concept_name_em(self):
        """兼容旧方法"""
        return self._new.sync_concepts_to_db()
    
    def get_stock_board_concept_cons_em(self):
        """兼容旧方法"""
        return self._new.sync_concept_stocks_to_db()
