import akshare as ak
from app.common.db import DB
from app.config.db_conf import DATABASES
import requests
import pandas as pd
import re

class StockAkshare():
    def __init__(self):
        pass

    def get_stock_hot_rank_em(self):
        '''东方财富网站-股票热度
            限量: 单次返回当前交易日前 100 个股票的人气排名数据'''
        stock_hot_rank_em_df = ak.stock_hot_rank_em()
        return stock_hot_rank_em_df

    def get_stock_hot_search_baidu(self):
        '''百度股市通-热搜股票
        限量: 单次返回指定 symbol, date 和 time 的热搜股票数据'''
        stock_hot_search_baidu_df = ak.stock_hot_search_baidu(symbol="A股", date="20240929", time="今日")
        return stock_hot_search_baidu_df

    def get_stock_keyword_em(self):
        '''东方财富-个股人气榜-热门关键词
        限量: 单次返回指定 symbol 的最近交易日时点数据'''
        stock_hot_keyword_em_df = ak.stock_hot_keyword_em(symbol="SZ000001")
        return stock_hot_keyword_em_df

    def get_stock_zt_pool_strong_em(self):
        '''
        东方财富网-行情中心-涨停板行情-强势股池
        限量: 单次返回指定 date 的强势股池数据；该接口只能获取近期的数据'''
        stock_zt_pool_strong_em_df = ak.stock_zt_pool_strong_em(date='20250310')
        return stock_zt_pool_strong_em_df

    def get_stock_market_activity_legu(self):
        '''
        -赚钱效应分析数据
        限量: 单次返回当前赚钱效应分析数据
        说明：
        涨跌比：即沪深两市上涨个股所占比例，体现的是市场整体涨跌，占比越大则代表大部分个股表现活跃。
        涨停板数与跌停板数的意义：涨停家数在一定程度上反映了市场的投机氛围。当涨停家数越多，则市场的多头氛围越强。真实涨停是非一字无量涨停。真实跌停是非一字无量跌停。
        '''
        stock_market_activity_legu_df = ak.stock_market_activity_legu()
        return stock_market_activity_legu_df
    def get_stock_info_cjzc_em(self):
        '''
        财经早餐
        限量：单次返回全部历史数据
        '''
        stock_info_cjzc_em_df = ak.stock_info_cjzc_em()
        return stock_info_cjzc_em_df

    def get_stock_info_global_sina(self):
        '''
        新浪财经-全球财经快讯
        限量：单次返回最近 20 条新闻数据
        '''
        stock_info_global_sina_df = ak.stock_info_global_sina()
        return stock_info_global_sina_df

    def stock_board_concept_name_em(self):
        '''调东财接口，获取所有的概念，以及涨跌幅情况'''
        try:
            url = "https://79.push2.eastmoney.com/api/qt/clist/get"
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
            # 首次请求获取总数
            initial_params = {
                "pn": "1",
                "pz": "1", }
            r = requests.get(url, params=initial_params | common_params)
            total_count = r.json()['data']['total']

            # 计算分页
            page_size = 100
            total_pages = (total_count + page_size - 1) // page_size

            # 分页请求
            for page in range(1, total_pages + 1):
                params = {
                    "pn": str(page),
                    "pz": str(page_size),
                }
                r = requests.get(url, params=params | common_params)
                data_json = r.json()
                all_items.extend(data_json["data"]["diff"].values())
            print(all_items)
            return all_items
        except Exception as e:
            print(e)
            return []
    def get_stock_board_concept_name_em(self):
        '''
        沪深京板块-概念板块-名称  获取概念，插入stock_concept表
        '''
        try:
            all_items = self.stock_board_concept_name_em()
            print(all_items)

            for i in range(len(all_items)):
                db = DB(DATABASES["stock"])
                print(all_items[i])
                sql = f"""INSERT INTO stock.stock_concept (
                      concept_code,concept_name,defind10,defind11,defind12,defind13,defind14,defind15,defind16,defind17,defind18,last_changed_date,creation_date
                    )
                    VALUES (
                      '{all_items[i]['f12']}','{all_items[i]['f14']}',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL, 
                      NOW(), -- 自动更新最后修改时间为当前时间
                      NOW()  -- 创建时间（仅插入时生效）
                    )
                    ON DUPLICATE KEY UPDATE 
                      concept_name = VALUES(concept_name),
                      defind10 = VALUES(defind10),
                      defind11 = VALUES(defind11),
                      defind12 = VALUES(defind12),
                      defind13 = VALUES(defind13),
                      defind14 = VALUES(defind14),
                      defind15 = VALUES(defind15),
                      defind16 = VALUES(defind16),
                      defind17 = VALUES(defind17),
                      defind18 = VALUES(defind18),
                      last_changed_date = NOW(); -- 冲突时更新最后修改时间"""
                res = db.insert(sql)
            return all_items
        except Exception as e:
            print(e)
            return []

    def get_stock_board_concepts(self,stock_board_code):
        """
        东方财富-沪深板块-概念板块-板块成份
        https://quote.eastmoney.com/center/boardlist.html#boards-BK06551
        :param symbol: 板块名称或者板块代码
        :type symbol: str
        :return: 板块成份
        :rtype: pandas.DataFrame
        """
        allCodes = []
        url = "https://29.push2.eastmoney.com/api/qt/clist/get"
        common_params = {
            "po": "1",
            "np": "2",
            "ut": "bd1d9ddb04089700cf9c27f6f7426281",
            "fltt": "2",
            "invt": "2",
            "fid": "f3",
            "fs": f"b:{stock_board_code} f:!50",
            "fields": "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,"
                      "f24,f25,f22,f11,f62,f128,f136,f115,f152,f45",
            "_": "1626081702127",
        }
        # 首次请求获取总数
        initial_params = {
            "pn": "1",
            "pz": "1", }
        r = requests.get(url, params=initial_params | common_params)
        total_count = r.json()['data']['total']

        # 计算分页
        page_size = 100
        total_pages = (total_count + page_size - 1) // page_size

        # 分页请求
        for page in range(1, total_pages + 1):
            params = {
                "pn": str(page),
                "pz": str(page_size),
            }
            r = requests.get(url, params=params | common_params)
            data_json = r.json()
            allCodes.extend(data_json["data"]["diff"].values())
        print(allCodes)

        return allCodes
    def get_stock_board_concept_cons_em(self):
        '''
        沪深板块-概念板块-板块成份  更新stockbase表
        '''
        try:
            concepts = {}
            # 从库中获取概念数据
            db = DB(DATABASES["stock"])
            sql_concept = """SELECT id,concept_code,concept_name FROM stock.stock_concept;"""
            res_concept = db.query(sql_concept).get('data', [])

            # 检查数据库查询结果
            if not res_concept:
                print("数据库无概念数据")
                return
            for concept in res_concept[:3]:
                concept_id, concept_code, concept_name = concept[0], concept[1], concept[2]
                # 获取成分股数据
                try:
                    print(f"正在获取概念 {concept_name} 的成分股...")
                    stocks = self.get_stock_board_concepts(concept_code)
                except Exception as e:
                    print(f"获取概念 {concept_name} 成分股失败: {str(e)}")
                    continue
                # 检查数据有效性
                if len(stocks) == 0:
                    print(f"概念 {concept_name} 无成分股数据")
                    continue
                # 处理成分股
                for stock in stocks:
                    try:
                        stock_code = stock['f12']  # 使用更安全的iat
                        stock_name = stock['f14']
                    except IndexError:
                        print(f"无效索引: idx={stock}, DataFrame长度={len(stocks)}")
                        continue
                    # 更新概念映射
                    if stock_code in concepts:
                        concepts[stock_code].append(concept_id)
                    else:
                        concepts[stock_code] = [concept_id]
            print("最终概念映射:", concepts)

            # 根据整理好的code+概念数据 更新数据库
            for stock_code, concept_ids in concepts.items():
                db = DB(DATABASES["stock"])
                sql = f"""
                    update stock.stockbase set concepts = '{concept_ids}' where code = '{stock_code}';"""
                res = db.update(sql)


            return concepts
        except Exception as e:
            print(f"全局异常: {str(e)}")
            return []

    def demo(self):
        code = self.get_stock_board_concepts('BK0493')
        print(code)


if __name__ == '__main__':
    sa = StockAkshare()
    # print(sa.demo())
    print(sa.get_stock_board_concept_cons_em())