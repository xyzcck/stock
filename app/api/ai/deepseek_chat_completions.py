# -*- coding: utf-8 -*-
from openai import OpenAI
import requests
import json
from app.config.db_conf import DEEPSEEK_API_KEY, DEEPSEEK_V1_URL

class DeepSeekChatCompletions:
    def __init__(self):
        self.client = OpenAI(api_key=f"{DEEPSEEK_API_KEY}", base_url=DEEPSEEK_V1_URL)
    def deepSeekChatCompletionsByQuestion(self, messages):
        response = self.client.chat.completions.create(
            # model="deepseek-reasoner",
            model="deepseek-chat",
            messages=messages
        )
        print(response.choices[0].message)
        return response.choices[0].message

    def test(self):
        messages = []
        while True:
            question = input("请输入问题：")

            message = {"role": "user", "content": question}
            messages.append(message)
            print(messages)
            res = self.deepSeekChatCompletionsByQuestion(messages)
            # 只保留必要字段
            messages.append({
                "role": res.role,
                "content": res.content
            })



if __name__ == '__main__':
    dscc = DeepSeekChatCompletions()
    dscc.test()

# Round 1
# messages = [{"role": "user", "content": "中国的首都在哪里?"}]
# response = client.chat.completions.create(
#     model="deepseek-chat",
#     messages=messages
# )
#
# messages.append(response.choices[0].message)
# print(f"Messages Round 1: {messages}")
#
# # Round 2
# messages.append({"role": "user", "content": "都有哪些小吃?"})
# response = client.chat.completions.create(
#     model="deepseek-chat",
#     messages=messages
# )
#
# messages.append(response.choices[0].message)
# print(f"Messages Round 2: {messages}")
