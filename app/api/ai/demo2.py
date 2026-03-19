from openai import OpenAI
client = OpenAI(api_key="sk-24eca7ad81234a9b89499a4c15a06741", base_url="https://api.deepseek.com")

# Round 1
question1 = "中国的首都在哪里?"
messages = [{"role": "user", "content": question1}]
response = client.chat.completions.create(
    model="ai-reasoner",
    messages=messages,
    stream=True
)

reasoning_content = ""
content = ""

for chunk in response:
    print(chunk)
    if chunk.choices[0].delta.reasoning_content:
        reasoning_content += chunk.choices[0].delta.reasoning_content
        print(reasoning_content)
    else:
        content += chunk.choices[0].delta.content
        print(content)
print(reasoning_content)
print(content)

# Round 2
question2 = "都有哪些风俗?"
messages.append({"role": "assistant", "content": content})
messages.append({'role': 'user', 'content': question2})
response = client.chat.completions.create(
    model="ai-reasoner",
    messages=messages,
    stream=True
)

reasoning_content2 = ""
content2 = ""

for chunk in response:
    if chunk.choices[0].delta.reasoning_content2:
        reasoning_content2 += chunk.choices[0].delta.reasoning_content2
    else:
        content2 += chunk.choices[0].delta.content2
print(reasoning_content2)
print(content2)