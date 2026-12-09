"""Test script for prediction API."""
import urllib.request
import json

with open('../test_leaf.jpg', 'rb') as f:
    image_data = f.read()

boundary = b'----TestBoundary7329'
body = b'--' + boundary + b'\r\n'
body += b'Content-Disposition: form-data; name="file"; filename="leaf.jpg"\r\n'
body += b'Content-Type: image/jpeg\r\n\r\n'
body += image_data
body += b'\r\n--' + boundary + b'--\r\n'

req = urllib.request.Request(
    'http://localhost:8000/api/v1/predict',
    data=body,
    headers={'Content-Type': f'multipart/form-data; boundary=----TestBoundary7329'}
)
try:
    res = urllib.request.urlopen(req, timeout=45)
    response = json.loads(res.read().decode())
    print('Predict success:', response.get('success'))
    print('Crop:', response.get('crop'))
    print('Disease:', response.get('disease'))
    print('Crop confidence:', response.get('crop_confidence'))
    print('Disease confidence:', response.get('disease_confidence'))
    print('Error type:', response.get('error_type'))
    print('Message:', response.get('message'))
except urllib.error.HTTPError as e:
    body = json.loads(e.read().decode())
    print('HTTP Error:', e.code)
    print('Response:', json.dumps(body, indent=2))
except Exception as e:
    print('Error:', e)
