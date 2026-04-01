import pymongo
import json
import os
from dotenv import load_dotenv

# Force load from .env
load_dotenv()

MONGO_URI = os.environ.get('MONGO_URI')
if not MONGO_URI:
    MONGO_URI = "mongodb+srv://geetha_gold:Ashish24$@cluster0.tqbepr7.mongodb.net/geetha_gold?appName=Cluster0"

print("Connecting to MongoDB Atlas...")
client = pymongo.MongoClient(MONGO_URI)
db = client['geetha_gold']

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
files_to_sync = ['rates.json', 'products.json', 'users.json']

for filename in files_to_sync:
    collection_name = filename.split('.')[0]
    path = os.path.join(DATA_DIR, filename)
    if os.path.exists(path):
        print(f"Syncing {filename} to Atlas '{collection_name}' collection...")
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            db[collection_name].update_one({'_id': 'data'}, {'$set': {'content': data}}, upsert=True)
            print(f"✅ Successfully pushed {len(str(data))} bytes to {collection_name}")
    else:
        print(f"❌ Could not find local file {filename}")

print("----------\n🚀 ALL LOCAL JSON FILES SUCCESSFULLY PUSHED TO MONGODB ATLAS!\n----------")
