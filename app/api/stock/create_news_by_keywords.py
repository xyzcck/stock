# -*- coding: utf-8 -*-
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append('/opt/project/stock')
from app.api.stock.news_words import NewsWords
from app.common.db import DB
from app.config.db_conf import DATABASES
from app.api.ai.qwen import Qwen
from app.api.ai.deepseek_chat import DeepSeekChat
import json
import datetime
from app.common.logger import logger
from app.api.stock.send_morning_news import SendMorningNews
from app.tools.tool import checkAppointTimeIsBusinessTime
"""
根据获取的关键词及新闻重新创造新闻
1、查排名靠前的关键词；
2、根据关键词查相关的新闻(几条即可)；
3、通过千问模型根据关键词及新闻创造出一条新的新闻；
4、通过评分机制让模型给创造的新闻评分，不断优化，得到一个最终的新闻；
"""
class CreateNewsByKeywords():
    def __init__(self):
        pass


    def get_news_by_keywords(self,keywords,news_time):
        try:
            str_keywords = "以下是我根据实时新闻提炼出的关键字： \n关键词 次数"
            str_news = "以下是具体的新闻："
            str_sql=""
            for keyword in keywords[:5]:
                print(keyword)
                str_keywords += "\n" + keyword[0] + " " + str(keyword[1])
                sql = f"""(SELECT content FROM news 
  WHERE content LIKE '%{keyword[0]}%'  order by show_time desc LIMIT 5) """
                if str_sql == "":
                    str_sql += sql
                else:
                    str_sql += " UNION " + sql
            db = DB(DATABASES["stock"])
            res = db.query(str_sql)
            db.close()

            for i in range(len(res['data'])):
                str_news += "\n" +str(i+1)+'、'+ res['data'][i][0]

            content_create_prompt = "你现在是一个内容分享博主，现在需要写一篇关于实时新闻资讯的总结性的帖子，要求体现出标题党的风格。\n"+str_keywords+"\n"+str_news
            return content_create_prompt

        except Exception as e:
            print(e)
            return "你现在是一个内容分享博主，现在需要写一篇关于实时新闻资讯的总结性的帖子，要求体现出标题党的风格。"

    def rating_news(self,summary_news):
        try:
            rating_rule = """以下是打分标准：
一、标题评分（共40分）
1. 标题类型匹配度（10分）
提问式 （例：“如何高效阅读一本书？”）：
提出用户痛点问题，引发思考 → 3分
问题具体且与内容高度相关 → 2分
无明确问题或问题模糊 → 0-1分

设问式 （例：“带娃太累？你需要这些方法”）：
自问自答，直击痛点 → 3分
答案与内容高度匹配 → 2分

数字式 （例：“12个0成本副业”）：
明确数字且内容有对应清单 → 3分
数字与内容逻辑一致 → 2分

2. 核心价值展示（10分）
利益式 （例：“气质加分的神态训练方法”）：
直接体现内容价值（如“解决XX问题”“获得XX好处”） → 5分
价值描述具体且可量化（如“3天见效”“提升20%效率”） → 3分
无明确价值或价值不具体 → 0-2分

3. 悬念与好奇感（10分）
悬念式 （例：“高段位女人的3个特质”）：
隐藏关键信息（如“是什么”“为什么”“怎样做”） → 5分
悬念与内容高度关联且引发点击欲 → 3分
悬念与内容脱节 → 0-2分

4. 关键词与用户匹配（10分）
关键词布局 ：
包含1-2个精准关键词（如“副业清单”“早C晚A护肤”） → 5分
关键词与内容高度相关且符合搜索习惯 → 3分
关键词缺失或与内容无关 → 0-2分

用户身份标签 ：
标题中明确受众身份（如“宝妈必看”“职场新人参考”） → 5分
未体现受众身份 → 0-2分


二、正文内容评分（共60分）
1. 结构清晰度（15分）
总分总结构 ：
开头 ：
直接点题+吸引人（如“这期全是干货，先收藏”） → 4分
铺垫过长或无吸引力 → 0-2分

中间 ：
逻辑清晰，分点呈现（如“3个方法+2个案例”） → 5分
信息混乱或无分点 → 0-3分

结尾 ：
金句总结+互动引导（如“关注获取更多技巧”） → 4分
无总结或引导 → 0-2分

2. 价值密度（20分）
实用价值 ：
提供具体步骤、资源、工具或解决方案 → 8分
内容空洞或无实操性 → 0-4分

信息价值 ：
提供新知识、冷知识或独家经验 → 6分
内容常见或无新意 → 0-3分

情绪价值 ：
引发共鸣（如“99%的人会犯的水乳误区”）或治愈感 → 6分
内容平淡无情感 → 0-3分

3. 互动与传播潜力（15分）
互动引导 ：
内容中插入互动指令（如“评论区写出你的想法”“点赞收藏本篇”） → 5分
无互动引导 → 0-2分

传播钩子 ：
包含可分享的元素（如“收藏后转给闺蜜”“测测你的职场性格”） → 5分
无分享动机 → 0-2分

悬念或冲突 ：
内容中设置悬念或对比（如“现任男友与前任男友的差异”） → 5分
内容平铺直叙 → 0-2分

4. 人设与账号一致性（10分）
人设契合度 ：
内容与账号定位（如“职场妈妈”“美妆学生党”）高度一致 → 5分
内容与人设无关 → 0-2分

语言风格 ：
与账号风格一致（如“毒舌测评”“温柔教程”） → 5分
风格突兀 → 0-2分


三、总分判定标准
总分范围	爆款潜力等级	行动建议
80-100分	高潜力爆款	直接发布并优化细节，结合热点话题推广。
60-79分	中等潜力	针对低分项修改（如优化标题悬念或增加互动引导）。
40-59分	低潜力	需大幅调整结构或选题，避免盲目发布。
<40分	非爆款	推荐放弃，重新策划选题或参考高分案例。

四、避坑提示
标题陷阱 ：
过度夸张（如“震惊！XX方法让你月入百万”）→ 平台限流，用户反感。
标题与内容不符（“标题党”）→ 点击率高但完播率低，算法降权。

内容陷阱 ：
无明确价值（如“今天心情不错，分享日常”）→ 用户无收藏/关注动力。
结构松散（如纯感想无干货）→ 互动率低，无法触发推荐。"""
            # rating_content = "你现在是一个专业的内容评审员，你需要根据我给出的打分标准给内容进行打分，如果内容低于90分需要给出修改意见，并根据修改意见输出修改后的完整内容及对应的评分，如果修改后的内容仍低于90分则继续修改直到满足为止。以下是需要评分的内容：\n"+content+rating_rule
            # rating_content = "你现在是一个专业的内容评审员，你需要根据我给出的打分标准给内容进行打分，如果低于90分，则需要根据打分标准对内容进行修改，如果修改后的内容仍低于90分则继续修改直到满足为止。最终输出内容格式为json格式，如：{'summary_score':80,'creative_score':96,'creative_news':'creative_news'},字段解释：summary_score-原始内容的评分，creative_score-修改后的内容评分，creative_news-修改后的内容" \
            #                  "。以下是需要评分的内容：\n"+summary_news+rating_rule
            rating_content = f"""你现在把以下内容修改成台词格式，不需要语气词、节奏设计、动作，需要加入口头禅，断句必须要用“，。？！”这些符号，不要使用“【】* " —()”这些符号，尽量控制在220字以内，只保留3-5段新闻，每段新闻前加第几，开头加20-30个字的总结性、吸引人的钩子段落，以下是要修改的内容：
{summary_news}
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
            return rating_content

        except Exception as e:
            print(e)

    def insert_creative_news_to_prompt(self,news,now_time):
        try:
            sql = f"""INSERT INTO stock.prompt_news
(key_words, summary_news, summary_score, creative_news, creative_score, defind11, defind12, defind13, defind14, defind15, defind16, defind17, defind18, last_changed_date, creation_date)
VALUES('{str(news['keywords'][:10]).replace("'", '"')}', '{news['summary_news']}', 0, '{news['creative_news']}', 0, '{news['defind11']}', NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, '{now_time}');"""
            db = DB(DATABASES["stock"])
            res = db.insert(sql)
            db.close()
            logger.info("插入数据成功："+str(res)+"，插入sql为："+sql)
            return res

        except Exception as e:
            print(e)

    def createNewsRealTime(self,keywords):
        try:
            now_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            news_time = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S')
            # news_time = '2025-04-07 09:00:00'
            logger.info("当前时间为："+now_time+"，查询新闻时间起始为："+news_time)

            news = {
                'keywords': keywords,
            }

            # 2、根据关键词查相关的新闻(几条即可)；
            content_create_prompt = self.get_news_by_keywords(keywords,news_time)
            logger.info("根据关键词查到的新闻为："+str(content_create_prompt))

            # 3、通过千问模型根据关键词及新闻创造出一条新的新闻；
            print(content_create_prompt)
            dsc = DeepSeekChat()
            summary_news = dsc.deepSeekChatByQuestionFull(question=content_create_prompt)
            summary_news = summary_news[0].encode('gbk', errors='ignore').decode('gbk')
            logger.info("根据千问模型得到的初始新闻为："+str(summary_news))
            news['summary_news'] = summary_news

            # 4、通过评分机制让模型给创造的新闻评分，不断优化，得到一个最终的新闻；
            rating_content = self.rating_news(summary_news)
            logger.info("根据评分机制得到的新闻为："+str(rating_content))
            news['defind11'] = rating_content
            creative_news = dsc.deepSeekChatByQuestionFull(question=rating_content)
            print(creative_news[0].encode('gbk', errors='ignore').decode('gbk'))
            creative_news = creative_news[0].encode('gbk', errors='ignore').decode('gbk')
            logger.info("根据评分机制得到的最终新闻为："+str(creative_news))
            news['creative_news'] = creative_news

            # 5、将数据插入promat_news表；
            logger.info("插入数据前为："+str(news))
            res = self.insert_creative_news_to_prompt(news,now_time)

            # 6、发送邮件
            smn = SendMorningNews()
            smn.send_morning_prompt_news()

        except Exception as e:
            print(e)
    def test(self):
        try:
            now_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            #默认获取昨天的当前时间，如果昨天是交易日，则获取昨天的18:00:00的时间
            news_time = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S')
            if checkAppointTimeIsBusinessTime(datetime.datetime.now() - datetime.timedelta(days=1)):
                news_time = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime('%Y-%m-%d 18:00:00')
            # news_time = '2025-04-07 09:00:00'
            logger.info("当前时间为："+now_time+"，查询新闻时间起始为："+news_time)

            # 1、查排名靠前的关键词；
            nw = NewsWords()
            keywords = nw.get_stock_news_words(news_time)[:10]
            logger.info("查询关键词前10为："+str(keywords))
            news = {
                'keywords': keywords,
            }

            # 2、根据关键词查相关的新闻(几条即可)；
            content_create_prompt = self.get_news_by_keywords(keywords,news_time)
            logger.info("根据关键词查到的新闻为："+str(content_create_prompt))

            # 3、通过千问模型根据关键词及新闻创造出一条新的新闻；
            print(content_create_prompt)
            # qw = Qwen()
            # result = qw.qwen_reasoning_full(content_create_prompt)
            dsc = DeepSeekChat()
            summary_news = dsc.deepSeekChatByQuestionFull(question=content_create_prompt)
            summary_news = summary_news[0].encode('gbk', errors='ignore').decode('gbk')
            logger.info("根据千问模型得到的初始新闻为："+str(summary_news))
            news['summary_news'] = summary_news

            # 4、通过评分机制让模型给创造的新闻评分，不断优化，得到一个最终的新闻；
            rating_content = self.rating_news(summary_news)
            logger.info("根据评分机制得到的新闻为："+str(rating_content))
            news['defind11'] = rating_content
            creative_news = dsc.deepSeekChatByQuestionFull(question=rating_content)
            print(creative_news[0].encode('gbk', errors='ignore').decode('gbk'))
            creative_news = creative_news[0].encode('gbk', errors='ignore').decode('gbk')
            logger.info("根据评分机制得到的最终新闻为："+str(creative_news))
            news['creative_news'] = creative_news
            # # 提取JSON部分
            # start = creative_news.find('```json\n') + len('```json\n')
            # end = creative_news.find('\n```', start)
            # json_str = creative_news[start:end]
            # # 转换为字典
            # result_dict = json.loads(json_str)
            # news.update(result_dict)

            # 5、将数据插入promat_news表；
            logger.info("插入数据前为："+str(news))
            res = self.insert_creative_news_to_prompt(news,now_time)

        except Exception as e:
            print(e)

if __name__ == '__main__':
    cnbk = CreateNewsByKeywords()
    cnbk.test()
    #
    # news = {'keywords': [('美国总统', 56), ('特朗普', 50), ('归母净利润', 41), ('营业收入', 36), ('同比增长', 33), ('25%关税', 28), ('同比下降', 16), ('人工智能', 16), ('特斯拉', 16), ('涨停', 16), ('股价', 15), ('铝产业高质量发展实施方案', 14), ('控股股东', 14), ('董事长', 14), ('恒生科技指数', 13), ('上市公司', 13), ('归属于上市公司股东的净利润', 12), ('博鳌亚洲论坛', 12), ('市场监管总局', 12), ('新闻发布会', 12), ('汽车零部件', 12), ('港股', 12), ('美股', 12), ('工业和信息化部', 11), ('金融行业', 11), ('港交所', 11), ('商务部', 11), ('成交额', 11), ('关键词提取工具', 10), ('汽车关税', 10), ('历史新高', 10), ('加拿大', 10), ('美联储', 10), ('营收', 10), ('欧盟', 10), ('涨幅', 10), ('创业板指', 9), ('现金红利', 9), ('进口汽车', 9), ('兴业银行', 9), ('中毅达', 9), ('马斯克', 9), ('沪指', 9), ('恒大汽车', 8), ('通用汽车', 8), ('泡泡玛特', 8), ('教育部', 8), ('比亚迪', 8), ('投资者', 8), ('财政部', 8), ('副总裁', 8), ('投资', 8), ('跌幅', 8), ('AI', 8), ('跟涨', 8), ('OpenAI', 7), ('中国人民银行', 7), ('首席执行官', 7), ('中信证券', 7), ('加征关税', 7), ('董事会', 7), ('深交所', 7), ('化工股', 7), ('俄罗斯', 7), ('法国', 7), ('蔚来', 7), ('含税', 7), ('微软', 7), ('高盛', 7), ('DeepSeek', 6), ('标普500指数', 6), ('基本每股收益', 6), ('实际控制人', 6), ('注册资本', 6), ('工商变更', 6), ('中芯国际', 6), ('中信建投', 6), ('数组格式', 6), ('海尔智家', 6), ('实施方案', 6), ('提取结果', 6), ('十部门', 6), ('外交部', 6), ('英伟达', 6), ('净亏损', 6), ('消费者', 6), ('CEO', 6), ('印度', 6), ('谷歌', 6), ('英国', 6), ('纳指', 6), ('上市', 6), ('A股', 6)], 'summary_news': '**震惊！特朗普又搞大动作！全球炸锅，中国投资者却偷偷数钱？**  \n\n**【特朗普关税风暴再起！美国盟友集体暴怒，马斯克都坐不住了！】**  \n美国总统特朗普再次挥舞“关税大棒”，对进口汽车加征25%关税，瞬间引爆全球怒火！墨西哥、欧盟、加拿大集体抗议，连特斯拉CEO马斯克都公开反对！华尔街警告：**每辆车涨价数千美元！** 但更劲爆的是——**汽车厂商根本不买账，拒绝搬回美国！** 特朗普这次真的失算了？  \n\n**【科学家集体逃亡！75%顶尖人才要逃离美国，欧洲笑纳大礼！】**  \n《Nature》最新调查震撼全球！**75%的美国科学家考虑跑路！** 原因？特朗普政策太混乱，科研经费狂砍！欧洲和加拿大成最大赢家，疯狂抢人！美国科技霸权要凉？  \n\n**【中国银行股狂撒钱！分红率破纪录，股民狂欢！】**  \n特朗普在全球搞事情，中国投资者却在闷声发财！**兴业银行分红率首次突破30%！** 中信建投、山东黄金业绩亮眼，**五大险企日赚9.48亿！** 这波红利，你抓住了吗？  \n\n**♂【特朗普一边加税，一边在越南狂建高尔夫球场！】**  \n没错！就在全球被关税搞得焦头烂额时，**特朗普集团悄悄在越南布局数十亿美元项目！** 高尔夫、豪华酒店全安排上！说好的“美国优先”呢？  \n\n**【终极疑问：特朗普到底在下一盘什么棋？】**  \n加关税、逼盟友、科学家跑路、自己海外捞金……这操作，你看懂了吗？评论区见！  \n\n**#特朗普 #关税大战 #全球震荡 #中国投资机会 #吃瓜看戏**  \n\n（**PS：关注我，第一时间get全球财经猛料！**）', 'summary_score': 75, 'creative_score': 92, 'creative_news': '【特朗普关税风暴再起！全球汽车产业震荡，中国投资者如何抓住机遇？】\n\n美国总统特朗普宣布对进口汽车加征25%关税，引发全球汽车产业震荡。欧盟、墨西哥、加拿大等主要贸易伙伴强烈抗议，特斯拉CEO马斯克公开表示反对。华尔街分析师预测，这一政策可能导致每辆进口汽车价格上涨数千美元。\n\n【科学家流失危机：美国科研人才为何集体出走？】\n\n《Nature》最新调查显示，75%的美国顶尖科学家考虑离开美国，主要原因是特朗普政府削减科研经费和政策不确定性。欧洲和加拿大正积极吸引这些人才，美国科技优势面临挑战。\n\n【中国金融市场迎来分红季，投资者如何把握机会？】\n\n在中国市场，兴业银行分红率首次突破30%，中信建投、山东黄金等公司业绩亮眼。五大保险公司日均盈利达9.48亿元，为投资者带来丰厚回报。\n\n【特朗普商业帝国海外扩张引争议】\n\n值得注意的是，特朗普集团正在越南投资数十亿美元建设高尔夫球场和豪华酒店项目，这一商业行为与其"美国优先"政策形成鲜明对比。\n\n【深度分析：全球贸易格局将如何演变？】\n\n专家认为，当前全球贸易紧张局势可能加速产业链重组，中国投资者需要密切关注政策变化，把握潜在投资机会。您如何看待这一系列事件？欢迎在评论区分享观点。\n\n#全球贸易 #投资机会 #特朗普政策 #金融市场 #科技人才'}
    # cnbk.insert_creative_news_to_prompt(news,datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'))