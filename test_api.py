import requests

response = requests.get('http://localhost:8000/analyse-ue')
print(response.json())