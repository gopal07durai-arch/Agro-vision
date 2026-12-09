"""
Tests the AI Chatbot multilingual backend API with representative prompts
across multiple scheduled Indian languages.
"""

import sys
import json
import urllib.request

sys.stdout.reconfigure(encoding='utf-8')

TEST_CASES = [
    {
        "lang": "hi",
        "name": "Hindi",
        "message": "टमाटर में अगेती झुलसा रोग के लिए कौन सा उर्वरक और उपचार सबसे अच्छा है?"
    },
    {
        "lang": "ta",
        "name": "Tamil",
        "message": "தக்காளியில் ஆரம்பகால கருகல் நோயைக் கட்டுப்படுத்த எந்த உரம் சிறந்தது?"
    },
    {
        "lang": "te",
        "name": "Telugu",
        "message": "టమాటా ముందస్తు తెగులు నివారణకు ఏ ఎరువు మరియు చికిత్స మంచిది?"
    },
    {
        "lang": "bn",
        "name": "Bengali",
        "message": "টমেটোর আর্লি ব্লাইট রোগের জন্য কোন সার এবং চিকিৎসা সবচেয়ে ভালো?"
    },
    {
        "lang": "ur",
        "name": "Urdu",
        "message": "ٹماٹر کے ارلی بلائٹ کے لیے کون سی کھاد اور علاج سب سے بہتر ہے؟"
    },
    {
        "lang": "mr",
        "name": "Marathi",
        "message": "टोमॅटोच्या अर्ली ब्लाइट रोगासाठी कोणते खत आणि उपाय सर्वोत्तम आहेत?"
    }
]

def test_language(case):
    url = "http://localhost:8000/api/chat"
    payload = {
        "message": case["message"],
        "language": case["lang"],
        "crop_context": "Tomato",
        "disease_context": "Tomato Early Blight",
        "history": []
    }
    
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            reply = data.get("reply", "")
            print(f"[{case['name']} ({case['lang']})]: Success ({len(reply)} chars)")
            print(f"Snippet: {reply[:120]}...\n")
            return True
    except Exception as e:
        print(f"[{case['name']} ({case['lang']})]: Failed -> {e}\n")
        return False

def main():
    print("Testing Backend AI Chatbot Multilingual Support...\n")
    all_ok = True
    for case in TEST_CASES:
        ok = test_language(case)
        if not ok:
            all_ok = False
            
    if all_ok:
        print("All multilingual chat tests passed successfully!")
    else:
        print("Some chat tests failed.")

if __name__ == '__main__':
    main()
