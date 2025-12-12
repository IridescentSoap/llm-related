'''
   -- coding: utf-8 --
   Time : 2025-12-12 13:30
   Author : yLin
'''
import requests
api_key = "0c1cdccb7acfaf18889c06105395cf86"
city_num = "510100"
url = f"https://restapi.amap.com/v3/weather/weatherInfo?city={city_num}&key={api_key}&extensions=all"
response = requests.get(url)
print(response.json()['forecasts'])