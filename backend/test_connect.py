import requests
import json

url = "http://127.0.0.1:8000/tools/gmail/connect"
payload = {"user_id": "dummy_user_123"}
headers = {"Content-Type": "application/json"}

try:
    response = requests.post(url, json=payload)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
