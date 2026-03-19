from app.common.db import DB
from app.config.db_conf import DATABASES
from datetime import datetime
import jieba
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from collections import Counter
from app.common import utils
from app.common.logger import logger
import jieba.posseg as pseg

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
    def get_stock_news_wordsbf(self, start_time=None):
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

    # 修改preprocess_text方法，允许单字词
    def preprocess_text(self, text):
        """文本预处理：分词（保留单字词）"""
        words = jieba.lcut(text)
        return ' '.join([w for w in words if w.strip()])

    def calculate_similarity(self, text1, text2):
        """计算两个文本的相似度（优化版）"""
        processed_text1 = self.preprocess_text(text1)
        processed_text2 = self.preprocess_text(text2)
        #计算相似度（增加参数防止空词汇）
        vectorizer = TfidfVectorizer(
            token_pattern=r"(?u)\b\w+\b",  # 允许单字词
            stop_words=None  # 禁用默认停用词过滤
        )
        tfidf_matrix = vectorizer.fit_transform([processed_text1, processed_text2])
        if not text1.strip() or not text2.strip():
            return 0.0  # 任意两个空文本的相似度为0

        # 使用sklearn内置余弦相似度计算
        return cosine_similarity(tfidf_matrix[0], tfidf_matrix[1])[0][0]

    def merge_similar_words(self,words_list, similarity_threshold=0.5):
        """
        合并相似词并累加出现次数
        :param words_list: 原始词列表，格式 [('词1', 次数), ...]
        :param similarity_threshold: 相似度阈值(默认0.5)
        :return: 合并后的词列表
        """
        # 在merge_similar_words开头添加验证
        if not words_list:
            return []
        # 转换为字典方便操作
        word_dict = {word: count for word, count in words_list}
        merged = {}
        processed = set()

        # 按词长倒序排序，优先处理长词
        sorted_words = sorted(word_dict.keys(), key=lambda x: len(x), reverse=True)

        for i, current_word in enumerate(sorted_words):
            if current_word in processed:
                continue

            similar_words = [current_word]
            current_count = word_dict[current_word]

            # 与后续词比较相似度
            for compare_word in sorted_words[i + 1:]:
                if compare_word in processed:
                    continue

                similarity = self.calculate_similarity(current_word, compare_word)
                if similarity > similarity_threshold:
                    similar_words.append(compare_word)
                    current_count += word_dict[compare_word]
                    processed.add(compare_word)

            # 保留最长或出现最多的词作为代表
            representative = max(similar_words, key=lambda x: (len(x), word_dict[x]))
            merged[representative] = current_count
            processed.add(current_word)
        print(merged)

        # 按出现次数排序返回
        return sorted(merged.items(), key=lambda x: (-x[1], -len(x[0])))

    def get_stock_news_words(self, start_time=None):
        '''获取stock新闻'''
        try:
            # --从库里查询新闻数据（content）（根据开始时间）, 并拼接成字符串
            db = DB(DATABASES["stock"])
            sql = f"""SELECT 
        word, 
        COUNT(*) AS occurrence 
    FROM stock.news n
    JOIN JSON_TABLE(
        -- 修复1：过滤空值和非JSON数据 --
        CASE WHEN JSON_VALID(n.words) THEN n.words ELSE '[]' END,
        '$[*]' COLUMNS (word VARCHAR(50) PATH '$')
    ) AS words
    WHERE 
        -- 修复2：修正正则表达式语法 --
        word NOT REGEXP 
            '^[0-9]{4}-[0-9]{2}-[0-9]{2}$|'      -- YYYY-MM-DD格式（修复量词）--
            '^[0-9]{2}:[0-9]{2}:[0-9]{2}$|'      -- HH:MM:SS格式（修复量词）--
            '年|月|日|时|分|秒|季度|周|星期|上午|下午|'   -- 中文时间关键词 --
            '^[0-9]+%$|^[0-9]+\\.[0-9]+%$'       -- 百分比格式（转义小数点）--
            """
            if start_time:
                sql = sql + f" and show_time >= '{start_time}'"
            sql = sql + """ GROUP BY word ORDER BY occurrence DESC,CHAR_LENGTH(word) DESC LIMIT 100;"""
            res = db.query(sql)['data']
            db.close()
            logger.info("根据start_time从stock.news表查新闻数据,查询sql为："+sql+"返回结果为："+str(res))

            #合并相似词并累加出现次数
            words = self.merge_similar_words(res)

            return words
        except Exception as e:
            print(e)
            return []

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
    # nw.get_stock_news_wordsbf('2025-03-12 00:00:00')
    nw.get_stock_news_words('2025-03-12 00:00:00')
    #
    # words = (('美国', 16), ('特朗普', 15), ('同比增长', 14), ('特斯拉', 11), ('人工智能', 10), ('关税', 10), ('美股', 10), ('投资者', 8), ('加拿大', 8), ('涨停', 8), ('工业和信息化部', 7), ('美联储', 7), ('前值', 7), ('涨幅', 7), ('预估', 7), ('杭州', 7), ('DeepSeek', 6), ('加拿大央行', 6), ('摩根大通', 6), ('美国总统', 6), ('商务部', 6), ('英特尔', 6), ('英伟达', 6), ('成交额', 6), ('俄罗斯', 6), ('上涨', 6), ('欧盟', 6), ('美国总统特朗普', 5), ('恒生科技指数', 5), ('中小企业', 5), ('三大指数', 5), ('合规管理', 5), ('资本市场', 5), ('董明珠', 5), ('董事长', 5), ('目标价', 5), ('中方', 5), ('股价', 5), ('下跌', 5), ('算力', 5), ('产业生态大会', 4), ('实际控制人', 4), ('IPO辅导', 4), ('可控云计算', 4), ('不确定性', 4), ('股票复牌', 4), ('历史新高', 4), ('亿航智能', 4), ('持股比例', 4), ('上市公司', 4), ('格力电器', 4), ('外交部', 4), ('交易员', 4), ('人民币', 4), ('思特威', 4), ('跟涨', 4), ('道指', 4), ('欧洲', 4), ('企业', 4), ('降息', 4), ('跌停', 4), ('华为', 4), ('港股', 4), ('股东', 4), ('购买', 4), ('减持', 4), ('人工智能理论与算法软件开发', 3), ('DeepSeek大模型', 3), ('标普500指数', 3), ('募集配套资金', 3), ('298亿加元', 3), ('美国国务卿', 3), ('特朗普政府', 3), ('国家数据局', 3), ('核心CPI', 3), ('高质量发展', 3), ('人形机器人', 3), ('新闻发布会', 3), ('首席执行官', 3), ('报复性关税', 3), ('明牌珠宝', 3), ('Meta', 3), ('沪深两市', 3), ('最高水平', 3), ('内蒙一机', 3), ('停火协议', 3), ('恒生指数', 3), ('解决方案', 3), ('发行股份', 3), ('云赛智联', 3), ('互动平台', 3), ('支付现金', 3), ('营业收入', 3), ('价值重估', 3), ('经济增长', 3), ('注册资本', 3), ('环比增长', 3), ('主力合约', 3), ('潍柴重机', 3), ('控股股东', 3))
    #
    # print(nw.merge_similar_words(words))
    #根据上面的wordsList，计算相似度, 判断是否重复,如果相同，则保留一个，累加次数，如果不同，则保留
    # # 示例文本（实际使用时可以从文件读取）
    # text1 = "美国总统"
    # text2 = "美国总统特朗普"
    #
    # # 计算相似度
    # similarity = nw.calculate_similarity(text1, text2)
    # print(f"词相似度: {similarity:.2f}")
    #
    # # 判断是否重复（阈值可根据需求调整）
    # threshold = 0.5
    # if similarity > threshold:
    #     print("相同词！")
    # else:
    #     print("不同词！")
