import requests
import json
# from langchain_experimental.tools import PythonREPLTool

from datetime import datetime
from langchain_core.utils.function_calling import convert_to_openai_tool
from langchain_core.output_parsers import JsonOutputParser
from dashscope import Generation
import dashscope
# from langchain.tools.render import render_text_description
from operator import itemgetter
from langchain_core.tools import tool
import pandas as pd
# from bs4 import BeautifulSoup

dashscope.api_key = "sk-fca16f6247ac4af58ced2bbd072bebd3"


class react_tongyi():

    def __init__(self, tool_list):
        self.tool_list = tool_list
        self.tools = [convert_to_openai_tool(i) for i in tool_list]
        self.tool_name = [i["function"]["name"] for i in self.tools]
        self.parser = JsonOutputParser()

    def prompt_ty(self, query):
        system_prompt_t = f"""
###角色定义###
你是一个帮助用户规划行程的智能旅行助手，你需要按照调用规则来调用工具回答用户的问题。

###调用规则###
你需要通过多轮调用来从工具列表中调用正确的工具回答用户的问题。
在下一轮对话中用户将会返给你工具调用结果，你需要根据用户返回的工具调用结果来判断是否解决了用户问题：
1、若没有解决用户问题，你需要继续调用正确的工具调用（包括思考过程、工具名称、工具输入）来解决用户问题，不要输出无关内容；
2、若解决了用户问题，你只需要输出答案。
参考示例仅作输入输出格式参考，不能使用示例中的数据。

###工具列表###
工具名称：fetchAdcode； 工具介绍：根据城市名称获取城市地址码；工具输入：输入城市名称
工具名称：fetchWeather；工具介绍：根据城市地址码查询某个城市的天气情况，包括温度，天气，湿度，风向等；工具输入：输入城市地址码。
工具名称：get_date_selfmaketool；工具介绍：获取今天的日期；工具输入：不需要输入任何文本。

###参考示例###
##第一轮调用##
##示例输入##
用户问题：我后天要去成都，天气这么样？
##示例输出##
思考过程：先查今天的日期。
工具名称：get_date_selfmaketool
工具输入：

##第二轮调用##
##示例输入##
工具调用结果：
今天的日期：2025-04-04
##示例输出###
思考过程：继续查成都的地址码。
工具名称：fetchAdcode
工具输入：成都

##第三轮调用##
##示例输入##
工具调用结果：
成都的地址码：510100
##示例模型输出##
思考过程：再根据地址码查询后天2025-04-06成都的天气。
工具名称：fetchWeather
工具输入：510100

## 示例模型输出
答案：成都，2025-04-06，10-18°C，偶有降雨


###输入###
用户问题：{query}

###输出###"""
        prompt = [{"role": "system", "content": "You are a helpful assistant."}]
        prompt.append({"role": "user", "content": system_prompt_t})

        return prompt

    def get_response_t(self, messages):
        response = Generation.call(
            model='qwen-plus',
            messages=messages,
            result_format='message',
        )
        return response

    def parser_content(self, out_content):
        if '##' in out_content:
            out_content = out_content.split('##')[0].strip()
        print(out_content)
        name = out_content.split("工具名称：")[1].split("工具输入：")[0].strip()
        parse_str = out_content.split("工具输入：")[1].strip()
        print(name)
        print(parse_str)
        if name == "get_date_selfmaketool":
            return {"name": name, "arguments": ""}
        else:
            return {"name": name, "arguments": parse_str}

    def tool_chain(self, model_output):
        tool_map = {tool.name: tool for tool in self.tool_list}
        chosen_tool = tool_map[model_output["name"]]
        return itemgetter("arguments") | chosen_tool

    def invoke(self, input_p):
        print("当前query：" + input_p)
        prompt = self.prompt_ty(input_p)
        # print(prompt)
        for i in range(0, 5):
            print("epoch" + str(i))
            res = self.get_response_t(prompt)
            res_content = res.output.choices[0].message["content"]
            # print(res_content)
            if "答案" not in res_content:
                tool_args = self.parser_content(res_content)
                tool_out = self.tool_chain(tool_args)            # 创建调用链
                tool_answer = str(tool_out.invoke(tool_args))    # 执行调用
                print(tool_answer)
                prompt.append({"role": "assistant", "content": res_content})
                prompt.append({"role": "user", "content": "工具调用结果：\n" + tool_answer})
            else:
                prompt.append({"role": "assistant", "content": res_content.split("答案：")[1]})
                break
        return (prompt[-1]["content"])


@tool
def get_date_selfmaketool(input) -> str:
    "获取现在的日期"
    real_date = datetime.now().date().strftime('%Y-%m-%d')
    return f'今天的日期：{real_date}'

@tool
def fetchWeather(adcode):
    """查询最近几日的天气情况，包括温度，天气，湿度，风向等"""
    print(adcode)
    weather_api_key = "0c1cdccb7acfaf18889c06105395cf86"
    url = f"https://restapi.amap.com/v3/weather/weatherInfo?city={adcode}&key={weather_api_key}&extensions=all"
    # 发送 GET 请求
    response = requests.get(url)
    response_json = response.json()
    return response_json

@tool
def fetchAdcode(location):
    """根据城市名称获取城市地址码"""
    Adcode_dict = {"成都": "510100", "上海": "310000", "北京": "110000", "广州": "510000", "深圳": "440000"}
    Adcode = Adcode_dict[location]
    return f'{location}的Adcode是：{Adcode}'

if __name__ == "__main__":
    context = []
    tool_list = [get_date_selfmaketool, fetchWeather, fetchAdcode]
    assistant = react_tongyi(tool_list)
    print(assistant.tools)
    print(assistant.tool_name)
    first_str = "我后天想去成都玩，成都的天气怎么样"
    res1 = assistant.invoke(first_str)
    context.append("用户提问：" + first_str)
    context.append("模型回复：" + res1)
    print(res1)

