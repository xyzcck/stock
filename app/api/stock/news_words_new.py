from app.common.db import DB
from app.config.db_conf import DATABASES
from datetime import datetime
import jieba
from collections import Counter
from app.common import utils
from app.common.logger import logger
import jieba.posseg as pseg
import re
from collections import defaultdict

class NewsWords():

    def __init__(self):
        pass

    def get_stop_words(self):
        '''获取自定义的过滤词'''
        try:
            stopwords = utils.get_initial_data("""select word from stock.stop_words""")
            # print(stopwords)
            stopwords = [i[0] for i in stopwords['data']]
            return stopwords
        except Exception as e:
            logger.error("获取自定义的过滤词报错："+str(e))
            return []

    def is_predicate(self,word, flag):
        """判断是否为谓语（动词/形容词）"""
        return flag.startswith(('v', 'a'))  # v:动词 a:形容词
    def get_stock_news_words(self, start_time=None):
        '''获取stock新闻'''
        try:
            # --自定义过滤词列表（可自由添加）
            stopwords = self.get_stop_words()

            # --从库里查询新闻数据（content）（根据开始时间）, 并拼接成字符串
            db = DB(DATABASES["stock"])
            sql = f"""SELECT show_time,title,content from stock.news n """
            if start_time:
                sql = sql + f" WHERE show_time >= '{start_time}'"
            # print(sql)
            res = db.query(sql)['data']
            db.close()
            text = ""
            for i in res:
                text += i[2]

            # --使用精确模式+新词发现(HMM)，并过滤单字词
            # 带词性标注的分词
            words_with_flag = pseg.lcut(text, HMM=True)

            # --多重过滤处理
            filtered_words = [
                word_lower
                for word, flag in words_with_flag
                if (word_lower := word.lower()) not in stopwords  # 过滤自定义词
                   and len(word) >= 2
                   and not self.is_predicate(word, flag)  # 过滤谓语
            ]

            # --统计词频
            word_counts = Counter(filtered_words).most_common(50)
            return word_counts

            # word_counts_demo = [('25', 184), ('科技', 182), ('中国', 166), ('美国', 161), ('ai', 124), ('ai', 105), ('模型', 97), ('汽车', 91), ('10', 85), ('24', 83), ('智能', 83), ('机器人', 82), ('同比', 81), ('计划', 80), ('2024', 80), ('特斯拉', 75), ('数据', 70), ('26', 68), ('美元', 67), ('通过', 66), ('目前', 64), ('人工智能', 64), ('香港', 64), ('经济', 63), ('板块', 63), ('特朗普', 60), ('政府', 60), ('记者', 57), ('亿美元', 57), ('证券', 55), ('乌克兰', 52), ('产业', 52), ('协议', 49), ('今日', 49), ('总统', 48), ('行业', 47), ('基金', 47), ('以来', 46), ('平台', 45), ('方面', 44), ('政策', 43), ('fsd', 43), ('今年', 42), ('正在', 41), ('股东', 41), ('近期', 40), ('交易', 40), ('机构', 40), ('功能', 40), ('20', 40)]
            # # --输出结果
            # max_word_len = max(len(word) for word, _ in word_counts) if word_counts else 0
            # for idx, (word, count) in enumerate(word_counts, 1):
            #     print(f"{idx:2d}. {word:{max_word_len}} - {count}次")
        except Exception as e:
            print(e)
            return []

    def clean_text(self,text):
        """清洗文本：移除标点符号、数字和特殊符号"""
        # 移除非中文、非字母字符（保留中文字符和字母）
        cleaned = re.sub(r'[^\u4e00-\u9fa5a-zA-Z]', '', text)
        return cleaned
    def find_max_repeated_substrings(self,texts, filter_words=None):
        # 参数预处理
        filter_words = set(filter_words) if filter_words else set()

        # 文本预处理
        cleaned_texts = [self.clean_text(t[0]) for t in texts]

        # 记录子串在每篇文本中的出现次数
        substring_counts = defaultdict(lambda: defaultdict(int))

        # 生成所有长度≥2的子串并统计
        for text_idx, text in enumerate(cleaned_texts):
            n = len(text)
            for start in range(n):
                for end in range(start + 2, n + 1):
                    substring = text[start:end]
                    # 过滤自定义词汇
                    if substring in filter_words:
                        continue
                    substring_counts[substring][text_idx] += 1

        # 计算总频次并过滤低频词（总出现次数≥2）
        total_counts = {
            substr: sum(counts.values())
            for substr, counts in substring_counts.items()
            if sum(counts.values()) >= 2
        }

        # 候选排序：长度优先，便于后续覆盖检测
        candidates = sorted(
            total_counts.items(),
            key=lambda x: (-len(x[0]), -x[1], x[0])
        )

        # 覆盖检测：保留最长且总频次最高的子串
        retained = []
        for substr, total in candidates:
            is_covered = False
            for kept_substr, kept_total in retained:
                # 检测是否被保留列表中更长的父串包含
                if (len(substr) < len(kept_substr) and
                        substr in kept_substr and
                        kept_total >= total):
                    is_covered = True
                    break
            if not is_covered:
                retained.append((substr, total))

        # 最终排序规则
        final_result = sorted(
            retained,
            key=lambda x: (-x[1], -len(x[0]), x[0])
        )

        return final_result

    def test(self, start_time=None):
        try:
            # --从库里查询新闻数据（content）（根据开始时间）, 并拼接成字符串
            db = DB(DATABASES["stock"])
            sql = f"""SELECT content from stock.news n """
            if start_time:
                sql = sql + f" WHERE show_time >= '{start_time}'"
            # print(sql)
            texts = list(db.query(sql)['data'])
            db.close()

            # --自定义过滤词列表（可自由添加）
            stopwords = self.get_stop_words()
            # 执行分析
            result = self.find_max_repeated_substrings(texts, filter_words=stopwords)

            # 打印结果
            print("【分析结果】")
            print("字符串".ljust(20), "总频次", "长度")
            print("-" * 40)
            for substr, total in result:
                print(f"{substr:20} {total:6} {len(substr):4}")

        except Exception as e:
            print(e)

    def newsWordsInsert(self,wordsList):
        try:
            nowtime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            for word in wordsList:
                sql = f"""INSERT INTO stock.stop_words
                            (word, defind10, defind11, defind12, defind13, defind14, defind15, defind16, defind17, defind18, creation_date)
                            VALUES('{word['keyword']}', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, '{nowtime}');"""
                res = utils.insert_data(sql)
            return 'success'
        except Exception as e:
            print(e)
            return 'error'



if __name__ == '__main__':
    nw = NewsWords()
    # sn.get_stock_news_recordds('2025-01-17T00:00')
    nw.test('2025-03-03 00:00:00')
