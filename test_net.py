import socket, os
print("DNS 解析 google.com →", socket.gethostbyname("google.com"))
print("代理变量 http_proxy →", os.getenv("http_proxy"))
print("代理变量 https_proxy→", os.getenv("https_proxy"))
print("Python 直连 Binance →", socket.gethostbyname("api.binance.com"))