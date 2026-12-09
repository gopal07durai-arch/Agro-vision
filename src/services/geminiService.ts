/**
 * geminiService.ts
 * Gemini API integration:
 *   1. validateLeafImage     — Vision check: is this a crop leaf?
 *   2. getDiseaseExplanation — Full 17-field structured disease info
 *   3. getChatResponse       — Disease-scoped follow-up chatbot
 *
 * Fully localized to user's selected language.
 */

import type { DiseaseInfo, ChatMessage, ValidationResult } from '../types';

const GEMINI_KEY   = (import.meta.env.VITE_GEMINI_API_KEY ?? '').trim();
const GEMINI_MODEL = 'gemini-flash-lite-latest';  // gemini-flash-lite-latest: confirmed 1.9s avg latency on this key
const BASE_URL     = `https://generativelanguage.googleapis.com/v1beta/models/${GEMINI_MODEL}:generateContent`;

// ─── Key validity check ───────────────────────────────────────────────────────
// Valid Gemini API keys start with 'AIza'. Warn early if key is missing/wrong.
if (!GEMINI_KEY) {
  console.warn('[AgroVision] VITE_GEMINI_API_KEY is not set — AI features will use fallback mode.');
} else if (!GEMINI_KEY.startsWith('AIza') && !GEMINI_KEY.startsWith('AQ.')) {
  console.warn(
    '[AgroVision] VITE_GEMINI_API_KEY appears invalid. ' +
    'Get a valid key at https://aistudio.google.com/app/apikey — AI features will use fallback mode.'
  );
}

/** Returns true if a plausibly valid Gemini key is configured. */
export function geminiAvailable(): boolean {
  // Accept both AIzaSy-prefixed (standard) and AQ.-prefixed (Vertex AI Express / AI Studio) keys
  return GEMINI_KEY.startsWith('AIza') || GEMINI_KEY.startsWith('AQ.');
}

// ─── Low-level text call ──────────────────────────────────────────────────────

async function callGemini(prompt: string): Promise<string> {
  if (!GEMINI_KEY) throw new Error('VITE_GEMINI_API_KEY is not set.');

  const body = {
    contents: [{ role: 'user', parts: [{ text: prompt }] }],
    generationConfig: { temperature: 0.2, maxOutputTokens: 2048 },
  };

  const res = await fetch(BASE_URL, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-goog-api-key': GEMINI_KEY },
    body: JSON.stringify(body),
  });

  if (res.status === 429) throw new Error('Rate limit reached. Please try again in a moment.');
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err?.error?.message ?? `API error (${res.status})`);
  }

  const data = await res.json();
  return (
    data?.candidates?.[0]?.content?.parts
      ?.map((p: { text?: string }) => p.text)
      .filter(Boolean)
      .join('\n') ?? ''
  );
}

// ─── Vision call (image + text) ───────────────────────────────────────────────

async function callGeminiVision(base64Image: string, prompt: string): Promise<string> {
  if (!GEMINI_KEY) throw new Error('VITE_GEMINI_API_KEY is not set.');

  const imageData = base64Image.includes(',') ? base64Image.split(',')[1] : base64Image;

  const body = {
    contents: [{
      role: 'user',
      parts: [
        { inlineData: { mimeType: 'image/jpeg', data: imageData } },
        { text: prompt },
      ],
    }],
    generationConfig: { temperature: 0.1, maxOutputTokens: 512 },
  };

  const res = await fetch(BASE_URL, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-goog-api-key': GEMINI_KEY },
    body: JSON.stringify(body),
  });

  if (res.status === 429) throw new Error('Rate limit reached. Please try again.');
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err?.error?.message ?? `API error (${res.status})`);
  }

  const data = await res.json();
  return (
    data?.candidates?.[0]?.content?.parts
      ?.map((p: { text?: string }) => p.text)
      .filter(Boolean)
      .join('\n') ?? ''
  );
}

// ─── Multi-turn chat call ─────────────────────────────────────────────────────

async function callGeminiChat(
  messages: Array<{ role: 'user' | 'model'; parts: Array<{ text: string }> }>,
  systemInstruction?: string
): Promise<string> {
  if (!GEMINI_KEY) throw new Error('VITE_GEMINI_API_KEY is not set.');

  const body: Record<string, unknown> = {
    contents: messages,
    generationConfig: { temperature: 0.5, maxOutputTokens: 1024 },
  };
  if (systemInstruction) {
    body.systemInstruction = { parts: [{ text: systemInstruction }] };
  }

  const res = await fetch(BASE_URL, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-goog-api-key': GEMINI_KEY },
    body: JSON.stringify(body),
  });

  if (res.status === 429) throw new Error('Rate limit reached.');
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err?.error?.message ?? `API error (${res.status})`);
  }

  const data = await res.json();
  return (
    data?.candidates?.[0]?.content?.parts
      ?.map((p: { text?: string }) => p.text)
      .filter(Boolean)
      .join('\n') ?? ''
  );
}

// ─── 1. Leaf Validator ────────────────────────────────────────────────────────

const LEAF_VALIDATION_PROMPT = (targetLangName = 'English') => `
You are an agricultural image validation system.

Examine this image and determine if it contains ANY crop, plant, leaf, foliage, stem, crop field, or agricultural plant material (even if held in hand, diseased, yellowed/browned, in a pot, or in a field).

CRITICAL INSTRUCTIONS:
1. Set "isLeaf": true if the image contains any crop leaf, plant foliage, stem, or agricultural crop material.
2. Set "isLeaf": false ONLY if the image is completely unrelated to plants (e.g. human face/person without plant, vehicle, building, document text, or non-plant object).
3. Write the "reason" field in valid ${targetLangName} language only.

Return ONLY a valid JSON object with no markdown:
{
  "isLeaf": true or false,
  "quality": "good" | "blurry" | "dark" | "multiple" | "invalid" | "cropped" | "low_res",
  "reason": "One sentence explanation in ${targetLangName}"
}
`.trim();

export async function validateLeafImage(
  dataUrl: string,
  targetLangName = 'English'
): Promise<ValidationResult> {
  if (!GEMINI_KEY) {
    return { isLeaf: true, quality: 'good', reason: 'Validation skipped (no API key)' };
  }

  try {
    const raw = await callGeminiVision(dataUrl, LEAF_VALIDATION_PROMPT(targetLangName));
    const cleaned = raw.replace(/^```json?\s*/i, '').replace(/```\s*$/i, '').trim();
    const parsed = JSON.parse(cleaned) as ValidationResult;
    return parsed;
  } catch (err) {
    console.warn('Leaf validation failed, proceeding without validation:', err);
    return { isLeaf: true, quality: 'good', reason: 'Validation service unavailable' };
  }
}

// ─── 2. Disease Explanation (17 fields) ──────────────────────────────────────

const DISEASE_PROMPT = (crop: string, disease: string, targetLangName = 'English') => `
You are an expert agricultural scientist and plant pathologist. The AI system has identified "${disease}" in a "${crop}" plant.

CRITICAL LANGUAGE REQUIREMENT:
You MUST write ALL text values in the JSON strictly in the ${targetLangName} language.
Do NOT mix languages or use English unless technical chemical names require it.
The farmer will read this report in ${targetLangName}.

Return ONLY a valid JSON object with no markdown fences or extra text:

{
  "overview": "2-3 sentence overview of this disease in ${targetLangName}",
  "symptoms": ["symptom 1 in ${targetLangName}", "symptom 2", "symptom 3", "symptom 4"],
  "cause": "Single sentence describing primary cause in ${targetLangName}",
  "spreadMethod": "Single sentence describing spread in ${targetLangName}",
  "biofertilizer": "Name of effective biofertilizer",
  "dosage": "Specific dosage in ${targetLangName}",
  "applicationMethod": "Application instructions in ${targetLangName}",
  "precautions": ["precaution 1 in ${targetLangName}", "precaution 2", "precaution 3"],
  "organicControl": ["organic method 1 in ${targetLangName}", "organic method 2"],
  "chemicalControl": ["chemical treatment 1 in ${targetLangName}", "chemical treatment 2"],
  "recoveryTime": "Estimated recovery time in ${targetLangName}",
  "preventiveMeasures": ["preventive measure 1 in ${targetLangName}", "preventive measure 2", "preventive measure 3"],
  "farmerFriendlyExplanation": "Simple 2-3 sentence guide for village farmers in ${targetLangName}"
}

If the disease is "Healthy", describe it as a healthy crop in ${targetLangName}.
`.trim();

export async function getDiseaseExplanation(
  crop: string,
  disease: string,
  targetLangName = 'English'
): Promise<DiseaseInfo> {
  const isHealthy = disease.toLowerCase() === 'healthy';
  const lang = targetLangName.toLowerCase();

  let fallback: DiseaseInfo;

  if (lang.includes('tamil') || lang === 'ta') {
    fallback = {
      overview: isHealthy
        ? `உங்கள் ${crop} பயிர் சிறந்த ஆரோக்கியத்துடன் உள்ளது.`
        : `${crop} பயிரில் ${disease} பாதிப்பு கண்டறியப்பட்டுள்ளது.`,
      symptoms: isHealthy
        ? ['ஆரோக்கியமான பசுமையான இலைகள்', 'சீரான வளர்ச்சி']
        : ['இலைகளில் புள்ளிகள் அல்லது கருகல்', 'இலைகள் மஞ்சள் நிறமாதல்', 'செடி வாடுதல்'],
      cause: isHealthy ? 'ஆரோக்கியமான பயிர்.' : 'சாதகமான ஈரப்பதமான வானிலையில் பூஞ்சை அல்லது பாக்டீரியா தொற்று.',
      spreadMethod: isHealthy ? 'பொருந்தாது' : 'காற்று, நீர் தெளிப்பு மற்றும் பாதிக்கப்பட்ட உபகரணங்கள் மூலம் பரவுகிறது.',
      biofertilizer: isHealthy ? 'அசோஸ்பைரில்லம் + பாஸ்போபாக்டீரியா கலவை' : 'சூடோமோனாஸ் ஃப்ளோரசன்ஸ் / டிரைக்கோடெர்மா விரிடி',
      dosage: 'ஏக்கருக்கு 2.5 கிலோ (மண்ணில் இடுதல் அல்லது தெளிப்பு)',
      applicationMethod: 'இலைவழித் தெளிப்பு அல்லது வேர் நனைத்தல்',
      precautions: ['அதிகாலை அல்லது மாலையில் தெளிக்கவும்', 'மழை பெய்யும் போது தெளிப்பதைத் தவிர்க்கவும்'],
      organicControl: ['வேப்ப எண்ணெய் கரைசல் (5 மி.லி/லிட்டர்)', 'டிரைக்கோடெர்மா விரிடி உயிர் பூஞ்சைக்கொல்லி'],
      chemicalControl: ['மேன்கோசெப் 75WP @ 2.5 கிராம்/லிட்டர்', 'காப்பர் ஆக்ஸிகுளோரைடு 50WP @ 3 கிராம்/லிட்டர்'],
      recoveryTime: isHealthy ? 'பொருந்தாது' : 'சரியான சிகிச்சையுடன் 2–3 வாரங்கள்',
      preventiveMeasures: ['பயிர் சுழற்சி முறை', 'வயல் தூய்மை', 'முறையான வடிகால் வசதி'],
      farmerFriendlyExplanation: isHealthy
        ? `உங்கள் ${crop} ஆரோக்கியமாக உள்ளது. வழக்கமான உரப் பராமரிப்பைத் தொடரவும்.`
        : `பாதிக்கப்பட்ட இலைகளை அகற்றி, பரிந்துரைக்கப்பட்ட உயிர் அல்லது ரசாயனக் கரைசலை காலை அல்லது மாலை வேளையில் தெளிக்கவும்.`,
    };
  } else if (lang.includes('hindi') || lang === 'hi') {
    fallback = {
      overview: isHealthy
        ? `आपकी ${crop} की फसल पूरी तरह स्वस्थ है।`
        : `${crop} में ${disease} का प्रकोप पाया गया है।`,
      symptoms: isHealthy
        ? ['हरी और चमकदार पत्तियां', 'सामान्य और स्वस्थ वृद्धि']
        : ['पत्तियों पर धब्बे या झुलसा', 'पत्तियों का पीला पड़ना', 'पौधे का मुरझाना'],
      cause: isHealthy ? 'स्वस्थ फसल।' : 'अनुकूल मौसम में फफूंद या जीवाणु संक्रमण।',
      spreadMethod: isHealthy ? 'लागू नहीं' : 'हवा, पानी के छींटों और संक्रमित औजारों से फैलता है।',
      biofertilizer: isHealthy ? 'एज़ोस्पिरिलम + PSB मिक्स' : 'स्यूडोमोनास फ्लोरेसेंस / ट्राइकोडर्मा विरिडी',
      dosage: '2.5 किग्रा प्रति एकड़ (मिट्टी में या छिड़काव)',
      applicationMethod: 'पत्तियों पर छिड़काव या जड़ों के पास डालें',
      precautions: ['सुबह या शाम के समय ही छिड़काव करें', 'बारिश के समय छिड़काव से बचें'],
      organicControl: ['नीम का तेल (5 मिली/लीटर)', 'ट्राइकोडर्मा विरिडी फफूंदनाशी'],
      chemicalControl: ['मैनकोजेब 75WP @ 2.5 ग्राम/लीटर', 'कॉपर ऑक्सीक्लोराइड 50WP @ 3 ग्राम/लीटर'],
      recoveryTime: isHealthy ? 'लागू नहीं' : 'उपचार के साथ 2–3 सप्ताह',
      preventiveMeasures: ['फसल चक्र अपनाएं', 'खेत की स्वच्छता रखें', 'उचित जल निकासी करें'],
      farmerFriendlyExplanation: isHealthy
        ? `आपकी ${crop} स्वस्थ है। नियमित खाद और सिंचाई जारी रखें।`
        : `संक्रमित पत्तियों को तुरंत हटा दें और सुबह या शाम के समय अनुशंसित छिड़काव करें।`,
    };
  } else if (lang.includes('malayalam') || lang === 'ml') {
    fallback = {
      overview: isHealthy
        ? `നിങ്ങളുടെ ${crop} വിള വളരെ ആരോഗ്യത്തോടെയിരിക്കുന്നു.`
        : `${crop} വിളയിൽ ${disease} രോഗബാധ കണ്ടെത്തിയിരിക്കുന്നു.`,
      symptoms: isHealthy
        ? ['ആരോഗ്യമുള്ള പച്ച ഇലകൾ', 'മികച്ച വളർച്ച']
        : ['ഇലകളിൽ പാടുകൾ അല്ലെങ്കിൽ കരിച്ചിൽ', 'ഇലകൾ മഞ്ഞളിക്കുന്നത്', 'ചെടി വാടുന്നത്'],
      cause: isHealthy ? 'ആരോഗ്യമുള്ള വിള.' : 'അനുകൂല കാലാവസ്ഥയിൽ കുമിൾ അല്ലെങ്കിൽ ബാക്ടീരിയ ബാധ.',
      spreadMethod: isHealthy ? 'ബാധകമല്ല' : 'കാറ്റ്, വെള്ളം, രോഗബാധിത ഉപകരണങ്ങൾ എന്നിവ വഴി പകരുന്നു.',
      biofertilizer: isHealthy ? 'അസോസ്പൈറില്ലം + PSB മിശ്രിതം' : 'സ്യൂഡോമോണാസ് ഫ്ലൂറസെൻസ് / ട്രൈക്കോഡെർമ',
      dosage: 'ഏക്കറിന് 2.5 കിലോഗ്രാം',
      applicationMethod: 'ഇലകളിൽ തളിക്കുകയോ വേരുകളിൽ ഒഴിക്കുകയോ ചെയ്യുക',
      precautions: ['രാവിലെയോ വൈകുന്നേരമോ മാത്രം തളിക്കുക', 'മഴയുള്ളപ്പോൾ തളിക്കരുത്'],
      organicControl: ['വേപ്പെണ്ണ മിശ്രിതം (5 മില്ലി/ലിറ്റർ)', 'ട്രൈക്കോഡെർമ ജൈവകുമിൾനാശിനി'],
      chemicalControl: ['മാങ്കോസെബ് 75WP @ 2.5 ഗ്രാം/ലിറ്റർ', 'കോപ്പർ ഓക്സിക്ലോറൈഡ് @ 3 ഗ്രാം/ലിറ്റർ'],
      recoveryTime: isHealthy ? 'ബാധകമല്ല' : 'കൃത്യമായ ചികിത്സയോടെ 2–3 ആഴ്ചകൾ',
      preventiveMeasures: ['വിളപരിക്രമം', 'തോട്ട ശുചിത്വം', 'നീർവാർച്ച സൗകര്യം'],
      farmerFriendlyExplanation: isHealthy
        ? `നിങ്ങളുടെ ${crop} പൂർണ്ണ ആരോഗ്യത്തിലാണ്. പതിവ് പരിചരണം തുടരുക.`
        : `രോഗബാധിതമായ ഇലകൾ നീക്കം ചെയ്യുകയും ശുപാർശ ചെയ്ത മരുന്ന് രാവിലെയോ വൈകുന്നേരമോ തളിക്കുകയും ചെയ്യുക.`,
    };
  } else {
    // English default
    fallback = {
      overview: isHealthy
        ? `Your ${crop} plant is in excellent health.`
        : `${disease} detected in ${crop}.`,
      symptoms: isHealthy
        ? ['Vibrant green leaves', 'Normal healthy growth']
        : ['Visible lesions or blight spots', 'Yellowing of leaves', 'Wilting'],
      cause: isHealthy ? 'Healthy crop.' : 'Pathogen infection under favourable environmental conditions.',
      spreadMethod: isHealthy ? 'N/A' : 'Spreads via wind, water splash, and infected farming tools.',
      biofertilizer: isHealthy ? 'Azospirillum + PSB Mix' : 'Pseudomonas fluorescens / Trichoderma viride',
      dosage: '2.5 kg per acre (soil drench or spray)',
      applicationMethod: 'Foliar spray or root zone drench',
      precautions: ['Apply in early morning or late evening', 'Avoid spraying during rainfall'],
      organicControl: ['Neem oil spray (5 ml/L)', 'Trichoderma viride drench'],
      chemicalControl: ['Mancozeb 75WP @ 2.5g/L', 'Copper oxychloride 50WP @ 3g/L'],
      recoveryTime: isHealthy ? 'N/A' : '2–3 weeks with proper treatment',
      preventiveMeasures: ['Crop rotation', 'Field sanitation', 'Adequate drainage'],
      farmerFriendlyExplanation: isHealthy
        ? `Your ${crop} is healthy. Maintain regular care and balanced irrigation.`
        : `Remove severely infected leaves and apply the recommended bio or chemical spray during morning or evening hours.`,
    };
  }

  try {
    const raw = await callGemini(DISEASE_PROMPT(crop, disease, targetLangName));
    const cleaned = raw.replace(/^```json?\s*/i, '').replace(/```\s*$/i, '').trim();
    const parsed = JSON.parse(cleaned) as DiseaseInfo;

    const required: Array<keyof DiseaseInfo> = [
      'overview', 'symptoms', 'cause', 'spreadMethod',
      'biofertilizer', 'dosage', 'applicationMethod', 'precautions',
      'organicControl', 'chemicalControl', 'recoveryTime',
      'preventiveMeasures', 'farmerFriendlyExplanation',
    ];
    for (const key of required) {
      if (!parsed[key]) throw new Error(`Missing key: ${key}`);
    }
    return parsed;
  } catch (err) {
    console.warn('getDiseaseExplanation failed, using localized fallback:', err);
    return fallback;
  }
}

// ─── 3. Follow-up chatbot ─────────────────────────────────────────────────────

const CHAT_SYSTEM = (crop: string, disease: string, targetLangName = 'English') =>
  `You are an expert agricultural AI assistant helping farmers with crop health for ${crop}.
${disease.toLowerCase() === 'healthy'
  ? `The farmer's ${crop} is currently healthy.`
  : `The farmer's ${crop} has been diagnosed with "${disease}".`
}

CRITICAL LANGUAGE MANDATE:
You MUST respond STRICTLY and ENTIRELY in the ${targetLangName} language only.
Do NOT use English words or mix languages unless technical chemical formulation names (e.g. 75WP) require it.
The farmer is reading this strictly in ${targetLangName}.
Keep all sentences, vocabulary, and advice natural, clear, practical, and understandable for local farmers in ${targetLangName}.

Guidelines:
- Answer ONLY questions about crop health, treatment, and agronomic care
- Maximum 3 short, easy-to-read paragraphs or bullet points per reply
- Do NOT mention AI, Gemini, or underlying systems`;

/** Returns true if the backend chat endpoint is expected to be available. */
export function backendChatAvailable(): boolean {
  return true;
}

export async function getChatResponse(
  crop: string,
  disease: string,
  history: ChatMessage[],
  targetLangName = 'English'
): Promise<string> {
  const { CHAT_ENDPOINT } = await import('../config/apiConfig');
  const languageCode = (() => {
    const map: Record<string, string> = { 'Tamil': 'ta', 'Hindi': 'hi', 'Malayalam': 'ml', 'English': 'en' };
    return map[targetLangName] || 'en';
  })();

  // Prefer backend /api/chat (server-side API key, better fallback handling)
  try {
    const backendHistory = history
      .filter(m => m.content && m.content.trim())
      .map(m => ({ role: m.role === 'user' ? 'user' : 'assistant', content: m.content }));

    const scanContext = (crop && disease && crop !== 'unknown') ? {
      crop,
      disease,
      severity: 'Medium',
    } : undefined;

    const res = await fetch(CHAT_ENDPOINT, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: history[history.length - 1]?.content || '',
        language: languageCode,
        history: backendHistory.slice(0, -1),
        scan_context: scanContext,
      }),
      signal: AbortSignal.timeout(30000),
    });

    if (res.ok) {
      const data = await res.json();
      if (data.success && (data.answer || data.response)) {
        return data.answer || data.response;
      }
      if (!data.success && data.message) {
        console.warn('[Chat] Backend chat returned error:', data.message);
      }
    }
  } catch (backendErr) {
    console.warn('[Chat] Backend chat unavailable, trying direct Gemini call:', backendErr);
  }

  // Fallback: direct Gemini call if backend unavailable
  if (!geminiAvailable()) {
    if (languageCode === 'ta') {
      return `AI உதவியாளர் தற்போது ஆஃப்லைனில் உள்ளது. ${crop} பயிரில் ${disease} மேலாண்மைக்கான உடனடி வழிகாட்டலுக்கு உங்கள் பகுதி வேளாண்மை அலுவலரைத் தொடர்பு கொள்ளவும்.`;
    }
    if (languageCode === 'hi') {
      return `AI सहायक वर्तमान में ऑफलाइन मोड में है। ${crop} में ${disease} नियंत्रण के लिए कृपया अपने स्थानीय कृषि विस्तार अधिकारी से संपर्क करें।`;
    }
    if (languageCode === 'ml') {
      return `AI അസിസ്റ്റന്റ് ഇപ്പോൾ ഓഫ്‌ലൈൻ മോഡിലാണ്. ${crop} വിളയിൽ ${disease} രോഗനിയന്ത്രണ മാർഗ്ഗനിർദ്ദേശങ്ങൾക്ക് ദയവായി നിങ്ങളുടെ പ്രാദേശിക കൃഷി ഓഫീസറെ ബന്ധപ്പെടുക.`;
    }
    return (
      `I'm currently running in offline mode because the AI service is not configured. ` +
      `For ${crop} affected by ${disease}, please consult your local agricultural extension officer for specific treatment guidance.`
    );
  }

  const messages = history.map((m) => ({
    role: m.role === 'user' ? ('user' as const) : ('model' as const),
    parts: [{ text: m.content }],
  }));

  try {
    return await callGeminiChat(messages, CHAT_SYSTEM(crop, disease, targetLangName));
  } catch (err) {
    console.error('Chat response error:', err);
    if (languageCode === 'ta') {
      return 'AI சேவையுடன் இணைப்பதில் சிக்கல் ஏற்பட்டது. உங்கள் இணைய இணைப்பைச் சரிபார்த்து மீண்டும் முயற்சிக்கவும்.';
    }
    if (languageCode === 'hi') {
      return 'AI सेवा से कनेक्ट करने में असमर्थ। कृपया इंटरनेट कनेक्शन जांचें और पुनः प्रयास करें।';
    }
    if (languageCode === 'ml') {
      return 'AI സേവനവുമായി ബന്ധപ്പെടാൻ കഴിഞ്ഞില്ല. ദയവായി ഇന്റർനെറ്റ് കണക്ഷൻ പരിശോധിച്ച് വീണ്ടും ശ്രമിക്കുക.';
    }
    return 'Unable to get AI response. Please check your internet connection and try again.';
  }
}


// ─── 4. Vision Crop & Disease Predictor (NOT used in main pipeline) ────────────────────
// This function is kept for development/testing only.
// The production prediction pipeline uses FastAPI /predict (ML models), NOT this function.
// Do NOT call this from usePrediction.ts or any production code path.

const CROP_DISEASE_PREDICT_PROMPT = `
You are an expert plant pathologist and AI crop disease classifier.
Examine this crop leaf image closely and predict the crop name, disease name, confidence scores, and severity.

Select crop ONLY from this list of supported crops and their valid diseases:
1. Tomato: "Bacterial Spot", "Early Blight", "Healthy", "Late Blight", "Leaf Mold", "Mosaic Virus", "Septoria Leaf Spot", "Spider Mites", "Target Spot", "Yellow Leaf Curl Virus"
2. Paddy: "Brown Spot", "Healthy", "Leaf Blast", "Leaf Blight", "Leaf Scald", "Sheath Blight"
3. Wheat: "Crown Root Rot", "Healthy", "Leaf Rust", "Loose Smut"
4. Cotton: "Aphids", "Army Worm", "Bacterial Blight", "Healthy", "Powdery Mildew", "Target Spot"
5. Sugarcane: "Healthy", "Red Rot", "Red Rust"
6. Groundnut: "Healthy", "Late Leaf Spot", "Leaf Spot", "Nutrition Deficiency", "Rust"
7. Sunflower: "Alternaria Leaf Spot", "Downy Mildew", "Healthy", "Powdery Mildew", "Rhizopus Head Rot", "Rust", "Sclerotinia"
8. Blackgram: "Anthracnose", "Healthy", "Leaf Crinkle", "Powdery Mildew", "Yellow Mosaic"
9. Eggplant: "Healthy", "Insect Pest", "Leaf Spot", "Mosaic Virus", "Small Leaf", "White Mold", "Wilt Disease"
10. Turmeric: "Dry Leaf", "Healthy", "Leaf Blotch", "Rhizome Disease"

Return ONLY a valid JSON object with no markdown formatting:
{
  "crop": "Exact crop name from list",
  "crop_confidence": number between 60 and 99,
  "disease": "Exact disease name from list",
  "disease_confidence": number between 55 and 99,
  "severity": "Low" | "Medium" | "High"
}
`.trim();

export async function predictWithGeminiVision(
  imageDataUrl: string
): Promise<{
  crop: string;
  crop_confidence: number;
  disease: string;
  disease_confidence: number;
  severity: 'Low' | 'Medium' | 'High';
}> {
  if (!GEMINI_KEY) throw new Error('VITE_GEMINI_API_KEY is not set.');

  const raw = await callGeminiVision(imageDataUrl, CROP_DISEASE_PREDICT_PROMPT);
  const cleaned = raw.replace(/^```json?\s*/i, '').replace(/```\s*$/i, '').trim();
  const parsed = JSON.parse(cleaned);

  // Strict validation — reject fake/missing fields instead of using hardcoded defaults
  if (!parsed.crop || typeof parsed.crop !== 'string') {
    throw new Error('Gemini did not return a valid crop name.');
  }
  if (!parsed.disease || typeof parsed.disease !== 'string') {
    throw new Error('Gemini did not return a valid disease name.');
  }
  if (typeof parsed.crop_confidence !== 'number' || parsed.crop_confidence <= 0) {
    throw new Error('Gemini did not return a valid crop confidence score.');
  }
  if (typeof parsed.disease_confidence !== 'number' || parsed.disease_confidence <= 0) {
    throw new Error('Gemini did not return a valid disease confidence score.');
  }

  return {
    crop:               parsed.crop,
    crop_confidence:    parsed.crop_confidence,
    disease:            parsed.disease,
    disease_confidence: parsed.disease_confidence,
    severity:           (parsed.severity as 'Low' | 'Medium' | 'High') ?? 'Medium',
  };
}
