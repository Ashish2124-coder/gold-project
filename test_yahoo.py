import requests
headers = {'User-Agent': 'Mozilla/5.0'}
r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/GC=F", headers=headers, timeout=10)
meta = r.json()['chart']['result'][0]['meta']
print("Gold:")
print("Price", meta.get('regularMarketPrice'))
print("PrevClose", meta.get('chartPreviousClose'))
print("PrevClose2", meta.get('previousClose'))
print("RegMarketPrev", meta.get('regularMarketPreviousClose'))

r2 = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/SI=F", headers=headers, timeout=10)
meta2 = r2.json()['chart']['result'][0]['meta']
print("\nSilver:")
print("Price", meta2.get('regularMarketPrice'))
print("PrevClose", meta2.get('chartPreviousClose'))

r3 = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/INR=X", headers=headers, timeout=10)
meta3 = r3.json()['chart']['result'][0]['meta']
print("\nINR:")
print("Price", meta3.get('regularMarketPrice'))
print("PrevClose", meta3.get('chartPreviousClose'))

