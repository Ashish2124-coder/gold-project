import requests
import json

headers = {'User-Agent': 'Mozilla/5.0'}
r = requests.get("https://query1.finance.yahoo.com/v7/finance/quote?symbols=GC=F,SI=F,INR=X", headers=headers)
print(json.dumps(r.json(), indent=2))
