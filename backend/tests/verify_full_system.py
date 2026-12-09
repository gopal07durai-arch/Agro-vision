"""
verify_full_system.py
---------------------
Comprehensive automated test suite for AgroVision AI:
Part A: Chatbot Tests (22 test scenarios)
Part B: ML Model & Two-Stage Pipeline Tests (All 10 crops + OOD/Non-leaf)
Part C: Recommendation & Localized Fertilizer Guidance
"""

import os
import sys
import json
import asyncio
import io
from pathlib import Path
from PIL import Image
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))

# Force UTF-8 stdout
if sys.platform == "win32":
    import codecs
    sys.stdout = codecs.getwriter("utf-8")(sys.stdout.buffer, "strict")
    sys.stderr = codecs.getwriter("utf-8")(sys.stderr.buffer, "strict")

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / ".env")

# ML components
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
import tensorflow as tf
from model.model_loader import load_model, predict
from model.leaf_validator import validate_image_for_prediction
from api.predict import RECOMMENDATION_DB
from api.chat import _handle_chat, ChatRequest, HistoryMessage, ScanContextModel

BASE_DL = Path(r"C:\Users\gopal\Downloads\Leaf Disease Prediction (DL)")

results = {
    "chatbot": {},
    "models": {},
    "validation": {},
    "recommendations": {},
    "summary": {"pass": 0, "fail": 0, "total": 0}
}

def log_test(category, name, passed, details=""):
    status = "PASS" if passed else "FAIL"
    results["summary"]["total"] += 1
    if passed:
        results["summary"]["pass"] += 1
    else:
        results["summary"]["fail"] += 1
    results[category][name] = {"status": status, "details": details}
    print(f"[{status}] {category} -> {name}: {details[:120]}")

# ══════════════════════════════════════════════════════════════════════════════
# PART A: CHATBOT COMPREHENSIVE TESTS
# ══════════════════════════════════════════════════════════════════════════════

async def query_chat_with_retry(req: ChatRequest, retries: int = 3):
    for i in range(retries):
        resp = await _handle_chat(req)
        data = json.loads(resp.body.decode())
        ans = data.get("answer", "")
        if "temporarily limited due to quota" in ans and i < retries - 1:
            print(f"  [Rate limit detected, waiting 15s before retry #{i+1}...]")
            await asyncio.sleep(15)
            continue
        return resp, data
    return resp, data

async def test_chatbot_suite():
    print("\n" + "="*70)
    print("PART A: CHATBOT AUTOMATION TEST SUITE (22 SCENARIOS)")
    print("="*70)

    # 1. "Hi"
    resp, data = await query_chat_with_retry(ChatRequest(message="Hi", language="en"))
    passed = resp.status_code == 200 and data.get("success") and any(w in data.get("answer", "").lower() for w in ["hello", "hi", "welcome", "agrovision"])
    log_test("chatbot", "1. Greeting 'Hi'", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 2. "Hello"
    resp, data = await query_chat_with_retry(ChatRequest(message="Hello", language="en"))
    passed = resp.status_code == 200 and data.get("success")
    log_test("chatbot", "2. Greeting 'Hello'", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 3. "Hlo"
    resp = await _handle_chat(ChatRequest(message="Hlo", language="en"))
    data = json.loads(resp.body.decode())
    passed = resp.status_code == 200 and data.get("success") and "ensure balanced nutrition" not in data.get("answer", "").lower()
    log_test("chatbot", "3. Informal Greeting 'Hlo'", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 4. "Bye"
    resp = await _handle_chat(ChatRequest(message="Bye", language="en"))
    data = json.loads(resp.body.decode())
    passed = resp.status_code == 200 and data.get("success") and any(w in data.get("answer", "").lower() for w in ["bye", "goodbye", "farewell", "take care"])
    log_test("chatbot", "4. Farewell 'Bye'", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 5. "Byee"
    resp = await _handle_chat(ChatRequest(message="Byee", language="en"))
    data = json.loads(resp.body.decode())
    passed = resp.status_code == 200 and data.get("success") and any(w in data.get("answer", "").lower() for w in ["bye", "goodbye", "farewell", "take care", "help"])
    log_test("chatbot", "5. Farewell 'Byee'", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 6. "I am Gopal"
    resp = await _handle_chat(ChatRequest(message="I am Gopal", language="en"))
    data = json.loads(resp.body.decode())
    passed = resp.status_code == 200 and data.get("success") and "gopal" in data.get("answer", "").lower()
    log_test("chatbot", "6. Introduction 'I am Gopal'", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 7. "What is your name?"
    resp = await _handle_chat(ChatRequest(message="What is your name?", language="en"))
    data = json.loads(resp.body.decode())
    passed = resp.status_code == 200 and data.get("success") and "agrovision" in data.get("answer", "").lower()
    log_test("chatbot", "7. Identity 'What is your name?'", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 8. "Explain photosynthesis"
    resp = await _handle_chat(ChatRequest(message="Explain photosynthesis", language="en"))
    data = json.loads(resp.body.decode())
    ans = data.get("answer", "").lower()
    passed = resp.status_code == 200 and data.get("success") and ("chlorophyll" in ans or "sunlight" in ans or "glucose" in ans)
    log_test("chatbot", "8. Science 'Explain photosynthesis'", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 9. "What is machine learning?"
    resp = await _handle_chat(ChatRequest(message="What is machine learning?", language="en"))
    data = json.loads(resp.body.decode())
    ans = data.get("answer", "").lower()
    passed = resp.status_code == 200 and data.get("success") and ("data" in ans or "algorithms" in ans or "model" in ans)
    log_test("chatbot", "9. Computer Science 'What is machine learning?'", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 10. "Explain Java inheritance"
    resp = await _handle_chat(ChatRequest(message="Explain Java inheritance", language="en"))
    data = json.loads(resp.body.decode())
    ans = data.get("answer", "").lower()
    passed = resp.status_code == 200 and data.get("success") and ("extends" in ans or "subclass" in ans or "parent" in ans or "class" in ans)
    log_test("chatbot", "10. Programming 'Explain Java inheritance'", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 11. "Write a simple Java program"
    resp = await _handle_chat(ChatRequest(message="Write a simple Java program", language="en"))
    data = json.loads(resp.body.decode())
    ans = data.get("answer", "")
    passed = resp.status_code == 200 and data.get("success") and ("public static void main" in ans or "class" in ans)
    log_test("chatbot", "11. Code Generation 'Write a simple Java program'", passed, ans[:100].replace("\n", " "))

    # 12. "What is the difference between AI and ML?"
    resp = await _handle_chat(ChatRequest(message="What is the difference between AI and ML?", language="en"))
    data = json.loads(resp.body.decode())
    ans = data.get("answer", "").lower()
    passed = resp.status_code == 200 and data.get("success") and ("subset" in ans or "intelligence" in ans or "difference" in ans)
    log_test("chatbot", "12. Concept Comparison 'AI vs ML'", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 13. "How do I grow tomatoes?"
    resp = await _handle_chat(ChatRequest(message="How do I grow tomatoes?", language="en"))
    data = json.loads(resp.body.decode())
    ans = data.get("answer", "").lower()
    passed = resp.status_code == 200 and data.get("success") and ("soil" in ans or "watering" in ans or "sunlight" in ans or "seed" in ans)
    log_test("chatbot", "13. Agriculture 'How do I grow tomatoes?'", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 14. "What causes leaf rust in wheat?"
    resp = await _handle_chat(ChatRequest(message="What causes leaf rust in wheat?", language="en"))
    data = json.loads(resp.body.decode())
    ans = data.get("answer", "").lower()
    passed = resp.status_code == 200 and data.get("success") and ("puccinia" in ans or "fung" in ans or "rust" in ans or "spores" in ans)
    log_test("chatbot", "14. Plant Pathology 'Wheat Leaf Rust'", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 15. "How can I improve soil fertility?"
    resp = await _handle_chat(ChatRequest(message="How can I improve soil fertility?", language="en"))
    data = json.loads(resp.body.decode())
    ans = data.get("answer", "").lower()
    passed = resp.status_code == 200 and data.get("success") and ("organic" in ans or "compost" in ans or "nitrogen" in ans or "cover crop" in ans)
    log_test("chatbot", "15. Soil Science 'Improve soil fertility'", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 16. "Which fertilizer should I use?" (Must ask for details/clarification)
    resp = await _handle_chat(ChatRequest(message="Which fertilizer should I use?", language="en"))
    data = json.loads(resp.body.decode())
    ans = data.get("answer", "").lower()
    passed = resp.status_code == 200 and data.get("success") and ("which crop" in ans or "crop" in ans or "soil" in ans or "stage" in ans or "tell me" in ans)
    log_test("chatbot", "16. Fertilizer Inquiry (Clarification Request)", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 17. Multi-turn Follow-up ("I am growing tomatoes." -> "Which diseases affect them?" -> "How can I prevent them?")
    t1_req = ChatRequest(
        message="Which diseases affect them?",
        language="en",
        history=[
            HistoryMessage(role="user", content="I am growing tomatoes."),
            HistoryMessage(role="assistant", content="Great! Tomatoes are widely grown. How can I assist you with your tomato crop?")
        ]
    )
    resp, data = await query_chat_with_retry(t1_req)
    ans = data.get("answer", "").lower()
    passed = resp.status_code == 200 and data.get("success") and ("blight" in ans or "wilt" in ans or "spot" in ans or "tomato" in ans or "disease" in ans)
    log_test("chatbot", "17. Multi-Turn Context Follow-Up", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 18. Crop Scan Context Integration
    scan_ctx = ScanContextModel(crop="Wheat", disease="Leaf Rust", severity="High")
    resp, data = await query_chat_with_retry(ChatRequest(
        message="What should I do right now?",
        language="en",
        scan_context=scan_ctx
    ))
    ans = data.get("answer", "").lower()
    passed = resp.status_code == 200 and data.get("success") and ("rust" in ans or "wheat" in ans or "fungicide" in ans or "spray" in ans)
    log_test("chatbot", "18. Scan Context Recognition", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 19. Empty Message validation
    try:
        ChatRequest(message="   ", language="en")
        passed = False
        details = "Empty message was unexpectedly accepted"
    except ValueError as e:
        passed = True
        details = f"Correctly rejected with ValueError: {e}"
    log_test("chatbot", "19. Empty Message Validation", passed, details)

    # 20. Long message handling
    long_msg = "I have a field in Coimbatore where I planted paddy, sugarcane, and tomatoes. " * 10
    resp = await _handle_chat(ChatRequest(message=long_msg, language="en"))
    data = json.loads(resp.body.decode())
    passed = resp.status_code == 200 and data.get("success")
    log_test("chatbot", "20. Long Message Handling (800+ chars)", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 21. Non-English Regional Language (Tamil)
    resp = await _handle_chat(ChatRequest(message="வணக்கம், நெல் பயிரில் இலை கருகல் நோயை எவ்வாறு தடுப்பது?", language="ta"))
    data = json.loads(resp.body.decode())
    passed = resp.status_code == 200 and data.get("success") and len(data.get("answer", "")) > 30
    log_test("chatbot", "21. Regional Language (Tamil) Support", passed, data.get("answer", "")[:100].replace("\n", " "))

    # 22. Network/Provider Failure Handling
    # Simulate invalid key configuration
    old_key = os.environ.get("GEMINI_API_KEY")
    try:
        os.environ["GEMINI_API_KEY"] = ""
        # Re-import or force client None
        import api.chat
        api.chat._gemini_client = None
        api.chat._gemini_sdk_type = None
        resp = await _handle_chat(ChatRequest(message="Test offline", language="en"))
        data = json.loads(resp.body.decode())
        passed = resp.status_code == 503 and data.get("success") is False and "AI_SERVICE_UNAVAILABLE" in data.get("error_code", "")
        log_test("chatbot", "22. Honest Failure Reporting (HTTP 503)", passed, f"Status {resp.status_code}, error_code={data.get('error_code')}")
    finally:
        os.environ["GEMINI_API_KEY"] = old_key
        api.chat._gemini_client = None
        api.chat._gemini_sdk_type = None


# ══════════════════════════════════════════════════════════════════════════════
# PART B: MODEL ACCURACY & TWO-STAGE PIPELINE TESTS
# ══════════════════════════════════════════════════════════════════════════════

def test_models_suite():
    print("\n" + "="*70)
    print("PART B: TWO-STAGE ML PIPELINE TESTS (ALL 10 CROPS + OOD)")
    print("="*70)

    load_model()

    crop_folders = {
        "Blackgram": BASE_DL / "Blackgram" / "Blackgram-20260306T045652Z-3-001" / "Blackgram",
        "Cotton": BASE_DL / "cotton" / "cotton disease",
        "Eggplant": BASE_DL / "eggplant" / "Eggplant Disease Recognition Dataset" / "Original Images (Version 02)" / "Original Images (Version 02)",
        "Groundnut": BASE_DL / "groundnut" / "Groundnut_Leaf_dataset" / "train",
        "Paddy": BASE_DL / "rice" / "Rice_Leaf_AUG",
        "Sugarcane": BASE_DL / "sugarcane" / "Sugarcane_Leaves_Dataset",
        "Sunflower": BASE_DL / "sunflower" / "sunflower_wheat" / "train",
        "Tomato": BASE_DL / "tomato" / "tomato" / "train",
        "Turmeric": BASE_DL / "Turmeric" / "Turmeric Plant Disease Augmented Dataset-20260306T050018Z-3-002" / "Turmeric Plant Disease Augmented Dataset",
        "Wheat": BASE_DL / "wheat" / "cropDiseaseDataset",
    }

    for crop_name, folder in crop_folders.items():
        if not folder.exists():
            log_test("models", f"{crop_name} Inference", False, f"Folder missing: {folder}")
            continue

        imgs = (list(folder.rglob("*.jpg")) + list(folder.rglob("*.jpeg")) + list(folder.rglob("*.png")) + list(folder.rglob("*.JPG")))
        if not imgs:
            log_test("models", f"{crop_name} Inference", False, "No images found")
            continue

        # Sample 5 distinct images for each crop
        np.random.seed(42)
        sample_indices = np.linspace(0, len(imgs) - 1, min(5, len(imgs)), dtype=int)
        sample_imgs = [imgs[i] for i in sample_indices]

        crop_matches = 0
        disease_valid_count = 0
        times = []

        for p in sample_imgs:
            try:
                img = Image.open(p)
                res = predict(img)
                if res:
                    if res.get("crop") == crop_name:
                        crop_matches += 1
                    if res.get("disease") and res.get("disease_confidence", 0) > 0:
                        disease_valid_count += 1
                    times.append(res.get("prediction_time_ms", 0))
            except Exception as e:
                pass

        avg_latency = np.mean(times) if times else 0
        details = f"{crop_matches}/{len(sample_imgs)} crop match | {disease_valid_count}/{len(sample_imgs)} valid diseases | avg latency: {avg_latency:.1f}ms"
        passed = (crop_matches >= 3)
        log_test("models", f"{crop_name} Leaf Inference (5 images)", passed, details)

    # ── Strict Image Validation Tests ─────────────────────────────────────────
    # Non-leaf: Blank white
    white_img = Image.fromarray(np.full((224, 224, 3), 255, dtype=np.uint8))
    is_valid, err_type, msg = validate_image_for_prediction(white_img)
    log_test("validation", "Blank White Image Rejection", (is_valid is False and err_type == "LOW_IMAGE_QUALITY"), f"Rejected as {err_type}: {msg}")

    # Non-leaf: Random Noise
    noise_img = Image.fromarray(np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8))
    is_valid, err_type, msg = validate_image_for_prediction(noise_img)
    log_test("validation", "Random Noise Rejection", (is_valid is False and err_type == "NOT_LEAF"), f"Rejected as {err_type}: {msg}")

    # Low-res tiny image
    tiny_img = Image.fromarray(np.full((40, 40, 3), 100, dtype=np.uint8))
    is_valid, err_type, msg = validate_image_for_prediction(tiny_img)
    log_test("validation", "Low Resolution (<60x60) Rejection", (is_valid is False and err_type == "LOW_IMAGE_QUALITY"), f"Rejected as {err_type}: {msg}")


# ══════════════════════════════════════════════════════════════════════════════
# PART C: RECOMMENDATION & TNAU / ICAR GUIDANCE TESTS
# ══════════════════════════════════════════════════════════════════════════════

def test_recommendation_suite():
    print("\n" + "="*70)
    print("PART C: FERTILIZER & TREATMENT RECOMMENDATION VERIFICATION")
    print("="*70)

    test_pairs = [
        ("Tomato", "Early Blight"),
        ("Tomato", "Late Blight"),
        ("Wheat", "Leaf Rust"),
        ("Wheat", "Loose Smut"),
        ("Paddy", "Leaf Blast"),
        ("Paddy", "Brown Spot"),
        ("Cotton", "Bacterial Blight"),
        ("Groundnut", "Leaf Spot"),
        ("Sugarcane", "Red Rot"),
        ("Eggplant", "Leaf Spot"),
        ("Turmeric", "Leaf Blotch"),
    ]

    for crop, disease in test_pairs:
        key = f"{crop}|{disease}"
        rec = RECOMMENDATION_DB.get(key)
        has_rec = rec is not None and rec.get("product_name") and rec.get("dosage") and rec.get("source")
        details = f"Product: {rec.get('product_name')} | Dosage: {rec.get('dosage')} | Source: {rec.get('source')}" if rec else "Missing from DB"
        log_test("recommendations", f"{crop} - {disease}", has_rec, details)


# ══════════════════════════════════════════════════════════════════════════════
# MAIN ENTRY
# ══════════════════════════════════════════════════════════════════════════════

async def main():
    await test_chatbot_suite()
    test_models_suite()
    test_recommendation_suite()

    print("\n" + "="*70)
    print("FINAL SUMMARY REPORT")
    print("="*70)
    print(f"Total Tests Run: {results['summary']['total']}")
    print(f"PASSED:         {results['summary']['pass']}")
    print(f"FAILED:         {results['summary']['fail']}")
    pct = (results['summary']['pass'] / results['summary']['total']) * 100 if results['summary']['total'] else 0
    print(f"Success Rate:   {pct:.1f}%")

    out_file = Path(__file__).parent / "test_report.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nDetailed test report written to: {out_file}")

if __name__ == "__main__":
    asyncio.run(main())
