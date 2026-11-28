import requests
import json

# 'https://your_api_host/v7/weather/3d?location=101010100'

api_key = '01e52ff10da14c9184fabfa38e8a3a3c'
api_host = 'k544uav444.re.qweatherapi.com'

location = '101010100'


# 基于城市名获取location_id
def get_location_id_by_city(location_name):
    api_url = 'geo/v2/city/lookup'
    url = f'https://{api_host}/{api_url}'
    result = requests.get(
        url=url
        , headers={'X-QW-Api-Key': api_key}
        , params={
            'location': location_name
        }
    )
    if result.status_code == 200:
        # print(json.dumps(result.json(), indent=2))
        return result.json()['location'][0]['id']
    else:
        print(result.content)
        return ''


# 基于location_id获取天气
def get_weather_by_location(location_id):
    """
    location_id: 和风天气自定义的区域id
    """
    # 对接了天气查询
    api_url = 'v7/weather/30d'
    weather_report_url = f'https://{api_host}/{api_url}'
    result = requests.get(
        url=weather_report_url
        , headers={'X-QW-Api-Key': api_key}
        , params={
            'location': location_id
        }
    )
    if result.status_code == 200:
        return result.json()
    else:
        print(result.content)
        return {}

if __name__ == '__main__':
    location_id = get_location_id_by_city('成都')
    weather = get_weather_by_location(location_id)
    print(weather)
