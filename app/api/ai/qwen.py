from app.common.db import DB
from app.config.db_conf import DATABASES
from openai import OpenAI


class Qwen():
    def __init__(self):
        self.client = OpenAI(
            base_url='https://ms-fc-88f667d0-d05d.api-inference.modelscope.cn/v1',
            api_key='213fb520-7789-4c28-9743-c06d9616f3e2',
        )
        self.model = 'Qwen/QwQ-32B-GGUF'

    def qwen_reasoning(self, question):
        print(f'请求问题：{question}')
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{'role': 'user', 'content': question}],
            stream=True
        )

        for chunk in response:
            reasoning_chunk = chunk.choices[0].delta.reasoning_content or ""
            answer_chunk = chunk.choices[0].delta.content or ""

            # 生成包含标识符的流式数据
            if reasoning_chunk:
                print(f"data: REASONING|{reasoning_chunk}\n\n")
                yield f"data: REASONING|{reasoning_chunk}\n\n"
            elif answer_chunk:
                print(f"data: ANSWER|{answer_chunk}\n\n")
                yield f"data: ANSWER|{answer_chunk}\n\n"

    def qwen_reasoning_test(self, question):
        print(f'请求问题：{question}')
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{'role': 'user', 'content': question}],
            stream=False  # 关闭流式传输
        )

        # 直接获取完整响应内容
        reasoning_content = response.choices[0].message.reasoning_content or ""
        answer_content = response.choices[0].message.content or ""

        # 构建完整响应字符串
        full_response = ""
        if reasoning_content:
            full_response += f"data: REASONING|{reasoning_content}\n\n"
        if answer_content:
            full_response += f"data: ANSWER|{answer_content}\n\n"

        print(full_response)
        return full_response

    def qwen_reasoning_full(self, question):
        print(f'请求问题：{question}')
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{'role': 'user', 'content': question}],
            stream=False  # 关闭流式传输
        )

        # 直接获取完整响应内容
        reasoning_content = response.choices[0].message.reasoning_content or ""
        answer_content = response.choices[0].message.content or ""

        # 构建完整响应字符串
        full_response = ""
        if reasoning_content:
            full_response += f"data: REASONING|{reasoning_content}\n\n"
        if answer_content:
            full_response += f"data: ANSWER|{answer_content}\n\n"

        print(full_response)
        return full_response

    # def test(self):
    #     '''  '''
    #     try:
    #         db = DB(DATABASES["fund"])
    #         sql = f"""SELECT code,date,do_price,do_num,sign from fund.history_data_562510 limit 100;"""
    #         res = db.query(sql)['data']
    #         db.close()
    #         question_title = "你是一位基金量化专家，请基于一下历史数据，帮我出一份量化策略报告，不要超过1000字，不要超过1000字，不要超过1000字。\n"
    #         question = question_title+f"【{res}】"
    #         self.qwen_reasoning_test(question)
    #     except Exception as e:
    #         print(e)

if __name__ == '__main__':
    qw = Qwen()
#     content = """你现在是一个内容分享博主，现在需要写一篇关于实时新闻资讯的总结性的帖子，要求体现出标题党的风格。
# 以下是我根据实时新闻提炼出的关键字：
# 关键词 次数
# 美国总统 47
# 特朗普 41
# 同比增长 33
# 以下是具体的新闻：
# 1、【花旗：特朗普的关税可能对韩国GDP增速构成0.12%的拖累】花旗集团的分析师Jin-Wook Kim和Jiuk Choi在一份报告中写道，美国总统特朗普拟对进口到美国的汽车和汽车零部件征收25%的关税，这可能会对韩国国内生产总值(GDP)增速构成0.12%的拖累。
# 2、【特朗普宣布对进口汽车加征关税 外交部：美方做法违反世贸组织规则】外交部发言人郭嘉昆3月27日主持例行记者会。俄新社记者提问，美国总统特朗普宣布对所有进口汽车征收25%关税，这将如何影响中美合作？“我们注意到，美国的主要贸易伙伴已经纷纷作出了回应。”郭嘉昆表示，贸易战、关税战没有赢家，没有哪个国家的发展繁荣是靠加征关税实现的。美方的做法违反世贸组织规则，损害以规则为基础的多边贸易体制和各国人民的共同利益，也无益于解决自身的问题。
# 3、【汽车行业面临“很大困难” 韩国将就美国关税政策采取紧急应对措施】3月27日，韩国产业通商资源部部长表示，美国总统特朗普主张的汽车进口关税政策生效后，预计将给韩国汽车行业带来“相当大的困难”，韩国政府将在未来一个月采取紧急应对措施。
# 4、【业界人士：美汽车关税新政损害多方利益 恐引发美车企大规模裁员】美国总统特朗普26日在白宫签署行政令，对美国进口汽车征收25%关税，相关措施将于4月2日生效。美国业界人士指出，新的关税政策将推高美国的汽车价格，损害消费者利益，对美国汽车行业更是一次“重大打击”。
# 5、【周四你需要知道的隔夜全球要闻】1、美总统特朗普宣布对所有进口汽车征收25%关税，相关措施将于4月2日生效。特朗普还称，美国将会对木材和药物收取关税。2、美国总统特朗普呼吁国会山批准减税计划。3、美国国会预算办公室表示美国财政部最早将在8月份面临支付违约风险。
# 6、特朗普表示，如果欧盟与加拿大合作对美国造成伤害，将会征收更多关税。
# 7、【中国海洋石油：2024年净利润1379亿元 同比增长11.4%】中国海洋石油在港交所公告，2024年实现营收4205.06亿元，同比增长0.9%；净利润1379.36亿元，同比增长11.4%。全年桶油主要成本为28.52美元/桶油当量。董事会已建议派发2024年末期股息每股0.66港元（含税）。
# 8、【珠江啤酒：2024年归母净利润8.1亿元 同比增长29.95%】珠江啤酒公告，2024年实现营业收入57.31亿元，同比增长6.56%；归属于上市公司股东的净利润8.1亿元，同比增长29.95%。公司拟向全体股东每10股派发现金红利1.7元(含税)，送红股0股(含税)，不以公积金转增股本。
# 9、【华荣股份：2024年净利润同比增长0.26% 拟10派10元】华荣股份(603855)3月27日晚间发布2024年年度报告，2024年实现营业收入39.64亿元，同比增长24.01%；归属于上市公司股东的净利润4.62亿元，同比增长0.26%；基本每股收益1.37元。公司拟向全体股东每股派发现金红利1元(含税)。
# 10、【乘联分会：2月皮卡市场销售4.3万辆 同比增长30%】乘联分会数据显示，2025年2月全国皮卡生产3.8万辆，同比增长32%，1-2月皮卡累计生产7.5万辆，同比增9.1%；2025年2月皮卡市场销售4.3万辆，同比增长30%，环比增长18%，处于近5年的历史同期高位水平。
# 11、【生益电子：2024年净利润3.32亿元 实现扭亏为盈】生益电子公告称，公司发布2024年年度报告，2024年实现营业收入46.87亿元，同比增长43.19%；归属于上市公司股东的净利润3.32亿元，实现扭亏为盈。拟向全体股东每10股派发现金股利2.50元（含税）。"""
    eg_content= '中国的首都在哪里？有哪些小吃？'

    qw.qwen_reasoning_full(eg_content)
    # qw.qwen_reasoning_test('中国的首都在哪里？有哪些小吃？')
    # qw.test()


