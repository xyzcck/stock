import requests
import json
from app.config.db_conf import DEEPSEEK_API_KEY, DEEPSEEK_URL
from app.common.logger import logger
from openai import OpenAI
class DeepSeekChat:
    def __init__(self):
        self.headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Authorization': f'Bearer {DEEPSEEK_API_KEY}'
        }

    def deepSeekChatByQuestionFull(self, question):
        payload = json.dumps({
            "messages": [
                {
                    "content": question,
                    "role": "system"
                },
                {
                    "content": "Hi",
                    "role": "user"
                }
            ],
            "model": "deepseek-chat",
            "frequency_penalty": 0,
            "max_tokens": 2048,
            "presence_penalty": 0,
            "response_format": {
                "type": "text"
            },
            "stop": None,
            "stream": False,  # 关闭流式输出
            "temperature": 1,
            "top_p": 1,
        })
        error_message = None
        try:
            # 关闭stream参数并直接获取完整响应
            response = requests.post(DEEPSEEK_URL, headers=self.headers, data=payload, timeout=60)
            response.raise_for_status()  # 自动抛出HTTP错误

            # 直接解析完整响应
            data = response.json()
            if data.get('choices'):
                content = data['choices'][0]['message']['content']
                content.encode('gbk', errors='ignore').decode('gbk')
                return content, None
            else:
                return None, "API响应格式异常"

        except requests.exceptions.Timeout:
            error_message = "请求超时，请稍后再试。"
        except requests.exceptions.RequestException as e:
            error_message = f"请求发生错误: {e}"
        except json.JSONDecodeError:
            error_message = "响应解析失败"
        return None, error_message

    def deepSeekChatByQuestion(self, question):
        payload = json.dumps({
            "messages": [
                {
                    "content": question,
                    "role": "system"
                },
                {
                    "content": "Hi",
                    "role": "user"
                }
            ],
            "model": "deepseek-chat",
            "frequency_penalty": 0,
            "max_tokens": 2048,
            "presence_penalty": 0,
            "response_format": {
                "type": "text"
            },
            "stop": None,
            "stream": True,  # 修改为流式输出
            "stream_options": None,
            "temperature": 1,
            "top_p": 1,
            "tools": None,
            "tool_choice": "none",
            "logprobs": False,
            "top_logprobs": None
        })
        response_content = ""
        error_message = None
        try:
            response = requests.request("POST", DEEPSEEK_URL, headers=self.headers, data=payload, stream=True,
                                        timeout=60)  # 设置超时时间为60秒
            # #在请求中添加 verify=False 参数来禁用SSL验证（注意这会降低安全性）
            # response = requests.request("POST", DEEPSEEK_URL, headers=self.headers, data=payload, stream=True,
            #                             timeout=60, verify=False)  # 设置超时时间为60秒
            for line in response.iter_lines(decode_unicode=True):
                if line:
                    if line.startswith('data:'):
                        line = line[5:].strip()  # 移除 'data:' 前缀并去除前后空格
                        if line == '[DONE]':
                            break  # 结束流式响应
                        try:
                            data = json.loads(line)
                            if 'choices' in data and len(data['choices']) > 0 and 'delta' in data['choices'][0] and 'content' in data['choices'][0]['delta']:
                                response_content += data['choices'][0]['delta']['content']
                        except json.JSONDecodeError:
                            error_message = f"Failed to decode JSON: {line}"
                            break
        except requests.exceptions.Timeout:
            error_message = "请求超时，请稍后再试。"
        except requests.exceptions.RequestException as e:
            error_message = f"请求发生错误: {e}"
        return response_content, error_message

    def process_message(self, message):
        response_content, error_message = self.deepSeekChatByQuestion(message)
        if error_message:
            return None, error_message
        return response_content, None

    def deepSeekChatR1(self,question):
        payload = json.dumps({
            "messages": [
                {
                    "content": question,
                    "role": "system"
                },
                {
                    "content": "Hi",
                    "role": "user"
                }
            ],
            "model": "ai-reasoner",
            "frequency_penalty": 0,
            "max_tokens": 2048,
            "presence_penalty": 0,
            "response_format": {
                "type": "text"
            },
            "stop": None,
            "stream": True,  # 修改为流式输出
            "stream_options": None,
            "temperature": 1,
            "top_p": 1,
            "tools": None,
            "tool_choice": "none",
            "logprobs": False,
            "top_logprobs": None
        })
        response_content = ""
        error_message = None
        try:
            response = requests.request("POST", DEEPSEEK_URL, headers=self.headers, data=payload, stream=True,
                                        timeout=60)  # 设置超时时间为60秒

            for line in response.iter_lines(decode_unicode=True):
                if line:
                    if line.startswith('data:'):
                        line = line[5:].strip()  # 移除 'data:' 前缀并去除前后空格
                        if line == '[DONE]':
                            break  # 结束流式响应
                        try:
                            data = json.loads(line)
                            if 'choices' in data and len(data['choices']) > 0 and 'delta' in data['choices'][0]:
                                content = data['choices'][0]['delta'].get('content')
                                if content is not None:
                                    response_content += content
                        except json.JSONDecodeError:
                            error_message = f"Failed to decode JSON: {line}"
                            break
        except requests.exceptions.Timeout:
            error_message = "请求超时，请稍后再试。"
        except requests.exceptions.RequestException as e:
            error_message = f"请求发生错误: {e}"
        return response_content, error_message

    def deepSeekChatR1New(self,question):
        try:
            client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url="https://api.deepseek.com")
            messages = [{"role": "user", "content": question}]
            response = client.chat.completions.create(
                model="deepseek-reasoner",
                messages=messages
            )
            reasoning_content = response.choices[0].message.reasoning_content
            content = response.choices[0].message.content
            logger.info(f"deepSeekChatR1New:生成内容： {content}，思考过程：{reasoning_content}")
            return content, reasoning_content
        except Exception as e:
            logger.error(f"Error: {e}")
            return None


if __name__ == '__main__':
    dsc = DeepSeekChat()
    while True:
        question = input("请输入问题：")
        if question == "exit":
            break
        response_content, error_message = dsc.deepSeekChatR1(question)
        if error_message:
            print(f"错误: {error_message}")
        else:
            print(f"响应: {response_content}")
