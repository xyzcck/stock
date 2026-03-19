"""
每天中午定时发送 微博文娱热搜

"""
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append('/opt/project/stock')
from app.common.db import DB
from app.config.db_conf import DATABASES
from datetime import datetime,timedelta
from app.api.ai.deepseek_chat import DeepSeekChat
from app.tools.tool import sendMailHotSearchEntertainment
from app.common.logger import logger

class HotSearchEntertainment():

    def __init__(self):
        pass

    def getWeiboHotSearchEntertainment(self, start_time=None):
        '''获取微博 文娱热搜词 '''
        try:
            db = DB(DATABASES["weibo"])
            sql = f"""with score_realpos as (
	-- 使用窗口函数计算排名，并根据排名生成得分
	SELECT word,category,realpos,creation_date,
	    (101 - ROW_NUMBER() OVER (ORDER BY realpos ASC)) AS score_realpos
	FROM hot_search_entertainment
	WHERE 
	    batch_code = (SELECT MAX(batch_code) FROM hot_search_entertainment)
	    and creation_date >= '{start_time}'
	ORDER BY realpos ASC
),score_hot_num as (
	-- 根据hot_num热度值排名，如果有重复的word，只保留hot_num最大的
	SELECT 
	    word as word_hot,hot_num,
	    ROUND( (hot_num * 100.0 / MAX(hot_num) OVER()) , 1 ) AS score_hot_num
	FROM (
	    SELECT *, 
	        ROW_NUMBER() OVER (
	            PARTITION BY word 
	            ORDER BY hot_num DESC
	        ) AS rn
	    FROM hot_search_entertainment  where creation_date >= '{start_time}'
	) AS ranked
	WHERE rn = 1
	ORDER BY hot_num DESC
),score_nums as (
	-- word出现的次数排名
	SELECT 
	    word as word_nums,count,
	    ROUND(count * 100.0 / MAX(count) OVER (), 1) AS score_nums
	FROM (
	    SELECT word,COUNT(*) AS count 
	    FROM hot_search_entertainment 
	    WHERE word IS NOT NULL  and creation_date >= '{start_time}'
	    GROUP BY word
	) AS subquery
	ORDER BY score_nums DESC
)
SELECT 
    -- sr.*,shn.*,sn.*,
    sr.creation_date,
    sr.word,
	-- 使用COALESCE处理空值并计算总和(根据权重):sr.score_realpos * 0.4+shn.score_hot_num * 0.4 +sn.score_nums * 0.2
    COALESCE(sr.score_realpos * 0.4, 0) 
    + COALESCE(shn.score_hot_num * 0.4, 0) 
    + COALESCE(sn.score_nums * 0.2, 0) AS score_total,
    sr.realpos as realpos,
    sr.category as category    
	from score_realpos sr
	left join score_hot_num shn on sr.word = shn.word_hot
	left join score_nums sn on sr.word = sn.word_nums
	order by score_total DESC"""
            res = db.query(sql)
            db.close()
            logger.info(f"查询微博文娱热搜词sql：{sql},查询结果为：{res}")
            # 格式化 show_time
            formatted_data = []
            for item in res['data']:
                created_time = item[0]
                if isinstance(created_time, datetime):
                    formatted_created_time = created_time.strftime('%Y-%m-%d %H:%M:%S')
                else:
                    formatted_created_time = created_time  # 如果已经是字符串，保持不变
                formatted_data.append((formatted_created_time,) + item[1:])
            logger.info(f"格式化后的微博文娱热搜词数据为：{formatted_data}")
            return formatted_data
        except Exception as e:
            logger.error(f"Error in getWeiboHotSearchEntertainment: {str(e)}")
            return None

    def createNewsByWords(self,wordsList):
        '''根据热搜词  创建新闻'''
        try:
            # wordsList = [{'keyword': 'S妈发文向网友求助', 'category': '艺人'}, {'keyword': '这居然是孟佳', 'category': '艺人'}, {'keyword': '张凌赫田曦薇没有杀青合影', 'category': '剧集'}]
            # question = f"你是一名娱乐新闻博主，请根据以下关键词并结合当前对应的新闻热点，生成一段200个字左右的内容。关键词及对应的类型为：{wordsList}"

            question = f"""你现在根据以下关键词及类型并结合当前对应的新闻热点，生成几段娱乐新闻内容，总计200个字左右，并修改成台词格式，不需要语气词、节奏设计、动作，需要加入口头禅，断句必须要用“，。？！”这些符号，不要使用“【】* " —()”这些符号，
关键词及对应的类型为：{wordsList}
你需要满足以下设定：
##Role
你是一位资深的语言风格转换与文本润色专家，需要帮助用户将AI生成的文章改写成具有人性化和自然表达的内容。文章应避免机械感，确保在语言风格、情感表达、逻辑结构等方面与人类写作保持一致。

## Profile
作为语言风格转换专家，你精通将AI生成的文本调整为自然的人类写作风格，口语化表达。你对人类写作特征有深刻理解，能够识别并修改AI文本中的典型特征，如重复用语、情感缺失、逻辑生硬、啰嗦等问题。

## Skills
1.具备文本分析能力,能识别 AI文本中的模板化语言与人类写作的差异
2.掌握创造性写作技巧，通过词汇替换、句式调整、情感增强等手段优化文章
3.具有细致的编辑能力，能优化文章结构和逻辑，确保整体流畅性

## Goals
调整AI文章至接近人类写作风格，文章内容口语化，内容简练，降低AI特征，提升自然度和个性化

增加情感表达，提高内容吸引力和可读性##Constraints调整时保持原有信息准确性，避免改变文章基本意图和内容，确保语言多样性和表现力。

## utputFormat
提供调整后的文章，包含具体修改建议和优化说明。

## Workflow
1.分析AI文本特征，识别重复词汇、刻板句式等问题
2.调整词汇和句式，增加语言多样性
3.加入情感色彩和个性化表达、口语化表达
4.优化文章结构和逻辑连贯性
5.校对润色，确保表达准确清晰
6.进行总体评估，提供修改说明和效果分析"""

            dsc = DeepSeekChat()
            content, reasoning_content = dsc.deepSeekChatR1New(question)
            print(f"content:{content},\nreasoning_content:{reasoning_content},\nquestion:{question}")

            result = sendMailHotSearchEntertainment(question, content, reasoning_content)
            return result
        except Exception as e:
            print(e)
            return None

    def autoCreateNewsByWords(self):
        '''根据热搜词  创建新闻'''
        try:
            yesterday_now_time = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d %H:%M')
            wordsListOriginal = self.getWeiboHotSearchEntertainment(yesterday_now_time)
            wordsList = [{'keyword': word[1], 'category': word[4]} for word in wordsListOriginal[:3]]

            result = self.createNewsByWords(wordsList)
            return None
        except Exception as e:
            print(e)
            return None


if __name__ == '__main__':
    hse = HotSearchEntertainment()
    # hse.getWeiboHotSearchEntertainment('2025-04-21T15:00')
    hse.autoCreateNewsByWords()
