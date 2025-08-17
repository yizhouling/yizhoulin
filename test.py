import requests

proxies = {
    "http": "http://127.0.0.1:7890",
    "https": "http://127.0.0.1:7890"
}

try:
    response = requests.get('https://www.google.com', proxies=proxies)
    print('代理连接成功:', response.status_code)
except requests.exceptions.RequestException as e:
    print('代理连接失败:', e)