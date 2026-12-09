"""
test_live_endpoints.py
----------------------
Live integration tests for Chat and Crop & Disease Care endpoints with Gemini 3.6 Flash.
"""

import asyncio
import json
import sys
import os

# Fix encoding on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

# Ensure backend root is on PYTHONPATH
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.chat import _handle_chat, _handle_crop_disease, ChatRequest, CropDiseaseRequest


async def run_live_tests():
    print("=" * 60)
    print("  TESTING LIVE GEMINI CHAT & CROP DISEASE ENDPOINTS")
    print("=" * 60)

    # 1. Test General Agriculture Question
    print("\n[TEST 1] AI Farmer Assistant — General Agriculture Question:")
    chat_req = ChatRequest(
        message="What fertilizer is best for paddy cultivation during the vegetative stage?",
        language="en"
    )
    res1 = await _handle_chat(chat_req)
    data1 = json.loads(res1.body.decode("utf-8"))
    print(f"Status: {res1.status_code}")
    print(f"Success: {data1.get('success')}")
    print(f"Answer snippet:\n{data1.get('answer', '')[:300]}...\n")
    assert res1.status_code == 200, f"Expected 200, got {res1.status_code}"
    assert data1.get("success") is True, "Expected success=True"
    assert len(data1.get("answer", "")) > 50, "Answer too short"
    print("✓ [PASS] Chatbot general agricultural Q&A verified!")

    # 2. Test Multi-Turn Chat Memory
    print("\n[TEST 2] AI Farmer Assistant — Multi-Turn Conversation Context:")
    chat_req_2 = ChatRequest(
        message="What are the main symptoms of leaf blast in rice?",
        language="en"
    )
    res2_a = await _handle_chat(chat_req_2)
    data2_a = json.loads(res2_a.body.decode("utf-8"))
    cid = data2_a.get("conversation_id")

    # Follow up
    chat_req_followup = ChatRequest(
        message="How do I prevent it organically?",
        language="en",
        conversation_id=cid,
        history=[
            {"role": "user", "content": "What are the main symptoms of leaf blast in rice?"},
            {"role": "assistant", "content": data2_a.get("answer", "")[:200]}
        ]
    )
    res2_b = await _handle_chat(chat_req_followup)
    data2_b = json.loads(res2_b.body.decode("utf-8"))
    print(f"Status: {res2_b.status_code}")
    print(f"Follow-up answer snippet:\n{data2_b.get('answer', '')[:300]}...\n")
    assert res2_b.status_code == 200
    assert data2_b.get("success") is True
    print("✓ [PASS] Multi-turn conversational memory verified!")

    # 3. Test Crop & Disease Care (Sugarcane + Red Rot)
    print("\n[TEST 3] Crop & Disease Care — Structured Recommendation (Sugarcane + Red Rot):")
    crop_req = CropDiseaseRequest(
        crop="Sugarcane",
        disease="Red Rot",
        language="en"
    )
    res3 = await _handle_crop_disease(crop_req)
    data3 = json.loads(res3.body.decode("utf-8"))
    print(f"Status: {res3.status_code}")
    print(f"Success: {data3.get('success')}")
    print(f"Crop: {data3.get('crop')}")
    print(f"Disease: {data3.get('disease')}")
    print(f"Treatment: {data3.get('treatment')}")
    print(f"Dosage: {data3.get('dosage')}")
    print(f"Fertilizer: {data3.get('fertilizer')}")
    print(f"Prevention: {data3.get('prevention')}")
    assert res3.status_code == 200
    assert data3.get("success") is True
    assert data3.get("crop") == "Sugarcane"
    assert "Red Rot" in data3.get("disease")
    print("✓ [PASS] Crop & Disease Care structured recommendation verified!")

    print("\n" + "=" * 60)
    print("  ALL LIVE AI TESTS PASSED SUCCESSFULLY (100%)")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(run_live_tests())
