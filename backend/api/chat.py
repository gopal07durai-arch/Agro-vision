"""
chat.py
-------
FastAPI router for AgroVision AI Assistant:
  - POST /api/chat & /api/ai/chat: Natural-language conversational agricultural AI (Gemini)
  - POST /api/crop-disease & /api/ai/crop-disease: Structured Crop + Disease recommendation (DB + Gemini)
  - GET  /api/chat/health & /api/ai/health: AI health check
"""

import asyncio
import json
import logging
import os
import re
import uuid
from typing import Optional
from dotenv import load_dotenv
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, field_validator

# Ensure .env is loaded
load_dotenv()

logger = logging.getLogger(__name__)
router = APIRouter()

# Chat request timeout — prevents TCP stream errors when a slow model is used
_CHAT_TIMEOUT_SECS = 45


# ── Language map (All 22 Scheduled Languages of India + English) ─────────────
_LANG = {
    "en": "English",
    "as": "Assamese (অসমীয়া)",
    "bn": "Bengali (বাংলা)",
    "brx": "Bodo (बड़ो)",
    "doi": "Dogri (डोगरी)",
    "gu": "Gujarati (ગુજરાતી)",
    "hi": "Hindi (हिन्दी)",
    "kn": "Kannada (ಕನ್ನಡ)",
    "ks": "Kashmiri (کٲشُر)",
    "kok": "Konkani (कोंकणी)",
    "mai": "Maithili (मैथिली)",
    "ml": "Malayalam (മലയാളം)",
    "mni": "Manipuri (Meitei) (মৈতৈলোন্)",
    "mr": "Marathi (मराठी)",
    "ne": "Nepali (नेपाली)",
    "or": "Odia (ଓଡ଼ିଆ)",
    "pa": "Punjabi (ਪੰਜਾਬੀ)",
    "sa": "Sanskrit (संस्कृतम्)",
    "sat": "Santali (ᱥᱟᱱᱛᱟᱲᱤ)",
    "sd": "Sindhi (سنڌي)",
    "ta": "Tamil (தமிழ்)",
    "te": "Telugu (తెలుగు)",
    "ur": "Urdu (اردو)",
}

_LANG_SHORT = {
    "en": "English",
    "as": "Assamese",
    "bn": "Bengali",
    "brx": "Bodo",
    "doi": "Dogri",
    "gu": "Gujarati",
    "hi": "Hindi",
    "kn": "Kannada",
    "ks": "Kashmiri",
    "kok": "Konkani",
    "mai": "Maithili",
    "ml": "Malayalam",
    "mni": "Manipuri",
    "mr": "Marathi",
    "ne": "Nepali",
    "or": "Odia",
    "pa": "Punjabi",
    "sa": "Sanskrit",
    "sat": "Santali",
    "sd": "Sindhi",
    "ta": "Tamil",
    "te": "Telugu",
    "ur": "Urdu",
}

# ── Comprehensive Conversational & Agriculture System Prompt for Chat ────────
_SYS_TEMPLATE = """You are AgroVision AI, an intelligent, versatile conversational AI assistant. You specialize in agriculture, crop care, plant pathology, and Indian farming, while functioning as a complete, friendly, and knowledgeable assistant similar to ChatGPT.

CONVERSATIONAL & GENERAL CAPABILITIES:
1. Greetings & Introductions:
   - Respond warmly and naturally to greetings ("Hi", "Hlo", "Hello", "Vanakkam", "Namaste").
   - Respond politely and naturally to farewells ("Bye", "Byee", "See you").
   - Acknowledge user introductions naturally (e.g. "I am Gopal" -> "Hello Gopal! Nice to meet you...").
   - If asked for your name or identity, introduce yourself as AgroVision AI, your smart conversational assistant.
2. General Knowledge, Science & Education:
   - Explain scientific concepts (e.g. photosynthesis, cellular biology, physics, mathematics) clearly and accurately with educational examples.
3. Programming & Software Development:
   - Provide complete, correct, and well-explained code examples for programming questions (e.g. Java, Python, C++, web dev, algorithms).
   - If asked to explain programming concepts (e.g. Java inheritance, polymorphism, data structures) or differences (e.g. AI vs ML), give structured explanations with code snippets.
4. Agriculture & Farming Expertise:
   - Provide practical, accurate, farmer-friendly guidance on crop cultivation, disease diagnosis, pest management (IPM), soil fertility, organic alternatives, and weather management.
   - For vague inquiries (e.g. "Which fertilizer is suitable for my crop?" or "Which fertilizer should I use?"), do NOT guess blindly; ask clarifying questions first (such as the specific crop, stage of growth, soil type, or symptoms observed).
   - Base pest and disease advice on established agronomic guidelines (TNAU, ICAR, State Agricultural Universities).

CRITICAL RESPONSE GUIDELINES:
- Do NOT refuse non-agricultural questions. Always provide helpful, high-quality, and polite answers across all topics (science, coding, general knowledge, math, everyday assistance).
- Format responses clearly using markdown headings, bullet points, and code blocks where helpful.
- Respect the requested language: Respond naturally in {lang_name}. If English, write in clear English. If a regional Indian language (Tamil, Hindi, Telugu, Malayalam, etc.), write fluently in that language while preserving programming keywords and code syntax in English code blocks.
"""

_SCAN_CONTEXT = """
=== VERIFIED ML SCAN RESULT (AgroVision AI) ===
Crop: {crop}
Disease/Condition: {disease}
Severity: {severity}
Detection Method: AgroVision AI Two-Stage ML Pipeline (verified)

IMPORTANT: Base your advice on this confirmed diagnosis.
================================================
"""

# ── Pydantic models ───────────────────────────────────────────────────────────

class HistoryMessage(BaseModel):
    role: str
    content: str


class ScanContextModel(BaseModel):
    crop: str
    disease: str
    severity: str = "Unknown"


class ChatRequest(BaseModel):
    message: str
    language: str = "en"
    conversation_id: Optional[str] = None
    history: Optional[list[HistoryMessage]] = None
    scan_context: Optional[ScanContextModel] = None

    @field_validator("message")
    @classmethod
    def _msg_check(cls, v):
        if not v or not v.strip():
            raise ValueError("Message cannot be empty")
        return v.strip()

    @field_validator("language")
    @classmethod
    def _lang_check(cls, v):
        v = (v or "en").lower().strip()
        return v if v in _LANG else "en"


class CropDiseaseRequest(BaseModel):
    crop: str
    disease: str
    language: str = "en"

    @field_validator("crop")
    @classmethod
    def _crop_check(cls, v):
        if not v or not v.strip():
            raise ValueError("Crop name cannot be empty")
        return v.strip()

    @field_validator("disease")
    @classmethod
    def _disease_check(cls, v):
        if not v or not v.strip():
            raise ValueError("Disease name cannot be empty")
        return v.strip()

    @field_validator("language")
    @classmethod
    def _lang_check(cls, v):
        v = (v or "en").lower().strip()
        return v if v in _LANG else "en"


# ── Max conversation history to send to Gemini ───────────────────────────────
_MAX_HISTORY = 20


def _build_system_prompt(lang: str, ctx: Optional[ScanContextModel]) -> str:
    lang_name = _LANG.get(lang, "English")
    sys_prompt = _SYS_TEMPLATE.format(lang_name=lang_name)
    if ctx:
        sys_prompt += _SCAN_CONTEXT.format(
            crop=ctx.crop,
            disease=ctx.disease,
            severity=ctx.severity,
        )
    return sys_prompt.strip()


def _resp(status: int, data: dict) -> JSONResponse:
    return JSONResponse(content=data, status_code=status)


# ── Gemini SDK initializer ────────────────────────────────────────────────────
_gemini_client = None
_gemini_sdk_type = None  # "genai_new" or "genai_old"


def _get_gemini():
    """Return (sdk_type, client_or_model). Lazy-initialized."""
    global _gemini_client, _gemini_sdk_type
    if _gemini_client is not None:
        return _gemini_sdk_type, _gemini_client

    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "GEMINI_API_KEY environment variable is not set. "
            "Add it to backend/.env and restart the server."
        )

    # Prefer google-genai (new SDK)
    try:
        from google import genai  # type: ignore
        client = genai.Client(api_key=key)
        _gemini_client = client
        _gemini_sdk_type = "genai_new"
        logger.info("[AI] Initialized google-genai (new SDK)")
        return _gemini_sdk_type, _gemini_client
    except ImportError:
        pass

    # Fall back to google-generativeai (legacy SDK)
    try:
        import google.generativeai as g  # type: ignore
        g.configure(api_key=key)
        model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        model_obj = g.GenerativeModel(model_name)
        _gemini_client = model_obj
        _gemini_sdk_type = "genai_old"
        logger.info(f"[AI] Initialized google-generativeai (legacy SDK) — model: {model_name}")
        return _gemini_sdk_type, _gemini_client
    except ImportError:
        raise RuntimeError(
            "No Gemini SDK found. Install with: pip install google-genai"
        )


def _get_model_name() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


def _extract_json_from_text(raw_text: str) -> Optional[dict]:
    """
    Robustly extract a JSON object from Gemini's response.
    Handles:
      1. ```json ... ``` code block
      2. ``` ... ``` code block (no language tag)
      3. Plain JSON (entire response is JSON)
      4. JSON embedded anywhere in the text
    Returns parsed dict or None.
    """
    if not raw_text or not raw_text.strip():
        return None

    text = raw_text.strip()

    # Strategy 1: markdown ```json ... ``` block
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL | re.IGNORECASE)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass

    # Strategy 2: entire text is valid JSON
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    # Strategy 3: find the first complete top-level { ... } block
    start = text.find('{')
    if start != -1:
        depth = 0
        for i, ch in enumerate(text[start:], start):
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    candidate = text[start:i + 1]
                    try:
                        parsed = json.loads(candidate)
                        if isinstance(parsed, dict):
                            return parsed
                    except json.JSONDecodeError:
                        pass
                    break

    # Strategy 4: strip markdown artifacts and retry
    cleaned = re.sub(r"^```[a-z]*\s*", "", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        parsed = json.loads(cleaned.strip())
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    return None


# ── Handler for AI Chat ───────────────────────────────────────────────────────
async def _handle_chat(req: ChatRequest):
    cid = req.conversation_id or str(uuid.uuid4())

    try:
        sdk_type, client_or_model = _get_gemini()
    except RuntimeError as e:
        logger.error(f"[Chat] Gemini init failed: {e}")
        return _resp(503, {
            "success": False,
            "error_code": "AI_SERVICE_UNAVAILABLE",
            "message": "AI Assistant is not configured. Contact support.",
        })

    sys_prompt = _build_system_prompt(req.language, req.scan_context)
    hist = (req.history or [])[-_MAX_HISTORY:]
    model_name = _get_model_name()

    try:
        sources = []

        if sdk_type == "genai_new":
            from google.genai import types  # type: ignore

            history_contents = []
            for msg in hist:
                role = "model" if msg.role == "assistant" else "user"
                history_contents.append(
                    types.Content(role=role, parts=[types.Part(text=msg.content)])
                )

            # ── Google Search Grounding ──────────────────────────────────────────
            # Enable search grounding for general agricultural knowledge queries.
            # Search grounding lets Gemini retrieve from TNAU, ICAR, FAO, etc.
            # Skip grounding when a scan context is provided (ML result is the ground truth)
            # and for simple conversational messages.
            _GROUNDING_KEYWORDS = [
                "scheme", "subsidy", "price", "msp", "weather", "forecast", "government",
                "current", "latest", "today", "2024", "2025", "2026", "season",
                "where to buy", "how to get", "certificate", "registration",
                "tnau", "icar", "krishi", "pm kisan", "fasal bima",
            ]
            _needs_grounding = (
                req.scan_context is None
                and len(req.message) > 20
                and any(kw in req.message.lower() for kw in _GROUNDING_KEYWORDS)
            )

            _grounding_tool = None
            if _needs_grounding:
                try:
                    _grounding_tool = types.Tool(
                        google_search=types.GoogleSearch()
                    )
                    logger.info(f"[Chat] Search grounding requested for query: {req.message[:60]}")
                except Exception as _gt_err:
                    logger.debug(f"[Chat] Grounding tool unavailable (non-fatal): {_gt_err}")

            # Candidate model fallback chain
            models_to_try = [model_name]
            for m_candidate in ["gemini-flash-lite-latest", "gemini-flash-latest", "gemini-3.8-flash"]:
                if m_candidate not in models_to_try:
                    models_to_try.append(m_candidate)

            answer = ""
            response = None
            last_err = None

            for attempt_idx, current_model in enumerate(models_to_try):
                # Only use grounding tool on first model attempt to preserve rate limits
                use_tools = [_grounding_tool] if (_grounding_tool and attempt_idx == 0) else []

                chat_config = types.GenerateContentConfig(
                    system_instruction=sys_prompt,
                    temperature=0.7,
                    top_p=0.9,
                    max_output_tokens=1500,
                    tools=use_tools,
                    automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
                )

                try:
                    chat_session = client_or_model.chats.create(
                        model=current_model,
                        config=chat_config,
                        history=history_contents,
                    )
                    loop = asyncio.get_event_loop()
                    response = await asyncio.wait_for(
                        loop.run_in_executor(None, chat_session.send_message, req.message),
                        timeout=_CHAT_TIMEOUT_SECS,
                    )
                    answer = (response.text or "").strip()
                    if answer:
                        logger.info(f"[Chat] Generated response using model: {current_model}")
                        break
                except Exception as err:
                    last_err = err
                    err_msg = str(err).lower()
                    logger.warning(f"[Chat] Model {current_model} failed (tools={bool(use_tools)}): {err}")

                    # If quota or tool issue occurred on first attempt with grounding, retry immediately on same model WITHOUT tools
                    if use_tools and any(k in err_msg for k in ("429", "resource_exhausted", "quota", "tool", "search")):
                        logger.info(f"[Chat] Retrying {current_model} without search grounding...")
                        try:
                            clean_config = types.GenerateContentConfig(
                                system_instruction=sys_prompt,
                                temperature=0.7,
                                top_p=0.9,
                                max_output_tokens=1500,
                                automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
                            )
                            clean_session = client_or_model.chats.create(
                                model=current_model,
                                config=clean_config,
                                history=history_contents,
                            )
                            loop = asyncio.get_event_loop()
                            response = await asyncio.wait_for(
                                loop.run_in_executor(None, clean_session.send_message, req.message),
                                timeout=_CHAT_TIMEOUT_SECS,
                            )
                            answer = (response.text or "").strip()
                            if answer:
                                logger.info(f"[Chat] Ungrounded retry succeeded on {current_model}")
                                break
                        except Exception as ungrounded_err:
                            last_err = ungrounded_err
                            logger.warning(f"[Chat] Ungrounded retry also failed on {current_model}: {ungrounded_err}")

            if not answer:
                if last_err:
                    raise last_err
                raise RuntimeError("All configured AI models failed to return a response.")

            # Extract grounding sources/citations if available
            try:
                if hasattr(response, "candidates") and response.candidates:
                    cand = response.candidates[0]
                    if hasattr(cand, "grounding_metadata") and cand.grounding_metadata:
                        gm = cand.grounding_metadata
                        if hasattr(gm, "grounding_chunks") and gm.grounding_chunks:
                            for chunk in gm.grounding_chunks:
                                if hasattr(chunk, "web") and chunk.web:
                                    sources.append({
                                        "title": getattr(chunk.web, "title", "Web Source"),
                                        "url": getattr(chunk.web, "uri", ""),
                                    })
                        elif hasattr(gm, "web_search_queries") and gm.web_search_queries:
                            logger.info(f"[Chat] Search queries used: {gm.web_search_queries}")
            except Exception as src_err:
                logger.debug(f"[Chat] Source extraction warning (non-fatal): {src_err}")

        else:
            ghist = []
            for msg in hist:
                role = "model" if msg.role == "assistant" else "user"
                ghist.append({"role": role, "parts": [msg.content]})

            chat_session = client_or_model.start_chat(history=ghist)
            full_message = f"{sys_prompt}\n\nFarmer's question: {req.message}"
            loop = asyncio.get_event_loop()
            response = await asyncio.wait_for(
                loop.run_in_executor(None, chat_session.send_message, full_message),
                timeout=_CHAT_TIMEOUT_SECS,
            )
            answer = response.text.strip()

        if not answer:
            raise ValueError("Gemini returned an empty response")

        logger.info(f"[Chat] OK cid={cid} lang={req.language} chars={len(answer)} sources={len(sources)}")
        return _resp(200, {
            "success": True,
            "conversation_id": cid,
            "answer": answer,
            "response": answer,
            "language": req.language,
            "sources": sources,
        })

    except Exception as e:
        err_str = str(e).lower()
        # Log the REAL error with full details for debugging
        logger.error(
            f"[Chat] Gemini error — model={model_name} cid={cid}: {type(e).__name__}: {e}",
            exc_info=True
        )

        # 404 = model not found / deprecated — reset client so next call re-initializes with new model
        if "404" in err_str or "not found" in err_str or "no longer available" in err_str:
            global _gemini_client, _gemini_sdk_type
            _gemini_client = None
            _gemini_sdk_type = None
            logger.error(
                f"[Chat] Model '{model_name}' not found or no longer available. "
                "Update GEMINI_MODEL in backend/.env to a supported model (e.g. gemini-flash-latest)."
            )
            return _resp(503, {
                "success": False,
                "error_code": "AI_MODEL_UNAVAILABLE",
                "message": "AI model configuration error. Please contact the administrator.",
            })

        if (("quota" in err_str and "exceeded" in err_str) or "resource_exhausted" in err_str
                or ("429" in err_str and "rate" in err_str)
                or "503" in err_str or "unavailable" in err_str or "high demand" in err_str):
            # Multi-language crop keywords map
            crop_map = {
                "groundnut": ["groundnut", "நிலக்கடலை", "கடலை", "मूंगफली", "നിലക്കടല"],
                "tomato": ["tomato", "தக்காளி", "टमाटर", "തക്കാളി"],
                "paddy": ["paddy", "rice", "நெல்", "அரிசி", "धान", "चावल", "നെല്ല്", "നെൽ"],
                "wheat": ["wheat", "கோதுமை", "गेहूं", "गेहूँ", "ഗോതമ്പ്"],
                "cotton": ["cotton", "பருத்தி", "कपास", "പരുത്തി"],
                "sugarcane": ["sugarcane", "கரும்பு", "गन्ना", "കരിമ്പ്"],
                "sunflower": ["sunflower", "சூரியகாந்தி", "सूरजमुखी", "സൂര്യകാന്തി"],
                "eggplant": ["eggplant", "brinjal", "கத்தரிக்காய்", "बैंगन", "വഴുതന"],
                "turmeric": ["turmeric", "மஞ்சள்", "हल्दी", "മഞ്ഞൾ"],
                "blackgram": ["blackgram", "உளுந்து", "उड़द", "ഉഴുന്ന്"],
            }
            matched_crop = None
            msg_lower = req.message.lower()
            for cname, aliases in crop_map.items():
                if any(alias.lower() in msg_lower for alias in aliases):
                    matched_crop = cname.capitalize()
                    break

            if matched_crop:
                if req.language == "ta":
                    fallback_ans = (
                        f"{matched_crop} பயிர் பற்றி கேட்டதற்கு நன்றி! AI சேவை தற்காலிகமாக இடைநிறுத்தப்பட்டுள்ளது. "
                        f"{matched_crop} சாகுபடியில், மண் பரிசோதனை அடிப்படையில் சரியான NPK உரங்களை இடவும், "
                        f"போதுமான நீர் வழங்கவும், சரியான நேரத்தில் களை நீக்கவும். "
                        f"இலை நோய் கண்டறிய Leaf Scan பகுதியில் புகைப்படம் எடுத்து துல்லியமான தீர்வை பெறவும்."
                    )
                elif req.language == "hi":
                    fallback_ans = (
                        f"{matched_crop} के बारे में आपके प्रश्न के लिए धन्यवाद! AI सेवा अस्थायी रूप से सीमित है। "
                        f"{matched_crop} की खेती में अच्छी पैदावार के लिए मिट्टी परीक्षण के अनुसार NPK खाद डालें, "
                        f"उचित सिंचाई और समय पर खरपतवार नियंत्रण करें। "
                        f"पत्तों पर रोग के लिए Leaf Scan से फोटो लेकर सटीक निदान पाएं।"
                    )
                elif req.language == "te":
                    fallback_ans = (
                        f"{matched_crop} గురించి మీ ప్రశ్నకు ధన్యవాదాలు! AI సేవ తాత్కాలికంగా పరిమితంగా ఉంది. "
                        f"{matched_crop} సాగులో మంచి దిగుబడి కోసం మట్టి పరీక్ష ఆధారంగా NPK ఎరువులు వేయండి, "
                        f"సక్రమంగా నీరు పెట్టండి, కలుపు మొక్కలు సకాలంలో తీయండి. "
                        f"ఆకు వ్యాధులకు Leaf Scan లో ఫోటో తీసి ఖచ్చితమైన పరిష్కారం పొందండి."
                    )
                elif req.language == "ml":
                    fallback_ans = (
                        f"{matched_crop} കൃഷിയെ കുറിച്ചുള്ള ചോദ്യത്തിന് നന്ദി! AI സേവനം താൽക്കാലികമായി പരിമിതമാണ്. "
                        f"{matched_crop} കൃഷിയിൽ ഉയർന്ന വിളവ് ലഭിക്കാൻ മണ്ണ് പരിശോധനാ ഫലമനുസരിച്ച് NPK വളം ഇടുക, "
                        f"ആവശ്യമായ ജലസേചനം നൽകുക, കള നിയന്ത്രണം ശരിയായ സമയത്ത് നടത്തുക. "
                        f"ഇലകളിൽ രോഗ ലക്ഷണങ്ങൾ കണ്ടെത്തിയാൽ Leaf Scan ഉപയോഗിക്കുക."
                    )
                else:
                    fallback_ans = (
                        f"Thank you for asking about {matched_crop}! The AI assistant is temporarily limited due to quota. "
                        f"For {matched_crop} cultivation: apply balanced NPK fertilizer per soil test results, "
                        f"maintain proper irrigation schedule, and practice timely weed management per ICAR/TNAU guidelines. "
                        f"For leaf disease diagnosis, use the Leaf Scan tab to get an immediate AI-powered diagnostic."
                    )
                return _resp(200, {
                    "success": True,
                    "conversation_id": cid,
                    "answer": fallback_ans,
                    "response": fallback_ans,
                    "language": req.language,
                })

            # General agricultural query fallback if quota/rate limited
            if req.language == "ta":
                gen_ans = "உங்கள் விவசாய கேள்விக்கு நன்றி. AI சேவை தற்காலிகமாக இடைநிறுத்தப்பட்டுள்ளது. பயிர்களில் அதிக மகசூல் பெற சரியான நேரத்தில் இயற்கை மற்றும் பரிந்துரைக்கப்பட்ட உரங்களை இட்டு, நீர்ப்பாசனத்தை பராமரிக்கவும். Leaf Scan மூலம் இலை நோய் கண்டறியலாம்."
            elif req.language == "hi":
                gen_ans = "आपके कृषि प्रश्न के लिए धन्यवाद। AI सेवा अस्थायी रूप से सीमित है। फसलों की अच्छी वृद्धि के लिए संतुलित पोषण और समय पर कीट/रोग नियंत्रण आवश्यक है। पत्तों के रोग निदान के लिए Leaf Scan का उपयोग करें।"
            elif req.language == "te":
                gen_ans = "మీ వ్యవసాయ ప్రశ్నకు ధన్యవాదాలు. AI సేవ తాత్కాలికంగా పరిమితంగా ఉంది. పంటల ఆరోగ్యానికి సమతుల్య పోషకాలు మరియు సకాలంలో రోగ నివారణ అవసరం. ఆకు వ్యాధుల నిర్ధారణకు Leaf Scan ఉపయోగించండి."
            elif req.language == "ml":
                gen_ans = "നിങ്ങളുടെ കൃഷി ചോദ്യത്തിന് നന്ദി. AI സേവനം താൽക്കാലികമായി പരിമിതമാണ്. വിളകളുടെ ആരോഗ്യകരമായ വളർച്ചയ്ക്ക് സമീകൃത വളപ്രയോഗവും കൃത്യസമയത്തുള്ള രോഗനിയന്ത്രണവും അത്യന്താപേക്ഷിതമാണ്. ഇലകളിലെ രോഗ നിർണ്ണയത്തിന് Leaf Scan ഉപയോഗിക്കുക."
            else:
                gen_ans = "Thank you for your farming question! The AI assistant is temporarily limited due to quota. For optimal crop health: ensure regular field monitoring, apply balanced fertilization based on soil testing, practice timely pest and disease management per ICAR/TNAU guidelines, and use the Leaf Scan tab for instant leaf disease diagnosis."

            return _resp(200, {
                "success": True,
                "conversation_id": cid,
                "answer": gen_ans,
                "response": gen_ans,
                "language": req.language,
            })
        if "api_key" in err_str or ("invalid" in err_str and "key" in err_str):
            return _resp(503, {
                "success": False,
                "error_code": "AI_SERVICE_UNAVAILABLE",
                "message": "AI configuration error. Please contact support.",
            })
        if "timeout" in err_str or "deadline" in err_str:
            return _resp(504, {
                "success": False,
                "error_code": "AI_TIMEOUT",
                "message": "AI response timed out. Please try again.",
            })
        return _resp(500, {
            "success": False,
            "error_code": "SERVER_ERROR",
            "message": "AI Assistant encountered an error. Please try again.",
        })


# ── Handler for Crop & Disease Recommendation ─────────────────────────────────
async def _handle_crop_disease(req: CropDiseaseRequest):
    crop_in = req.crop.strip()
    disease_in = req.disease.strip()
    lang = req.language
    lang_name = _LANG.get(lang, "English")

    # 1. Lookup verified database in predict.py
    matched_rec = None
    try:
        from api.predict import RECOMMENDATION_DB
        # Try direct key
        key1 = f"{crop_in}|{disease_in}"
        matched_rec = RECOMMENDATION_DB.get(key1)

        # Try case-insensitive / alias match
        if not matched_rec:
            for k, val in RECOMMENDATION_DB.items():
                c_part, d_part = k.split("|", 1) if "|" in k else (k, "")
                if c_part.lower() == crop_in.lower() and d_part.lower() == disease_in.lower():
                    matched_rec = val
                    break
    except Exception as e:
        logger.warning(f"[CropDisease] RECOMMENDATION_DB lookup error: {e}")

    # 2. Build structured prompt for Gemini
    if matched_rec:
        rec_context = f"""
VERIFIED AGRICULTURAL DATA (TNAU / ICAR):
- Product Name: {matched_rec.get('product_name', 'N/A')}
- Category: {matched_rec.get('product_category', 'N/A')}
- Active Ingredient: {matched_rec.get('active_ingredient', 'N/A')}
- Purpose: {matched_rec.get('purpose', 'N/A')}
- Dosage: {matched_rec.get('dosage', 'Consult local officer')} ({matched_rec.get('dosage_unit', '')})
- Application Method: {matched_rec.get('application_method', 'N/A')}
- Application Timing: {matched_rec.get('application_timing', 'N/A')}
- Frequency: {matched_rec.get('frequency', 'N/A')}
- Precautions: {matched_rec.get('precautions', 'N/A')}
- Organic Alternative: {matched_rec.get('organic_alternative', 'N/A')}
- Prevention: {matched_rec.get('prevention', 'N/A')}
- Source: {matched_rec.get('source', 'TNAU/ICAR')}
"""
    else:
        rec_context = "No specific pre-calculated database entry found. Use authoritative agricultural science. If chemical dosage is not 100% verified, state clearly that exact dosage must follow the manufacturer product label and local agricultural extension guidance."

    structured_prompt = f"""You are AgroVision AI, an expert agricultural scientist.
Provide a complete, structured care and treatment guide for:
Crop: {crop_in}
Disease/Problem: {disease_in}

{rec_context}

IMPORTANT: You MUST respond with ONLY a valid JSON object. Do NOT include any markdown, code fences, backticks, or extra text before or after the JSON.

Respond with exactly this JSON structure (all values in {lang_name}):
{{
  "crop": "{crop_in}",
  "disease": "{disease_in}",
  "overview": "Clear 2-3 sentence overview of this condition in {crop_in}.",
  "symptoms": "Key symptoms visible on leaves/stems/fruits.",
  "fertilizer": "Recommended fertilizer and nutrient management (NPK, micronutrients, organic options).",
  "treatment": "Recommended chemical and biological treatments with active ingredients.",
  "dosage": "Verified dosage if known, or safe application rate with label verification note.",
  "timing": "Best time of day and crop growth stage for application.",
  "prevention": "Cultural and preventive practices (spacing, seed treatment, crop rotation, irrigation).",
  "precautions": "Safety measures, PPE, pre-harvest interval, and when to consult an agronomist.",
  "formatted_text": "A complete, beautifully formatted farmer-friendly guide with emojis and clear sections."
}}

RULES:
1. ALL string values must be written in {lang_name}.
2. Return ONLY the JSON object — no other text, no code fences, no backticks.
3. Provide practical, accurate, farmer-friendly guidance.
"""

    raw_text = ""
    try:
        sdk_type, client_or_model = _get_gemini()
        model_name = _get_model_name()

        if sdk_type == "genai_new":
            from google.genai import types  # type: ignore
            res = client_or_model.models.generate_content(
                model=model_name,
                contents=structured_prompt,
                config=types.GenerateContentConfig(
                    temperature=0.3,
                    max_output_tokens=2500,
                ),
            )
            raw_text = (res.text or "").strip()
        else:
            res = client_or_model.generate_content(structured_prompt)
            raw_text = (res.text or "").strip()

        logger.info(f"[CropDisease] Gemini raw response length: {len(raw_text)} chars")
        if raw_text:
            logger.info(f"[CropDisease] Raw preview: {raw_text[:200]}")

        # Use robust JSON extraction (handles all Gemini response formats)
        parsed = _extract_json_from_text(raw_text)

        if parsed:
            logger.info(f"[CropDisease] OK crop={crop_in} disease={disease_in} lang={lang}")
            return _resp(200, {
                "success": True,
                "crop": parsed.get("crop", crop_in),
                "disease": parsed.get("disease", disease_in),
                "overview": parsed.get("overview", ""),
                "symptoms": parsed.get("symptoms", ""),
                "fertilizer": parsed.get("fertilizer", ""),
                "treatment": parsed.get("treatment", ""),
                "dosage": parsed.get("dosage", ""),
                "timing": parsed.get("timing", ""),
                "prevention": parsed.get("prevention", ""),
                "precautions": parsed.get("precautions", ""),
                "response": parsed.get("formatted_text", raw_text),
                "source": parsed.get("source") or (matched_rec.get("source") if matched_rec else None) or "TNAU Agritech Portal / ICAR",
                "language": lang,
            })
        elif raw_text:
            # JSON parse failed but we have text — return it as the response
            logger.warning(f"[CropDisease] JSON extraction failed, returning raw text as response")
            return _resp(200, {
                "success": True,
                "crop": crop_in,
                "disease": disease_in,
                "overview": "",
                "symptoms": "",
                "fertilizer": "",
                "treatment": "",
                "dosage": "",
                "timing": "",
                "prevention": "",
                "precautions": "",
                "response": raw_text,
                "source": (matched_rec.get("source") if matched_rec else None) or "TNAU Agritech Portal / ICAR",
                "language": lang,
            })
        else:
            raise ValueError("Gemini returned an empty response")

    except Exception as e:
        logger.error(
            f"[CropDisease] Gemini error — model={_get_model_name()} crop={crop_in} disease={disease_in}: "
            f"{type(e).__name__}: {e}. Raw response was: '{raw_text[:300] if raw_text else 'empty'}'",
            exc_info=True
        )
        # ── DB Fallback: Always return success:true when DB has data ──────────
        # This ensures the Flutter Crop & Disease Care screen always shows info
        # even when Gemini is unavailable.
        if matched_rec:
            dosage_val = str(matched_rec.get('dosage', '')).strip()
            unit_val = str(matched_rec.get('dosage_unit', '')).strip()
            clean_dosage = dosage_val if (unit_val.lower() in dosage_val.lower() or not unit_val) else f"{dosage_val} {unit_val}"
            prob_type = matched_rec.get('problem_type', 'Disease')
            product = matched_rec.get('product_name') or ''
            ingredient = matched_rec.get('active_ingredient') or ''
            treatment_str = f"{product} ({ingredient})".strip().strip('()')
            prevention = matched_rec.get('prevention') or ''
            application = matched_rec.get('application_method') or ''
            timing = matched_rec.get('application_timing') or ''
            precautions = matched_rec.get('precautions') or ''
            source = matched_rec.get('source') or 'TNAU/ICAR'
            fert = matched_rec.get('fertilizer')
            fert_str = ''
            if fert:
                fert_str = f"{fert.get('name', '')} — {fert.get('dosage', '')} {fert.get('dosage_unit', '')}".strip()

            formatted = (
                f"🌿 **{crop_in} — {disease_in}**\n\n"
                f"📋 **Overview**\n{matched_rec.get('purpose', f'{prob_type} management for {disease_in} in {crop_in}.')}\n\n"
                f"💊 **Treatment**\n{treatment_str if treatment_str else 'Consult local agricultural extension officer.'}\n"
                f"• Dosage: {clean_dosage}\n"
                f"• Application: {application}\n"
                f"• Timing: {timing}\n"
                f"• Organic Alternative: {matched_rec.get('organic_alternative') or 'N/A'}\n\n"
                f"🌱 **Fertilizer / Nutrition**\n{fert_str if fert_str else 'Apply balanced fertilizer per soil test results.'}\n\n"
                f"🛡️ **Prevention**\n{prevention}\n\n"
                f"⚠️ **Precautions**\n{precautions if precautions else 'Follow product label. Wear appropriate PPE.'}\n\n"
                f"📚 **Source:** {source}"
            )
            logger.info(f"[CropDisease] DB fallback success — crop={crop_in} disease={disease_in}")
            return _resp(200, {
                "success": True,
                "crop": crop_in,
                "disease": disease_in,
                "overview": matched_rec.get("purpose", f"{disease_in} management in {crop_in}."),
                "symptoms": f"Inspect leaves and stems for characteristic {disease_in} symptoms in {crop_in}.",
                "fertilizer": fert_str or matched_rec.get("organic_alternative", "Apply balanced NPK per soil test."),
                "treatment": treatment_str,
                "dosage": clean_dosage,
                "timing": timing,
                "prevention": prevention,
                "precautions": precautions,
                "response": formatted,
                "language": lang,
                "source": source,
            })

        # No DB entry and Gemini failed — return informative response
        return _resp(200, {
            "success": False,
            "crop": crop_in,
            "disease": disease_in,
            "overview": "",
            "symptoms": "",
            "fertilizer": "",
            "treatment": "",
            "dosage": "",
            "timing": "",
            "prevention": "",
            "precautions": "",
            "error_code": "NO_RECOMMENDATION",
            "message": f"AI service unavailable and no database entry found for {crop_in} — {disease_in}. Please consult your local agricultural extension officer.",
            "response": f"ℹ️ Care information for **{crop_in} — {disease_in}** is not available at this time.\n\nPlease consult your local TNAU Krishi Vigyan Kendra or agricultural extension officer for specific treatment recommendations.",
            "language": lang,
        })



# ── Route definitions (supporting both /chat and /ai/chat) ───────────────────
@router.post("/chat", tags=["chat"])
@router.post("/ai/chat", tags=["chat"])
async def chat_endpoint(req: ChatRequest):
    return await _handle_chat(req)


@router.post("/crop-disease", tags=["crop-disease"])
@router.post("/ai/crop-disease", tags=["crop-disease"])
async def crop_disease_endpoint(req: CropDiseaseRequest):
    return await _handle_crop_disease(req)


@router.get("/chat/health", tags=["health"])
@router.get("/ai/health", tags=["health"])
async def chat_health():
    key = os.getenv("GEMINI_API_KEY", "").strip()
    configured = bool(key)
    model_name = _get_model_name()

    gemini_reachable = False
    if configured:
        try:
            from google import genai  # type: ignore
            client = genai.Client(api_key=key)
            _ = list(client.models.list())
            gemini_reachable = True
        except Exception as e:
            logger.warning(f"[Chat/health] Gemini probe warning: {e}")

    return _resp(200, {
        "success": True,
        "chat_configured": configured,
        "gemini_reachable": gemini_reachable,
        "model": model_name,
        "languages": ["en", "ta", "hi", "te", "ml"],
        "endpoints": [
            "POST /api/chat",
            "POST /api/ai/chat",
            "POST /api/crop-disease",
            "POST /api/ai/crop-disease",
        ],
    })
