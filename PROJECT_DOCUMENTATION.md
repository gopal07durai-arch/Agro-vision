# 🌿 AgroVision AI — Comprehensive Technical Project Documentation

**Project Name:** AgroVision AI (Smart Crop Disease Detection Platform)  
**Corpus / Repository:** `gopal07durai-arch/Agro-vision`  
**Current Version:** 3.1.0  
**Target Users:** Farmers, Agricultural Extension Officers, Agronomists, and Farm Technicians  
**Supported Platforms:** Web Application (React + Vite) & Android Mobile App (Flutter)  

---

## 1. Executive Summary & Objective

**AgroVision AI** is an end-to-end, multi-platform, AI-powered agricultural diagnostic and advisory ecosystem. It enables farmers and agronomists to instantly photograph a crop leaf and receive:
1. **Accurate Crop and Disease Identification** using a proprietary two-stage Deep Learning pipeline.
2. **Out-of-Distribution (OOD) Quality & Leaf Validation** to reject blurry, non-crop, or fraudulent images (people, objects, animals, documents) before inference.
3. **Scientific Treatment & Fertilizer Recommendations** derived from verified agricultural databases (ICAR, TNAU) with exact dosages, application methods, safety warnings, and pre-harvest intervals.
4. **Clinical Agronomic Insights** powered by Google Gemini 2.0, providing a 17-field structured profile (symptoms, spread vectors, recovery schedules, organic alternatives).
5. **Interactive Multilingual AI Assistant** allowing farmers to ask follow-up questions in **English, Tamil, Hindi, Telugu, and Malayalam**.
6. **Cloud Synchronization & History Logging** via Supabase (PostgreSQL with Row Level Security).

---

## 2. System Architecture

AgroVision AI is engineered as a decoupled, micro-service architecture consisting of four interconnected tiers:

```
                                  ┌────────────────────────────────┐
                                  │      Client Applications       │
                                  ├────────────────┬───────────────┤
                                  │ React 18 Web   │ Flutter 3 App │
                                  │  (TypeScript)  │   (Android)   │
                                  └───────┬────────┴───────┬───────┘
                                          │                │
                        HTTPS / Multipart │                │ HTTPS / Multipart
                                          ▼                ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                                FastAPI Backend Service                                 │
│                                                                                        │
│  Stage 0: Pre-flight & Server Readiness Check (Startup Health Guard)                   │
│  Stage 1: MIME & Image Quality Validation (Resolution >= 60x60, Brightness, Blur)      │
│  Stage 2: Out-Of-Distribution (OOD) Guard (ImageNet MobileNetV2 + Chlorophyll/Entropy) │
│  Stage 3: Stage 1 ML Classifier (10-Class Crop Identifier: MobileNetV2)                │
│  Stage 4: Stage 2 ML Classifier (Per-Crop Specialized Disease Sub-Model)               │
│  Stage 5: Confidence & Entropy Verification (Threshold: Crop >= 65%, Disease >= 50%)   │
│  Stage 6: Enriched Agronomic Recommendation Engine (TNAU / ICAR Verified DB)          │
└───────────────────────┬───────────────────────────────┬────────────────────────────────┘
                        │                               │
                        ▼                               ▼
    ┌──────────────────────────────────────┐  ┌───────────────────────────────────┐
    │          Google Gemini API           │  │       Supabase (PostgreSQL)       │
    │  - Gemini 2.0 Flash / Pro            │  │  - Auth & User Profiles          │
    │  - 17-Field Structured Diagnosis     │  │  - Prediction History & Ratings  │
    │  - Multilingual Agricultural Chat    │  │  - Usage Quotas & Conversation   │
    └──────────────────────────────────────┘  └───────────────────────────────────┘
```

---

## 3. Technology Stack

### Frontend (Web Application)
* **Framework:** React 18 (`react`, `react-dom`)
* **Language & Build Tool:** TypeScript 5.5 + Vite 5.4
* **Styling:** Tailwind CSS v3.4 + Custom CSS Animations + Glassmorphism
* **Icons & Assets:** Lucide React (`lucide-react`)
* **State & Networking:** React Hooks, Context API, Native Fetch
* **Internationalization:** Custom reactive context supporting 5 regional languages (`en`, `ta`, `hi`, `te`, `ml`)
* **Document Generation:** HTML5 Canvas / Print CSS engine for PDF diagnostic export

### Mobile Application (Android App)
* **Framework:** Flutter 3.2+ / Dart
* **Architecture:** Provider-based MVVM state architecture
* **UI/UX:** Material 3 design system with Emerald color palette, Shimmer loaders, and Flutter Animate
* **Hardware Integrations:** Camera (`image_picker`), Local storage (`shared_preferences`, `path_provider`), Network listener (`connectivity_plus`)
* **Image Compression:** `flutter_image_compress`
* **On-Device Inference Support:** `tflite_flutter` for offline TFLite execution
* **Compiled Artifact:** `AgroVision_AI_v1.0.apk` (98 MB standalone APK)

### Backend Services
* **Framework:** FastAPI (Python 3.10+)
* **Server:** Uvicorn ASGI
* **Deep Learning Runtime:** TensorFlow 2.x / Keras (`crop_classifier.keras` + 10 sub-models)
* **Computer Vision:** OpenCV (`cv2`), Pillow (`PIL`), NumPy
* **Data Validation:** Pydantic v2
* **Asynchronous Lifespan:** Pre-warms models into memory on server boot

### Cloud & Database
* **Database:** Supabase Managed PostgreSQL
* **Security:** Row Level Security (RLS) enabled on all public schema tables
* **Authentication:** Supabase Auth (JWT bearer verification & anonymous session ID fallback)
* **Large Language Model:** Google Gemini 2.0 Flash (via `@google/genai` and Python `google-generativeai`)

---

## 4. Machine Learning & Computer Vision Pipeline

### 4.1. The Strict Two-Stage Classifier
Rather than utilizing a monolithic flat 57-class classifier that easily confuses visually similar diseases between unrelated crops (e.g. Tomato Early Blight vs Potato Early Blight), AgroVision AI employs a **Hierarchical Two-Stage Pipeline**:

```
Input Image (224x224 RGB)
         │
         ▼
┌─────────────────────────────────┐
│  Stage 1: Crop Classifier       │  Model: MobileNetV2 (10 output logits)
│  Input Norm: [0.0, 255.0]       │  Confidence Threshold: >= 65%
└────────┬────────────────────────┘
         │ Crop = "Tomato" (Confidence: 97.4%)
         ▼
┌─────────────────────────────────┐
│  Stage 2: Disease Sub-Model     │  Model: tomato.keras (10 Tomato conditions)
│  Input Norm: [0.0, 1.0]         │  Confidence Threshold: >= 50%
└────────┬────────────────────────┘
         │ Disease = "Early Blight" (Confidence: 94.8%)
         ▼
Final Output: { Crop: Tomato, Disease: Early Blight, Severity: Medium }
```

### 4.2. Image Quality & Out-of-Distribution (OOD) Guard (`leaf_validator.py`)
To prevent spurious classifications when non-leaf images are submitted, the system executes a 5-step gatekeeper prior to ML inference:

1. **Dimensional Gate:** Rejects images smaller than $60 \times 60$ pixels.
2. **Luminosity & Blur Gate:** Evaluates grayscale variance of the Laplacian operator ($\sigma^2 < 15.0$ indicates motion blur or defocus). Detects overexposed/underexposed frames.
3. **ImageNet OOD Screening:** Runs MobileNetV2 pre-trained on ImageNet. Rejects top-ranked predictions matching over 150 non-plant concepts (vehicles, people, electronics, domestic animals, furniture, clothing).
4. **Color-Space Tissue Analysis:** Assesses chlorophyll dominance (HSV green and yellow/brown blight hues) vs human skin tones ($YC_bC_r$ color space) and low-saturation industrial surfaces (asphalt, concrete, metals).
5. **Shannon Entropy Filter:** Rejects high-entropy documents, infographics, posters, and text screenshots.

---

## 5. Supported Crops & Disease Catalog (10 Crops, 57 Classes)

| Crop | Class Count | Covered Diseases / Physiological States |
| :--- | :---: | :--- |
| **Blackgram** | 5 | Anthracnose, Leaf Crinkle, Powdery Mildew, Yellow Mosaic, Healthy |
| **Cotton** | 6 | Aphids, Army Worm, Bacterial Blight, Powdery Mildew, Target Spot, Healthy |
| **Eggplant (Brinjal)** | 7 | Insect Pest, Leaf Spot, Mosaic Virus, Small Leaf, White Mold, Wilt Disease, Healthy |
| **Groundnut** | 6 | Early Leaf Spot, Late Leaf Spot, Nutrition Deficiency, Rust, Early Rust, Healthy |
| **Paddy (Rice)** | 6 | Brown Spot, Leaf Blast, Leaf Blight, Leaf Scald, Sheath Blight, Healthy |
| **Sugarcane** | 3 | Red Rot, Red Rust, Healthy |
| **Sunflower** | 7 | Alternaria Leaf Spot, Downy Mildew, Powdery Mildew, Rhizopus Head Rot, Rust, Sclerotinia, Healthy |
| **Tomato** | 10 | Bacterial Spot, Early Blight, Late Blight, Leaf Mold, Mosaic Virus, Septoria Leaf Spot, Spider Mites, Target Spot, Yellow Leaf Curl Virus, Healthy |
| **Turmeric** | 4 | Dry Leaf, Leaf Blotch, Rhizome Disease, Healthy |
| **Wheat** | 4 | Crown Root Rot, Leaf Rust, Loose Smut, Healthy |

---

## 6. Agronomic Knowledge Engine & Generative AI

### 6.1. Verified Agricultural Recommendation DB (`RECOMMENDATION_DB`)
Hardcoded rules cross-checked against **Tamil Nadu Agricultural University (TNAU)** and **Indian Council of Agricultural Research (ICAR)** provide:
* **Product Name:** Standard chemical and biological agents (e.g. *Trichoderma viride*, Mancozeb, Imidacloprid, Neem Oil).
* **Dosage & Unit:** Exact measurements per liter or per acre (never hallucinated).
* **Application Mode:** Foliar spray, soil drenching, seed treatment, root dipping.
* **Waiting Period (PHI):** Safe duration between spray and harvest.
* **Organic Alternatives:** Botanical extracts, bio-fungicides, and cultural practices.

### 6.2. 17-Field Structured Clinical Profile (`DiseaseInfo`)
Via Google Gemini 2.0 Flash, every diagnosis receives structured JSON:
1. `overview` (Plain-language overview)
2. `symptoms` (Bullet list of visual identifiers)
3. `cause` (Pathogen taxonomy: fungal, bacterial, viral, or pest)
4. `spreadMethod` (Wind, rain splash, soil vectors, sap transmission)
5. `biofertilizer` (Recommended biological control agent)
6. `dosage` (Precise application amount)
7. `applicationMethod` (Foliar, drip, drench)
8. `precautions` (Safety guidelines for the farmer)
9. `organicControl` (Non-chemical and traditional methods)
10. `chemicalControl` (Synthetic agrochemical fallback)
11. `recoveryTime` (Expected plant recovery timeline)
12. `preventiveMeasures` (Crop rotation, sanitation, resistant varieties)
13. `farmerFriendlyExplanation` (Simple summary in conversational tone)
14. Additional legacy fallback fields (`symptoms_list`, `causes`, `prevention`, `organicTreatment`)

### 6.3. Conversational AI Chatbot (`/api/chat`)
Farmers can converse directly with an AI agronomist pre-loaded with the current scan context (`Crop`, `Disease`, `Severity`). System prompts strictly enforce:
* Response strictly in the chosen regional language.
* Actionable, step-by-step guidance.
* Safety and non-toxic agricultural best practices.

---

## 7. Database Schema (Supabase PostgreSQL)

The backend and frontend persist data across 6 PostgreSQL tables configured with Row Level Security:

1. **`public.profiles`**: Stores user authentication profiles linked to `auth.users(id)` with auto-creation triggers (`handle_new_user`).
2. **`public.prediction_history`**: Complete history of scans:
   * `id` (UUID), `user_id` (UUID), `session_id` (TEXT)
   * `crop_name`, `disease_name`, `crop_confidence`, `disease_confidence`, `severity`
   * `image_url`, `fertilizer_name`, `recommendation` (JSONB), `prediction_time_ms`
   * `user_rating` (1–5 stars)
3. **`public.chat_conversations`**: Maintains conversation threads, timestamps, and active language codes.
4. **`public.chat_messages`**: Real-time message log (`user` vs `assistant`) per conversation thread.
5. **`public.user_scans`**: Optimized indexing table for rapid scan querying and timeline generation.
6. **`public.usage_tracking`**: Rate-limiting and quota table enforcing monthly scan limits per authenticated account or device ID.

---

## 8. API Specification

### `POST /api/v1/predict`
* **Content-Type:** `multipart/form-data`
* **Body:** `file` (Binary JPEG / PNG / WebP, max 10 MB)
* **Response (Success - 200 OK):**
```json
{
  "crop": "Tomato",
  "crop_confidence": 98.24,
  "disease": "Early Blight",
  "disease_confidence": 94.12,
  "severity": "Medium",
  "fertilizer": "Trichoderma viride",
  "dosage": "2.5 kg/acre",
  "application": "Soil drench or foliar spray in 200L water",
  "frequency": "Every 21 days during humid weather",
  "prediction_time_ms": 138,
  "mock": false
}
```

* **Error Responses (400 / 422 / 503):**
  * `NOT_LEAF`: Image does not contain plant foliage.
  * `LOW_IMAGE_QUALITY`: Image is blurry or poorly illuminated.
  * `LOW_CROP_CONFIDENCE`: Crop recognition confidence is below 65%.
  * `LOW_DISEASE_CONFIDENCE`: Disease recognition confidence is below 50%.
  * `BACKEND_STARTING`: Server is warming up ML models (HTTP 503).

### `POST /api/chat`
* **Content-Type:** `application/json`
* **Body:**
```json
{
  "message": "How often should I spray neem oil on my tomato plants?",
  "language": "ta",
  "context": {
    "crop": "Tomato",
    "disease": "Early Blight",
    "severity": "Medium"
  },
  "history": []
}
```

### `GET /api/v1/health` & `GET /health`
* Cloud liveness and readiness probes returning system status and model readiness.

---

## 9. Project Directory Structure

```
Agro-vision/
├── package.json                   # Web dependencies (React, Vite, Tailwind, Supabase)
├── vite.config.ts                 # Vite bundler configuration
├── tailwind.config.js             # Tailwind theme & design tokens
├── supabase_schema.sql            # Complete database schema, RLS policies, triggers
├── AgroVision_AI_v1.0.apk         # Compiled Android release package (98 MB)
│
├── src/                           # React Web Application
│   ├── components/
│   │   ├── layout/                # Header, Navbar, Language Selectors
│   │   ├── upload/                # ImageUploader, CameraCapture, Quality Checker
│   │   ├── prediction/            # CropDiseaseCard, FertilizerCard, RecoveryCard, PDF Export
│   │   ├── history/               # HistoryPage, HistoryCard, Star Rating
│   │   ├── Chat.tsx               # Multilingual conversational interface
│   │   └── Translator.tsx         # Google Translate integration widget
│   ├── services/
│   │   ├── predictionService.ts   # Axios/Fetch client to FastAPI
│   │   ├── geminiService.ts       # Gemini 2.0 Flash prompt client
│   │   ├── fertilizerService.ts   # Offline fallback fertilizer dictionary
│   │   └── supabaseService.ts     # History logging and profile manager
│   ├── i18n/
│   │   ├── translations/          # en.ts, ta.ts, hi.ts, te.ts, ml.ts
│   │   └── LanguageContext.tsx    # Reactive language state provider
│   ├── types/index.ts             # TypeScript definitions
│   └── App.tsx                    # Main layout controller and view router
│
├── backend/                       # Python FastAPI Backend
│   ├── main.py                    # Entry point & lifespan model pre-warmer
│   ├── requirements.txt           # Python packages (fastapi, tensorflow, opencv, pillow)
│   ├── Dockerfile                 # Container specification
│   ├── render.yaml                # Render cloud deployment blueprint
│   ├── api/
│   │   ├── predict.py             # Image inference pipeline & recommendation engine
│   │   └── chat.py                # Gemini-powered agricultural chat router
│   └── model/
│       ├── crop_classifier.keras  # MobileNetV2 10-crop classifier
│       ├── labels.json            # 57-class metadata file
│       ├── leaf_validator.py      # OOD & Image quality guard
│       ├── model_loader.py        # Model loading & softmax pipeline
│       └── sub_models/            # 10 individual per-crop .keras models
│
└── agrovision_app/                # Flutter Mobile Application
    ├── pubspec.yaml               # Flutter dependencies (image_picker, supabase, tflite)
    ├── flutter_setup.ps1          # One-click Windows setup & build script
    └── lib/
        ├── main.dart              # Flutter application entry point
        ├── core/                  # Material 3 theme, localization strings, config
        ├── models/                # PredictionResult, HistoryEntry DTOs
        ├── services/              # ApiService, ImageService, DetectionService
        └── screens/               # Splash, Home, Scan, Result, History, Settings
```

---

## 10. How to Run Locally

### Running the Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate            # On Windows
pip install -r requirements.txt
python main.py
# Server runs on http://localhost:8000 (Docs at http://localhost:8000/docs)
```

### Running the Web App
```bash
npm install
npm run dev
# Web app runs on http://localhost:5173
```

### Running the Mobile App
```bash
cd agrovision_app
flutter pub get
flutter run
# Or build standalone APK:
flutter build apk --release
```

---

## 11. Security, Resilience & Ethical AI
* **Zero PII Exposure:** No camera photos or user identity data are transmitted to third-party ad networks.
* **Anon Key Architecture:** Client applications interact with Supabase using restricted anonymous keys governed strictly by Row Level Security policies.
* **Safe Agronomic Limits:** Agrochemical dosages are bound to certified agricultural extension standards to prevent chemical burning of crops or pesticide poisoning.
