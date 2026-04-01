import pymongo
import sys

MONGO_URI = "mongodb+srv://geetha_gold:Ashish24$@cluster0.tqbepr7.mongodb.net/geetha_gold?appName=Cluster0"

try:
    print(f"Attempting to connect to MongoDB Atlas...")
    client = pymongo.MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    # The ismaster command is cheap and does not require auth.
    client.admin.command('ping')
    print("SUCCESS: Connected to MongoDB Atlas successfully!")
    print(client.server_info())
    sys.exit(0)
except Exception as e:
    print(f"FAILED: Connection to MongoDB failed.\nError details: {e}")
    sys.exit(1)
