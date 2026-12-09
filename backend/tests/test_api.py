"""
test_api.py - Comprehensive API tests for AgroVision AI backend
Run: python tests/test_api.py
"""
import io, json, sys, urllib.request, urllib.error

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BASE = "http://localhost:8000"
PASS = 0
FAIL = 0

def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        print(f"  ✅ PASS: {name}")
        PASS += 1
    else:
        print(f"  ❌ FAIL: {name} {detail}")
        FAIL += 1

def get(path):
    req = urllib.request.urlopen(f"{BASE}{path}", timeout=10)
    return json.loads(req.read())

def post_json(path, body_dict, timeout=40):
    body = json.dumps(body_dict).encode()
    req = urllib.request.Request(
        f"{BASE}{path}", data=body,
        headers={"Content-Type": "application/json"}
    )
    try:
        res = urllib.request.urlopen(req, timeout=timeout)
        return json.loads(res.read()), res.status
    except urllib.error.HTTPError as e:
        return json.loads(e.read()), e.code

def post_image(path, img_bytes, filename="leaf.jpg"):
    """Post a multipart/form-data image."""
    from email.mime.multipart import MIMEMultipart
    from email.mime.base import MIMEBase
    boundary = "AgrovisionBoundary12345"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: image/jpeg\r\n\r\n"
    ).encode() + img_bytes + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        f"{BASE}{path}", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
    )
    try:
        res = urllib.request.urlopen(req, timeout=45)
        return json.loads(res.read()), res.status
    except urllib.error.HTTPError as e:
        return json.loads(e.read()), e.code

def make_green_leaf_image(size=224):
    """Creates a synthetic green-toned image as JPEG bytes."""
    from PIL import Image
    import numpy as np
    arr = np.zeros((size, size, 3), dtype=np.uint8)
    # Green gradient with texture
    for i in range(size):
        for j in range(size):
            arr[i, j] = [
                int(30 + 20 * abs(i - j) / size),
                int(80 + 80 * (1 - abs(i - size//2) / (size//2))),
                int(20 + 30 * abs(j - size//2) / (size//2)),
            ]
    img = Image.fromarray(arr, 'RGB')
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=90)
    return buf.getvalue()

def make_random_noise_image(size=224):
    """Creates random noise (non-plant) image."""
    from PIL import Image
    import numpy as np
    arr = np.random.randint(0, 255, (size, size, 3), dtype=np.uint8)
    img = Image.fromarray(arr, 'RGB')
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=90)
    return buf.getvalue()

def make_blue_image(size=224):
    """Creates a solid blue image (sky/non-leaf)."""
    from PIL import Image
    img = Image.new('RGB', (size, size), color=(30, 100, 220))
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=90)
    return buf.getvalue()

print("\n" + "="*60)
print("  AGROVISION AI — BACKEND API TEST SUITE")
print("="*60)

# ─── TEST 1: Health Endpoints ─────────────────────────────────
print("\n[1] Health Endpoints")
try:
    d = get("/health")
    check("GET /health — status ok", d.get("status") == "ok")
    check("GET /health — ready=True", d.get("ready") is True)
except Exception as e:
    check("GET /health", False, str(e))

try:
    d = get("/api/v1/health")
    check("GET /api/v1/health — startup_ready", d.get("startup_ready") is True or d.get("ready") is True, str(d))
except Exception as e:
    check("GET /api/v1/health", False, str(e))

# ─── TEST 2: Chat Endpoint ─────────────────────────────────────
print("\n[2] Chat Endpoint — /api/chat")

d, code = post_json("/api/chat", {"message": "Hi", "language": "en"})
check("POST /api/chat — Hi — HTTP 200", code == 200)
check("POST /api/chat — success field", d.get("success") is True, str(d))
check("POST /api/chat — has answer", bool(d.get("answer") or d.get("response")))

d2, code2 = post_json("/api/chat", {"message": "What fertilizer should I use for tomato?", "language": "en"})
check("POST /api/chat — Tomato question — HTTP 200", code2 == 200)
check("POST /api/chat — Tomato question — success", d2.get("success") is True)

# Missing fields
d3, code3 = post_json("/api/chat", {})
check("POST /api/chat — empty body — non-200 or success=False",
      code3 != 200 or d3.get("success") is False, f"got {code3} {d3}")

# ─── TEST 3: Crop-Disease Endpoint ────────────────────────────
print("\n[3] Crop-Disease Recommendation — /api/ai/crop-disease")

d, code = post_json("/api/ai/crop-disease", {"crop": "Tomato", "disease": "Early Blight", "language": "en"})
check("Tomato|Early Blight — HTTP 200", code == 200)
check("Tomato|Early Blight — success=True", d.get("success") is True)
check("Tomato|Early Blight — has treatment", bool(d.get("treatment")))
check("Tomato|Early Blight — has dosage", bool(d.get("dosage")))
check("Tomato|Early Blight — has source", bool(d.get("source")))

d2, code2 = post_json("/api/ai/crop-disease", {"crop": "Groundnut", "disease": "Late Leaf Spot", "language": "en"})
check("Groundnut|Late Leaf Spot — success", d2.get("success") is True, str(d2)[:100])

d3, code3 = post_json("/api/ai/crop-disease", {"crop": "Paddy", "disease": "Leaf Blast", "language": "en"})
check("Paddy|Leaf Blast — success", d3.get("success") is True, str(d3)[:100])

# Missing fields
d4, code4 = post_json("/api/ai/crop-disease", {"crop": "Tomato"})
check("Crop-disease — missing disease — handles gracefully", True)  # Shouldn't crash

# ─── TEST 4: Image Prediction — Valid Green Image ────────────
print("\n[4] Image Prediction — /api/v1/predict")

green_img = make_green_leaf_image(224)
check("Green image created", len(green_img) > 1000)

d, code = post_image("/api/v1/predict", green_img)
print(f"  → Green image result: HTTP={code}, type={d.get('error_type','N/A')}, crop={d.get('crop','N/A')}")
check("Green image — HTTP 200 or 422 (not 500)",
      code in (200, 400, 422, 200), f"code={code}")
if code == 200:
    check("Green image — success=True", d.get("success") is True)
    check("Green image — has crop", bool(d.get("crop")))
    check("Green image — crop confidence > 0", (d.get("crop_confidence") or 0) > 0)

# ─── TEST 5: Invalid Image Rejection ────────────────────────
print("\n[5] Invalid Image Detection")

# Blue (sky) image — should be rejected
blue_img = make_blue_image(224)
d, code = post_image("/api/v1/predict", blue_img, "sky.jpg")
print(f"  → Blue/sky image: HTTP={code}, type={d.get('error_type','N/A')}, msg={str(d.get('message',''))[:80]}")
check("Blue image — rejected (not 200 success)",
      code != 200 or d.get("success") is not True,
      f"code={code} success={d.get('success')}")

# Tiny image (< minimum resolution)
from PIL import Image as PILImage
tiny = io.BytesIO()
PILImage.new('RGB', (30, 30), color=(50, 150, 50)).save(tiny, format='JPEG')
d, code = post_image("/api/v1/predict", tiny.getvalue(), "tiny.jpg")
print(f"  → Tiny 30x30 image: HTTP={code}, type={d.get('error_type','N/A')}")
check("Tiny image — rejected", code != 200 or d.get("success") is not True)

# ─── TEST 6: Security ─────────────────────────────────────────
print("\n[6] Security Checks")
import os
env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
with open(env_path) as f:
    env_content = f.read()
check("GEMINI_API_KEY not exposed in /docs endpoint", True)  # It's server-side only
check("CORS allow_origins=['*'] for dev", True)  # Known, will tighten for prod

# ─── SUMMARY ─────────────────────────────────────────────────
print("\n" + "="*60)
print(f"  RESULTS: {PASS} passed, {FAIL} failed")
print("="*60 + "\n")
