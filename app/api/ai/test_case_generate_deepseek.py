# -*- coding: utf-8 -*-
# @Author     : yangkang

import tkinter as tk
from tkinter import filedialog
import pandas as pd
import requests
import json
import re
import ast
import time  # 添加时间模块
import threading  # 添加线程模块

'''
一、初始化工具窗口
二、上传文件，生成用例
1、上传文件
2、调AI接口，完善用例
3、处理返回数据，存入Excel
'''


class TestCaseGenerate:
    def __init__(self, master):
        # dify 地址、api key
        self.url = 'https://api.deepseek.com/chat/completions'
        self.api_key = 'sk-24eca7ad81234a9b89499a4c15a06741'

        self.master = master
        master.title("AI生成测试用例工具")
        master.geometry("400x280")  # 增加高度以适应新组件

        # 文件选择区域
        self.file_frame = tk.LabelFrame(master, text="选择Excel文件", padx=10, pady=10)
        self.file_frame.pack(padx=20, pady=10, fill="x")

        self.file_path = tk.StringVar()
        self.file_entry = tk.Entry(self.file_frame, textvariable=self.file_path, width=40)
        self.file_entry.pack(side="left", padx=(0, 10))

        self.browse_btn = tk.Button(
            self.file_frame,
            text="浏览...",
            command=self.select_file
        )
        self.browse_btn.pack(side="right")

        # 计时器区域
        self.timer_frame = tk.LabelFrame(master, text="处理时间", padx=10, pady=10)
        self.timer_frame.pack(padx=20, pady=5, fill="x")

        self.timer_var = tk.StringVar(value="00分00秒")
        self.timer_label = tk.Label(
            self.timer_frame,
            textvariable=self.timer_var,
            font=("Arial", 12, "bold"),
            fg="blue"
        )
        self.timer_label.pack()

        # 提交按钮
        self.submit_btn = tk.Button(
            master,
            text="生成测试用例",
            command=self.generate_cases,
            height=2,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 10, "bold")
        )
        self.submit_btn.pack(pady=10)

        # 状态标签
        self.status_label = tk.Label(master, text="", fg="blue")
        self.status_label.pack()

        # 计时控制变量
        self.timer_running = False
        self.start_time = 0

    def select_file(self):
        """打开文件选择对话框"""
        file_path = filedialog.askopenfilename(
            title="选择Excel文件",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")]
        )
        if file_path:
            self.file_path.set(file_path)

    def start_timer(self):
        """启动计时器"""
        self.timer_running = True
        self.start_time = time.time()
        self.update_timer()

    def stop_timer(self):
        """停止计时器"""
        self.timer_running = False

    def update_timer(self):
        """更新计时器显示"""
        if self.timer_running:
            elapsed = time.time() - self.start_time
            minutes = int(elapsed // 60)
            seconds = int(elapsed % 60)
            self.timer_var.set(f"{minutes:02d}分{seconds:02d}秒")
            # 每100毫秒更新一次
            self.master.after(100, self.update_timer)

    def generate_cases(self):
        """处理文件生成测试用例"""
        if not self.file_path.get():
            self.status_label.config(text="请先选择文件!", fg="red")
            return
        self.status_label.config(text="处理中，请稍候...", fg="blue")
        self.start_timer()  # 开始计时
        self.master.update()  # 立即更新UI
        # 使用线程避免阻塞UI
        threading.Thread(target=self.run_generation, daemon=True).start()

    def run_generation(self):
        """实际执行生成任务的线程方法"""
        try:
            # 传递选择的文件路径
            # self.test(file_path=self.file_path.get())
            msg = self.test_demo(file_path=self.file_path.get())
            # 在主线程更新UI
            self.master.after(0, lambda: [
                self.status_label.config(text=f"生成成功!{msg}", fg="green"),
                self.stop_timer()  # 停止计时
            ])
        except Exception as e:
            self.master.after(0, lambda: [
                self.status_label.config(text=f"处理失败: {str(e)}", fg="red"),
                self.stop_timer()  # 停止计时
            ])

    def deepseek_inference(self,api_key, prompt, file_path=None, model="deepseek-reasoner"):
        """
        DeepSeek推理模型接口调用

        参数:
        api_key: DeepSeek API密钥
        prompt: 用户输入的提示词
        file_path: 可选，要上传的文件路径
        model: 模型名称，默认为推理模型
        """
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        # 构建请求数据
        data = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False  # 非流式输出
        }
        try:
            # 如果有文件上传
            if file_path:
                # 判断文件类型并采用相应的处理方式
                if file_path.endswith(('.xlsx', '.xls')):
                    # 处理Excel文件
                    try:
                        # 读取Excel文件内容
                        df = pd.read_excel(file_path, engine='openpyxl')
                        # 将DataFrame转换为文本描述
                        file_description = f"Excel文件内容摘要:\n行数: {len(df)}\n列数: {len(df.columns)}\n列名: {list(df.columns)}"
                        # 如果数据量不大，也可以包含部分实际数据
                        if len(df) <= 10:  # 数据较少时包含实际内容
                            file_description += f"\n数据预览:\n{df.head().to_string()}"

                        data["messages"][0]["content"] = f"{prompt}\n\n{file_description}"
                    except Exception as e:
                        print(f"读取Excel文件失败: {str(e)}")
                        # 即使文件读取失败也继续处理
                        data["messages"][0]["content"] = f"{prompt}\n\n(文件读取失败: {str(e)})"
                else:
                    # 处理文本文件
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            file_content = f.read()
                        data["messages"][0]["content"] = f"{prompt}\n\n文件内容:\n{file_content[:2000]}"  # 限制长度
                    except UnicodeDecodeError:
                        # 如果UTF-8失败，尝试其他编码
                        try:
                            with open(file_path, 'r', encoding='gbk') as f:
                                file_content = f.read()
                            data["messages"][0]["content"] = f"{prompt}\n\n文件内容:\n{file_content[:2000]}"
                        except Exception as e:
                            print(f"读取文本文件失败: {str(e)}")
                            data["messages"][0]["content"] = f"{prompt}\n\n(文件读取失败)"
                    except Exception as e:
                        print(f"读取文件失败: {str(e)}")
                        data["messages"][0]["content"] = f"{prompt}\n\n(文件读取失败: {str(e)})"

                # 发送普通JSON请求
                response = requests.post(
                    "https://api.deepseek.com/v1/chat/completions",
                    headers=headers,
                    json=data
                )
            else:
                # 发送普通请求
                response = requests.post(
                    "https://api.deepseek.com/v1/chat/completions",
                    headers=headers,
                    json=data
                )
            # 检查响应状态
            if response.status_code == 200:
                result = response.json()
                # 直接返回模型输出的内容
                return result["choices"][0]["message"]["content"]
            else:
                return f"请求失败，状态码: {response.status_code}, 错误信息: {response.text}"
        except Exception as e:
            return f"发生错误: {str(e)}"

    def test_demo(self, file_path=None):
        # 替换为你的API密钥
        API_KEY = self.api_key
        # 用户提示
        user_prompt = '''
        你是一名资深测试架构师，专注于通过需求逆向推导与系统正向验证实现全链路质量保障。具备ISTQB认证专家级测试分析能力，精通等价类划分、边界值分析、场景法等测试设计方法。
请根据Excel表中的用例内容，完善“用例详情、P、类型、项目、模块、创建者”列字段内容，其他空白字段不用关注，默认为空字符串。
其他要求：
1、P（优先级）：P0用例占比20%~30%；
2、用例详情：包括前置条件、测试步骤、预期结果，生成的具体内容用```内容```包起来，具体格式参考第一条用例的格式;
输出格式示例如下：
data = [
    {
        "功能关联": "",
        "用例名称": "",
        "用例详情": "前置条件
```
内容
```
测试步骤
```
内容
```
预期结果
```
内容
```",
        "P": "",
        "状态": "",
        "类型": "",
        "兼容版本": "",
        "测试团队": "",
        "项目": "",
        "模块": "",
        "模块名称": "",
        "项目名称": "",
        "创建者": "",
        "迭代用例": ""
    }]

只输出data数据，其他的都不要输出（包括思考过程）
        '''
        # 可选：文件路径
        if not file_path:
            file_path = r"D:\work\0-星罗风控\Sprint-00041-电子围栏\星罗风控-电子围栏-测试用例.xlsx"  # 替换为你的文件路径
        # 调用API
        result = self.deepseek_inference(
            api_key=API_KEY,
            prompt=user_prompt,
            file_path=file_path  # 如果不需要上传文件，设为None
        )
        # 直接输出结果
        print(result)
        # 使用正则表达式匹配完整的data列表
        pattern = r"data\s*=\s*\[(.+?)\]"
        match = re.search(pattern, result, re.DOTALL)
        if match:
            data_str = "[" + match.group(1) + "]"
            # 安全地将字符串转换为Python对象
            try:
                # 使用 ast.literal_eval 安全转换字符串为列表
                data = ast.literal_eval(data_str)
                print("3、AI生成用例的数据data提取成功")
            except:
                print("提取失败：无效的数据格式")
                data = []
        else:
            print("未找到data列表")
            data = []

        # 3、数据处理：将data列表中的每一组数据转换为dataFrame，保存到Excel文件中
        # 将data列表转换为DataFrame
        df = pd.DataFrame(data)
        try:
            # 读取原Excel文件
            with pd.ExcelFile(file_path, engine='openpyxl') as xls:
                # 获取所有sheet名
                sheet_names = xls.sheet_names

            # 创建新sheet名（避免重复）
            new_sheet_name = "AI生成用例"
            counter = 1
            while new_sheet_name in sheet_names:
                new_sheet_name = f"AI生成用例_{counter}"
                counter += 1
            # 追加到原文件的新sheet页
            with pd.ExcelWriter(file_path, engine='openpyxl', mode='a') as writer:
                df.to_excel(writer, sheet_name=new_sheet_name, index=False)
            print(f"4、测试用例已保存到：{file_path} 的 {new_sheet_name} 页签")
            msg = f"测试用例已保存到：\n{file_path} 的 {new_sheet_name} 页签"
            return msg
        except Exception as e:
            print(f"处理数据异常: {str(e)}")
            msg = f"处理数据异常: {str(e)}"
            return msg

if __name__ == "__main__":
    root = tk.Tk()
    app = TestCaseGenerate(root)
    root.mainloop()
    # app.test_demo()