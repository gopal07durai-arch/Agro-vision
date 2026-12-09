/**
 * fertilizerService.ts
 * Returns disease-based fertilizer recommendations.
 * No NPK/soil input required — recommendations are derived from the
 * detected disease only.
 *
 * To add new crops/diseases: add entries to the FERTILIZER_DB object.
 * The UI will render them automatically without any code changes.
 */

import type { FertilizerRecommendation } from '../types';

// ─── Database ─────────────────────────────────────────────────────────────────
// Keys: "Crop|Disease" (case-sensitive, match labels.json)

type FertilizerDB = Record<string, FertilizerRecommendation[]>;

const FERTILIZER_DB: FertilizerDB = {

  // ─── HEALTHY (all crops) ──────────────────────────────────────────────────
  'default|Healthy': [
    {
      name: 'Azospirillum + PSB Mix',
      type: 'Bio',
      dosage: '2 kg per acre',
      applicationMethod: 'Mix with compost; apply near root zone',
      frequency: 'Once before sowing, repeat after 30 days',
      benefits: ['Fixes atmospheric nitrogen', 'Improves phosphorus availability', 'Enhances root growth', 'Boosts plant immunity'],
      precautions: ['Do not mix with chemical fungicides', 'Apply in the evening or early morning', 'Keep away from direct sunlight'],
      icon: '🌿',
    },
    {
      name: 'Mycorrhizal Inoculant',
      type: 'Bio',
      dosage: '1 kg per acre',
      applicationMethod: 'Seed treatment or soil drench near roots',
      frequency: 'Once per crop season',
      benefits: ['Extends root system', 'Improves water absorption', 'Reduces transplant shock', 'Increases nutrient uptake'],
      precautions: ['Store in cool dry place', 'Use within 6 months of manufacture'],
      icon: '🍄',
    },
  ],

  // ─── TOMATO ───────────────────────────────────────────────────────────────
  'Tomato|Early Blight': [
    {
      name: 'Trichoderma viride',
      type: 'Bio',
      dosage: '4–5 g per kg seed / 2.5 kg per acre (soil drench)',
      applicationMethod: 'Dissolve in water; drench soil around base of plant',
      frequency: 'At transplanting and repeat every 21 days during humid weather',
      benefits: ['Controls Alternaria solani (early blight fungus)', 'Improves plant immunity', 'Promotes healthy root development', 'Safe for beneficial insects'],
      precautions: ['Avoid use within 48 hours of chemical fungicides', 'Apply in evening', 'Do not use in standing water'],
      icon: '🛡️',
    },
    {
      name: 'Mancozeb 75WP',
      type: 'Chemical',
      dosage: '2.5 g per litre of water',
      applicationMethod: 'Foliar spray; cover both sides of leaves thoroughly',
      frequency: 'Every 10–14 days; stop 7 days before harvest',
      benefits: ['Broad-spectrum fungicide', 'Rapid disease control', 'Prevents spore germination'],
      precautions: ['Wear gloves and mask during application', 'Do not spray near water bodies', 'Rotate with other fungicides to prevent resistance'],
      icon: '⚗️',
    },
  ],

  'Tomato|Late Blight': [
    {
      name: 'Pseudomonas fluorescens',
      type: 'Bio',
      dosage: '2.5 kg per acre in 200 L water',
      applicationMethod: 'Foliar spray every 10 days from early disease onset',
      frequency: 'Every 10 days for 3 applications',
      benefits: ['Induces systemic resistance', 'Suppresses Phytophthora infestans', 'Environment-friendly', 'Compatible with organic farming'],
      precautions: ['Store below 25°C', 'Apply in early morning or evening', 'Do not mix with bactericides'],
      icon: '🦠',
    },
    {
      name: 'Metalaxyl + Mancozeb (Ridomil Gold)',
      type: 'Chemical',
      dosage: '2 g per litre of water',
      applicationMethod: 'Foliar spray covering entire plant canopy',
      frequency: 'Every 7–10 days during heavy rainfall or high humidity',
      benefits: ['Systemic + contact action', 'Highly effective against late blight', 'Quick curative action'],
      precautions: ['Do not exceed 3 applications per season', 'PHI: 14 days before harvest', 'Use protective clothing'],
      icon: '⚗️',
    },
  ],

  'Tomato|Bacterial Spot': [
    {
      name: 'Copper Oxychloride 50WP',
      type: 'Chemical',
      dosage: '3 g per litre of water',
      applicationMethod: 'Foliar spray at first sign of symptoms',
      frequency: 'Every 7–10 days for 3 consecutive sprays',
      benefits: ['Effective against bacterial diseases', 'Protective action', 'Economical'],
      precautions: ['Avoid spraying during rain', 'Do not use in high temperatures (above 35°C)', 'PHI: 7 days'],
      icon: '🔵',
    },
    {
      name: 'Streptomycin Sulphate',
      type: 'Chemical',
      dosage: '1 g per litre of water (combine with copper)',
      applicationMethod: 'Mix with copper oxychloride and spray foliarly',
      frequency: 'Every 10 days, max 2 applications',
      benefits: ['Antibiotic action against bacteria', 'Rapid knockdown', 'Effective in wet conditions'],
      precautions: ['Use only when bacterial spot is confirmed', 'Avoid resistance build-up by limiting use', 'Wear full protection'],
      icon: '💊',
    },
  ],

  'Tomato|Leaf Mold': [
    {
      name: 'Neem Oil (3%)',
      type: 'Organic',
      dosage: '5 ml neem oil + 2 ml soap per litre water',
      applicationMethod: 'Foliar spray targeting undersides of leaves',
      frequency: 'Every 7 days for 4 weeks',
      benefits: ['Controls fungal pathogens', 'Repels whitefly (secondary vector)', 'Biodegradable and safe'],
      precautions: ['Apply early morning or evening', 'Shake well before use', 'Do not spray on flowering plants in strong sunlight'],
      icon: '🌿',
    },
  ],

  'Tomato|Septoria Leaf Spot': [
    {
      name: 'Chlorothalonil 75WP',
      type: 'Chemical',
      dosage: '2 g per litre of water',
      applicationMethod: 'Foliar spray, starting at first symptom appearance',
      frequency: 'Every 7–10 days; max 4 applications per season',
      benefits: ['Preventive and curative action', 'Protects healthy tissue', 'Broad-spectrum fungicide'],
      precautions: ['PHI: 7 days', 'Wear gloves and mask', 'Rotate chemistry class to prevent resistance'],
      icon: '⚗️',
    },
  ],

  'Tomato|Spider Mites': [
    {
      name: 'Verticillium lecanii (Biopesticide)',
      type: 'Bio',
      dosage: '2.5 kg per acre in 200 L water',
      applicationMethod: 'Foliar spray targeting mite colonies on leaf undersides',
      frequency: 'Every 7 days for 3 applications',
      benefits: ['Myco-insecticide targets mites and whitefly', 'Safe for bees', 'No resistance development'],
      precautions: ['Apply in high humidity conditions (>80%)', 'Do not mix with fungicides', 'Use fresh preparation'],
      icon: '🕷️',
    },
    {
      name: 'Abamectin 1.8% EC',
      type: 'Chemical',
      dosage: '1.5 ml per litre of water',
      applicationMethod: 'High-volume spray targeting leaf undersides',
      frequency: 'Twice with 7-day interval',
      benefits: ['Highly effective miticide', 'Acts on nervous system of mites', 'Long residual activity'],
      precautions: ['Highly toxic to fish and bees — keep away from water', 'PHI: 7 days', 'Rotate with different MOA'],
      icon: '⚗️',
    },
  ],

  'Tomato|Yellow Leaf Curl Virus': [
    {
      name: 'Imidacloprid 17.8% SL (Vector Control)',
      type: 'Chemical',
      dosage: '0.5 ml per litre of water',
      applicationMethod: 'Foliar spray to control whitefly vector; soil drench for seedlings',
      frequency: 'At transplanting + 21 days later; repeat if whitefly pressure high',
      benefits: ['Controls whitefly (TYLCV vector)', 'Systemic action', 'Reduces virus spread'],
      precautions: ['Do not use near pollinator activity', 'PHI: 14 days', 'Remove severely infected plants'],
      icon: '🚫',
    },
    {
      name: 'Neem Seed Kernel Extract (NSKE 5%)',
      type: 'Organic',
      dosage: '50 g NSKE in 1 L water; filter and spray',
      applicationMethod: 'Foliar spray targeting whitefly adults and nymphs',
      frequency: 'Every 5–7 days during vector peak activity',
      benefits: ['Repels whitefly naturally', 'No chemical residues', 'Safe for humans and environment'],
      precautions: ['Prepare fresh; use within 8 hours', 'Apply in evening', 'Combine with yellow sticky traps'],
      icon: '🌿',
    },
  ],

  'Tomato|Mosaic Virus': [
    {
      name: 'Potassium Silicate (Si)',
      type: 'Organic',
      dosage: '2 g per litre of water',
      applicationMethod: 'Foliar spray to strengthen cell walls',
      frequency: 'Weekly for 4 weeks after detection',
      benefits: ['Strengthens plant defense', 'Reduces viral symptom severity', 'Improves stress tolerance'],
      precautions: ['No direct cure for virus — management only', 'Remove heavily infected plants', 'Disinfect tools with 1% bleach'],
      icon: '💎',
    },
  ],

  'Tomato|Target Spot': [
    {
      name: 'Azoxystrobin 23% SC',
      type: 'Chemical',
      dosage: '1 ml per litre of water',
      applicationMethod: 'Foliar spray at disease onset',
      frequency: 'Every 14 days; max 3 applications',
      benefits: ['Systemic strobilurin fungicide', 'Prevents and cures target spot', 'Long protection duration'],
      precautions: ['Limit to 3 sprays to avoid resistance', 'PHI: 7 days', 'Do not apply during heat of day'],
      icon: '🎯',
    },
  ],

  // ─── PADDY / RICE ─────────────────────────────────────────────────────────
  'Paddy|Leaf Blight': [
    {
      name: 'Pseudomonas fluorescens',
      type: 'Bio',
      dosage: '2.5 kg per acre in 500 L water',
      applicationMethod: 'Foliar spray; wet all plant surfaces',
      frequency: 'At tillering and panicle initiation stages',
      benefits: ['Controls Xanthomonas oryzae (BLB bacteria)', 'Boosts systemic resistance', 'Safe for aquatic ecosystem'],
      precautions: ['Apply in morning', 'Do not mix with copper-based fungicides', 'Use fresh culture'],
      icon: '🌾',
    },
    {
      name: 'Validamycin 3% L',
      type: 'Chemical',
      dosage: '2 ml per litre of water',
      applicationMethod: 'Foliar spray ensuring good coverage of leaves',
      frequency: 'Twice at 10-day intervals from early infection',
      benefits: ['Systemic action', 'Very effective against BLB and sheath blight', 'Low mammalian toxicity'],
      precautions: ['Avoid spraying during flowering', 'PHI: 14 days', 'Apply in calm weather'],
      icon: '⚗️',
    },
  ],

  'Paddy|Leaf Blast': [
    {
      name: 'Tricyclazole 75WP',
      type: 'Chemical',
      dosage: '0.6 g per litre of water',
      applicationMethod: 'Foliar spray at first sign of blast lesions',
      frequency: 'Preventive: at tillering; Curative: repeat after 10 days',
      benefits: ['Highly specific blast fungicide', 'Melanin biosynthesis inhibitor', 'Long lasting protection'],
      precautions: ['Do not exceed 2 applications', 'PHI: 14 days', 'Wear full protective equipment'],
      icon: '💊',
    },
    {
      name: 'Isoprothiolane 40% EC',
      type: 'Chemical',
      dosage: '1.5 ml per litre of water',
      applicationMethod: 'Foliar spray or granule application in flood water',
      frequency: 'At booting stage and panicle emergence',
      benefits: ['Also controls sheath blight', 'Systemic activity', 'Enhances grain filling'],
      precautions: ['Do not drain water after granule application for 7 days', 'PHI: 21 days'],
      icon: '⚗️',
    },
  ],

  'Paddy|Brown Spot': [
    {
      name: 'Edifenphos (Hinosan) 50% EC',
      type: 'Chemical',
      dosage: '1 ml per litre of water',
      applicationMethod: 'Foliar spray at tillering and heading',
      frequency: 'Two sprays: at tillering and heading stages',
      benefits: ['Effective against Helminthosporium', 'Systemic action', 'Also suppresses blast'],
      precautions: ['PHI: 14 days', 'Highly toxic to fish — avoid aquatic contamination', 'Wear full protection'],
      icon: '⚗️',
    },
    {
      name: 'Potassium Silicate',
      type: 'Organic',
      dosage: '2 g per litre, as foliar spray',
      applicationMethod: 'Apply preventively to build cell-wall resistance',
      frequency: 'Monthly from 30 DAT',
      benefits: ['Strengthens leaf tissues', 'Reduces brown spot severity', 'Improves grain quality'],
      precautions: ['Do not mix with acidic solutions', 'Use silicon-deficient soil analysis to confirm need'],
      icon: '💎',
    },
  ],

  'Paddy|Sheath Blight': [
    {
      name: 'Trichoderma harzianum',
      type: 'Bio',
      dosage: '2.5 kg per acre mixed with 50 kg FYM',
      applicationMethod: 'Soil application near root zone before transplanting',
      frequency: 'One basal application + one at 30 DAT',
      benefits: ['Suppresses Rhizoctonia solani', 'Improves soil health', 'Reduces chemical dependency'],
      precautions: ['Do not use with chemical fungicides for 7 days', 'Keep in cool, dry storage'],
      icon: '🛡️',
    },
    {
      name: 'Hexaconazole 5% EC',
      type: 'Chemical',
      dosage: '2 ml per litre of water',
      applicationMethod: 'Foliar spray targeting leaf sheath (basal region)',
      frequency: 'At tillering and at panicle initiation (2 sprays)',
      benefits: ['Triazole fungicide; systemic action', 'Effective against sheath blight', 'Also controls false smut'],
      precautions: ['PHI: 14 days', 'Phytotoxic at high doses', 'Rotate with different chemistry'],
      icon: '⚗️',
    },
  ],

  // ─── WHEAT ────────────────────────────────────────────────────────────────
  'Wheat|Leaf Rust': [
    {
      name: 'Propiconazole 25% EC',
      type: 'Chemical',
      dosage: '1 ml per litre of water',
      applicationMethod: 'Foliar spray at first pustule appearance',
      frequency: 'Two sprays: at flag leaf emergence and heading',
      benefits: ['Triazole; systemic action against rusts', 'Prevents uredospore germination', 'Long-lasting protection'],
      precautions: ['PHI: 14 days', 'Do not apply at grain filling', 'Wear gloves and mask'],
      icon: '⚗️',
    },
  ],

  'Wheat|Loose Smut': [
    {
      name: 'Carboxin + Thiram (Vitavax Power)',
      type: 'Chemical',
      dosage: '2.5 g per kg seed',
      applicationMethod: 'Seed treatment before sowing',
      frequency: 'Once — at sowing time only',
      benefits: ['Kills Ustilago tritici in seed embryo', 'Systemic + contact action', 'Cost-effective prevention'],
      precautions: ['Treat seeds in shade', 'Do not consume treated seeds', 'Wash hands after handling'],
      icon: '🌱',
    },
  ],

  'Wheat|Crown Root Rot': [
    {
      name: 'Trichoderma viride + FYM',
      type: 'Bio',
      dosage: '2.5 kg Trichoderma per acre + 50 kg FYM',
      applicationMethod: 'Mix and apply in soil before sowing',
      frequency: 'One application before sowing; repeat at 30 DAS',
      benefits: ['Suppresses Fusarium and Bipolaris', 'Improves root health', 'Long-term soil health benefit'],
      precautions: ['Do not mix with chemical fungicides', 'Store in cool location'],
      icon: '🛡️',
    },
  ],

  // ─── SUGARCANE ────────────────────────────────────────────────────────────
  'Sugarcane|Red Rot': [
    {
      name: 'Carbendazim 50WP',
      type: 'Chemical',
      dosage: '1 g per litre; soak setts for 1 hour',
      applicationMethod: 'Sett treatment by soaking before planting',
      frequency: 'Once before planting; remove infected stalks immediately',
      benefits: ['Controls Colletotrichum falcatum', 'Systemic seed treatment', 'Prevents field spread'],
      precautions: ['Destroy infected ratoons', 'Do not plant infected material', 'PHI: 30 days in soil'],
      icon: '🔴',
    },
  ],

  'Sugarcane|Red Rust': [
    {
      name: 'Hexaconazole 5% SC',
      type: 'Chemical',
      dosage: '2 ml per litre of water',
      applicationMethod: 'Foliar spray at first rust pustule appearance',
      frequency: 'Two sprays: 10 days apart',
      benefits: ['Effective against Puccinia erianthi', 'Curative and preventive action', 'Good rainfastness'],
      precautions: ['Do not harvest for 14 days after spray', 'Use in calm, dry weather'],
      icon: '🟠',
    },
  ],

  // ─── COTTON ───────────────────────────────────────────────────────────────
  'Cotton|Bacterial Blight': [
    {
      name: 'Streptomycin + Copper Oxychloride',
      type: 'Chemical',
      dosage: 'Streptomycin 0.01% + Copper 0.3%',
      applicationMethod: 'Foliar spray beginning at boll formation',
      frequency: 'Every 10 days, max 3 sprays',
      benefits: ['Combined antibacterial action', 'Protects lint quality', 'Reduces angular leaf spot spread'],
      precautions: ['Limit streptomycin use to prevent resistance', 'Wear PPE', 'PHI: 14 days'],
      icon: '🌿',
    },
  ],

  'Cotton|Aphids': [
    {
      name: 'Chrysoperla carnea (Bioagent)',
      type: 'Bio',
      dosage: '50,000 eggs per acre',
      applicationMethod: 'Release in field during evening; target aphid colonies',
      frequency: 'Release twice — 10 days apart at aphid peak',
      benefits: ['Natural predator; no residues', 'Safe for all beneficial insects', 'Reduces chemical use'],
      precautions: ['Do not spray insecticides 7 days before or after release', 'Release in evening or early morning'],
      icon: '🦗',
    },
    {
      name: 'Imidacloprid 17.8% SL',
      type: 'Chemical',
      dosage: '0.5 ml per litre of water',
      applicationMethod: 'Foliar spray targeting aphid colonies on underside of leaves',
      frequency: 'Once; repeat if population rebounds after 14 days',
      benefits: ['Systemic neonicotinoid', 'Rapid knockdown', 'Long residual protection'],
      precautions: ['Restrict to 1 spray per season', 'Highly toxic to bees — avoid during flowering', 'PHI: 7 days'],
      icon: '⚗️',
    },
  ],

  'Cotton|Army Worm': [
    {
      name: 'Bacillus thuringiensis (Bt) 5% WP',
      type: 'Bio',
      dosage: '1.5 g per litre of water',
      applicationMethod: 'Foliar spray targeting young larvae; target leaf surface where feeding occurs',
      frequency: 'Every 5–7 days while infestation is active',
      benefits: ['Species-specific biopesticide', 'No resistance build-up', 'Safe for natural enemies'],
      precautions: ['Use fresh batch; check viability', 'Apply in morning or evening', 'Ineffective against large larvae'],
      icon: '🦋',
    },
  ],

  'Cotton|Target Spot': [
    {
      name: 'Fluxapyroxad 250 SC',
      type: 'Chemical',
      dosage: '0.5 ml per litre of water',
      applicationMethod: 'Foliar spray at boll formation stage',
      frequency: 'Two sprays: 14 days apart',
      benefits: ['SDHI fungicide; broad spectrum', 'Long protection period', 'Preserves yield potential'],
      precautions: ['PHI: 14 days', 'Rotate with non-SDHI chemistry', 'Wear full PPE'],
      icon: '🎯',
    },
  ],

  // ─── GROUNDNUT ────────────────────────────────────────────────────────────
  'Groundnut|Leaf Spot': [
    {
      name: 'Carbendazim 50WP',
      type: 'Chemical',
      dosage: '1 g per litre of water',
      applicationMethod: 'Foliar spray at 30 DAS and at podding stage',
      frequency: 'Every 21 days from pod formation',
      benefits: ['Controls Cercospora arachidicola', 'Systemic protection', 'Improves pod quality'],
      precautions: ['PHI: 7 days', 'Do not exceed 3 sprays', 'Wear gloves'],
      icon: '🥜',
    },
  ],

  'Groundnut|Late Leaf Spot': [
    {
      name: 'Chlorothalonil 75WP',
      type: 'Chemical',
      dosage: '2 g per litre of water',
      applicationMethod: 'Foliar spray with even coverage on leaves',
      frequency: 'Every 10–14 days from 40 DAS',
      benefits: ['Broad-spectrum protective fungicide', 'Controls both early and late leaf spot', 'Economical'],
      precautions: ['PHI: 7 days', 'Wear mask — may cause respiratory irritation', 'Do not exceed 4 applications'],
      icon: '⚗️',
    },
  ],

  'Groundnut|Rust': [
    {
      name: 'Propiconazole 25% EC',
      type: 'Chemical',
      dosage: '1 ml per litre of water',
      applicationMethod: 'Foliar spray at first pustule appearance',
      frequency: 'Two sprays: 10–14 days apart',
      benefits: ['Systemic triazole', 'Highly effective against Puccinia arachidis', 'Improves pod yield'],
      precautions: ['PHI: 14 days', 'Use during dry weather', 'Rotate with mancozeb'],
      icon: '⚗️',
    },
  ],

  'Groundnut|Nutrition Deficiency': [
    {
      name: 'Micronutrient Mix (Fe, Zn, B)',
      type: 'Organic',
      dosage: '5 g per litre of water',
      applicationMethod: 'Foliar spray during early vegetative stage; ensure thorough leaf coverage',
      frequency: 'Every 14 days for 2 applications; repeat if yellowing persists',
      benefits: [
        'Corrects iron, zinc, and boron deficiencies',
        'Restores healthy green leaf colour within 7–10 days',
        'Improves pod fill and oil content',
        'Boosts photosynthesis efficiency',
      ],
      precautions: [
        'Apply in early morning or late evening',
        'Do not mix with phosphate-based fertilizers',
        'Use chelated micronutrient forms for better absorption',
        'Get soil test to confirm deficiency before applying',
      ],
      icon: '🌿',
    },
    {
      name: 'Ferrous Sulphate (FeSO₄)',
      type: 'Chemical',
      dosage: '5 g per litre of water for foliar spray; 25 kg per acre soil application',
      applicationMethod: 'Foliar spray for quick uptake; soil application for season-long correction',
      frequency: 'Foliar: twice at 15-day intervals; Soil: once before sowing',
      benefits: ['Corrects iron-deficiency chlorosis', 'Economical and widely available', 'Quick visual response'],
      precautions: ['Acidic; avoid contact with skin and eyes', 'Do not spray on hot sunny days', 'Mix with equal amount of lime for soil application'],
      icon: '⚗️',
    },
  ],

  // ─── SUNFLOWER ────────────────────────────────────────────────────────────

  'Sunflower|Downy Mildew': [
    {
      name: 'Metalaxyl 35% SD (Seed Treatment)',
      type: 'Chemical',
      dosage: '6 g per kg seed',
      applicationMethod: 'Dry seed treatment before sowing',
      frequency: 'Once at seed treatment stage',
      benefits: ['Prevents systemic downy mildew infection', 'Long-lasting seed protection', 'Cost-effective'],
      precautions: ['Do not consume treated seed', 'Apply in well-ventilated area'],
      icon: '🌻',
    },
    {
      name: 'Fosetyl-Al 80WP',
      type: 'Chemical',
      dosage: '2.5 g per litre of water',
      applicationMethod: 'Foliar spray at cotyledon and 4-leaf stage',
      frequency: 'Two sprays: 7–10 days apart',
      benefits: ['Systemic phosphonate; moves upward and downward', 'Effective against downy mildew in field'],
      precautions: ['PHI: 14 days', 'Rotate with different chemistry'],
      icon: '⚗️',
    },
  ],

  'Sunflower|Alternaria Leaf Spot': [
    {
      name: 'Mancozeb 75WP',
      type: 'Chemical',
      dosage: '2 g per litre of water',
      applicationMethod: 'Foliar spray covering both sides of leaves',
      frequency: 'At bud initiation and at head formation; every 10–14 days',
      benefits: ['Multi-site fungicide; low resistance risk', 'Broad-spectrum protection', 'Economical'],
      precautions: ['PHI: 7 days', 'Wear mask — manganese toxicity concern at high doses'],
      icon: '⚗️',
    },
  ],

  // ─── EGGPLANT ─────────────────────────────────────────────────────────────
  'Eggplant|Wilt Disease': [
    {
      name: 'Trichoderma viride + Pseudomonas fluorescens',
      type: 'Bio',
      dosage: '2.5 kg each per acre in 50 kg compost',
      applicationMethod: 'Mix and apply in soil; drench root zone at transplanting',
      frequency: 'At transplanting + 21 DAS',
      benefits: ['Suppresses Fusarium and Ralstonia wilt', 'Improves soil microbial balance', 'Long-lasting effect'],
      precautions: ['Avoid use with chemical fungicides for 7 days', 'Remove wilted plants before application'],
      icon: '🍆',
    },
  ],

  'Eggplant|Leaf Spot': [
    {
      name: 'Copper Hydroxide 77WP',
      type: 'Chemical',
      dosage: '2.5 g per litre of water',
      applicationMethod: 'Foliar spray with good canopy coverage',
      frequency: 'Every 10 days during wet/rainy season',
      benefits: ['Broad-spectrum bactericide/fungicide', 'Protects from Cercospora leaf spot', 'Good rainfastness'],
      precautions: ['Phytotoxic in cool wet weather — test on few plants first', 'PHI: 7 days'],
      icon: '🔵',
    },
  ],

  'Eggplant|Mosaic Virus': [
    {
      name: 'Imidacloprid (Vector Control)',
      type: 'Chemical',
      dosage: '0.5 ml per litre of water',
      applicationMethod: 'Foliar spray targeting aphid/thrips vectors',
      frequency: 'At first vector detection; repeat after 14 days',
      benefits: ['Controls virus-spreading insects', 'Systemic protection', 'Reduces virus spread in field'],
      precautions: ['No direct cure for virus — vector management only', 'PHI: 7 days', 'Remove infected plants'],
      icon: '🔴',
    },
  ],

  // ─── BLACKGRAM ────────────────────────────────────────────────────────────
  'Blackgram|Yellow Mosaic': [
    {
      name: 'Thiamethoxam 25WG',
      type: 'Chemical',
      dosage: '0.5 g per litre of water (for whitefly vector control)',
      applicationMethod: 'Foliar spray targeting whitefly adults',
      frequency: 'Every 10 days; max 2 applications',
      benefits: ['Controls whitefly (YMIV vector)', 'Systemic and rapid action', 'Reduces further spread'],
      precautions: ['Remove and destroy infected plants', 'Use resistant varieties for next crop', 'PHI: 7 days'],
      icon: '🟡',
    },
  ],

  'Blackgram|Powdery Mildew': [
    {
      name: 'Sulphur 80WP (Wettable Sulphur)',
      type: 'Organic',
      dosage: '3 g per litre of water',
      applicationMethod: 'Foliar spray covering all plant surfaces',
      frequency: 'Every 7–10 days during dry weather; max 4 applications',
      benefits: ['Effective against powdery mildew', 'Organic approved', 'Also controls mites'],
      precautions: ['Do not spray in temperatures above 35°C — risk of phytotoxicity', 'PHI: 7 days'],
      icon: '⚪',
    },
  ],

  'Blackgram|Anthracnose': [
    {
      name: 'Carbendazim 50WP',
      type: 'Chemical',
      dosage: '1 g per litre of water',
      applicationMethod: 'Foliar spray at first anthracnose lesion appearance',
      frequency: 'Two sprays: 7–10 days apart',
      benefits: ['Systemic control of Colletotrichum', 'Protects pods and seeds', 'Fast acting'],
      precautions: ['PHI: 7 days', 'Rotate with mancozeb', 'Use disease-free seed for next season'],
      icon: '🫘',
    },
  ],

  // ─── TURMERIC ─────────────────────────────────────────────────────────────
  'Turmeric|Leaf Blotch': [
    {
      name: 'Mancozeb 75WP',
      type: 'Chemical',
      dosage: '2 g per litre of water',
      applicationMethod: 'Foliar spray covering all leaf surfaces',
      frequency: 'Every 21 days during growing season',
      benefits: ['Controls Taphrina maculans', 'Broad-spectrum protection', 'Economical'],
      precautions: ['PHI: 7 days', 'Wear mask', 'Do not spray near harvest'],
      icon: '🟡',
    },
  ],

  'Turmeric|Rhizome Disease': [
    {
      name: 'Trichoderma viride (Rhizome Treatment)',
      type: 'Bio',
      dosage: '4 g per kg rhizome + 10 g per kg soil',
      applicationMethod: 'Treat rhizomes before planting; mix in soil application',
      frequency: 'Once at planting; repeat soil drench at 30 DAP',
      benefits: ['Suppresses Pythium and Fusarium wilt', 'Improves rhizome quality', 'Sustainable solution'],
      precautions: ['Use fresh Trichoderma culture', 'Do not mix with chemical fungicides'],
      icon: '🛡️',
    },
    {
      name: 'Metalaxyl 35% SD',
      type: 'Chemical',
      dosage: '6 g per kg rhizome (seed treatment)',
      applicationMethod: 'Dust rhizomes before planting',
      frequency: 'Once at planting',
      benefits: ['Systemic fungicide; controls Pythium aphanidermatum', 'High efficacy against root rot'],
      precautions: ['Use only as seed treatment', 'Wear gloves', 'Store treated rhizomes separately'],
      icon: '⚗️',
    },
  ],
};

// ─── Multilingual Localization for Fertilizer Recommendations ──────────────────

// Common phrase maps across Indian languages
const DOSAGE_PHRASES: Record<string, Record<string, string>> = {
  'per acre': {
    ta: 'ஏக்கருக்கு', hi: 'प्रति एकड़', te: 'ఎకరాకు', kn: 'ಎಕರೆಗೆ', bn: 'প্রতি একরে',
    ml: 'ഏക്കറിന്', mr: 'प्रति एकरी', gu: 'એકર દીઠ', pa: 'ਪ੍ਰਤੀ ਏਕੜ', or: 'ଏକର ପିଛା',
    as: 'প্ৰতি একৰত', ur: 'فی ایکڑ', sa: 'प्रति एकरम्', ne: 'प्रति एकड'
  },
  'per litre of water': {
    ta: 'ஒரு லிட்டர் தண்ணீருக்கு', hi: 'प्रति लीटर पानी', te: 'లీటరు నీటికి', kn: 'ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ', bn: 'প্রতি লিটার পানিতে',
    ml: 'ഒരു ലിറ്റർ വെള്ളത്തിന്', mr: 'प्रति लिटर पाण्यात', gu: 'પ્રતિ લિટર પાણીમાં', pa: 'ਪ੍ਰਤੀ ਲੀਟਰ ਪਾਣੀ', or: 'ଲିଟର ପିଛା ପାଣିରେ',
    as: 'প্ৰতি লিটাৰ পানীত', ur: 'فی لیٹر پانی', sa: 'प्रति लिटर जलम्', ne: 'प्रति लिटर पानी'
  },
  'per litre': {
    ta: 'ஒரு லிட்டருக்கு', hi: 'प्रति लीटर', te: 'లీటరుకు', kn: 'ಪ್ರತಿ ಲೀಟರ್‌ಗೆ', bn: 'প্রতি লিটারে',
    ml: 'ഒരു ലിറ്ററിന്', mr: 'प्रति लिटर', gu: 'પ્રતિ લિટર', pa: 'ਪ੍ਰਤੀ ਲੀਟਰ', or: 'ଲିଟର ପିଛା',
    as: 'প্ৰতি লিটাৰত', ur: 'فی لیٹر', sa: 'प्रति लिटर', ne: 'प्रति लिटर'
  },
  'per kg seed': {
    ta: 'ஒரு கிலோ விதைக்கு', hi: 'प्रति किग्रा बीज', te: 'కిలో విత్తనానికి', kn: 'ಪ್ರತಿ ಕೆಜಿ ಬೀಜಕ್ಕೆ', bn: 'প্রতি কেজি বীজে',
    ml: 'ഒരു കിലോഗ്രാം വിത്തിന്', mr: 'प्रति किलो बियाणे', gu: 'કિલો બીજ દીઠ', pa: 'ਪ੍ਰਤੀ ਕਿਲੋ ਬੀਜ', or: 'କିଲୋ ପିଛା ବିହନ',
    as: 'প্ৰতি কেজি বীজত', ur: 'فی کلو بیج', sa: 'प्रति किग्रा बीजम्', ne: 'प्रति केजी बीउ'
  },
  'in 200 L water': {
    ta: '200 லிட்டர் தண்ணீரில்', hi: '200 लीटर पानी में', te: '200 లీటర్ల నీటిలో', kn: '200 ಲೀಟರ್ ನೀರಿನಲ್ಲಿ', bn: '২০০ লিটার পানিতে',
    ml: '200 ലിറ്റർ വെള്ളത്തിൽ', mr: '२०० लिटर पाण्यात', gu: '૨૦૦ લિટર પાણીમાં', pa: '200 ਲੀਟਰ ਪਾਣੀ ਵਿੱਚ', or: '୨୦୦ ଲିଟର ପାଣିରେ',
    as: '২০০ লিটাৰ পানীত', ur: '200 لیٹر پانی میں', sa: '२०० लिटर जले', ne: '२०० लिटर पानीमा'
  },
  '(soil drench)': {
    ta: '(மண்ணில் ஊற்றுதல்)', hi: '(जड़ों में डालना)', te: '(మట్టిలో వేయడం)', kn: '(ಮಣ್ಣಿಗೆ ಸುರಿಯುವುದು)', bn: '(মাটিতে প্রয়োগ)',
    ml: '(മണ്ണിൽ ഒഴിക്കുന്നത്)', mr: '(मातीत ओतणे)', gu: '(જમીનમાં આપવું)', pa: '(ਮਿੱਟੀ ਵਿੱਚ ਪਾਉਣਾ)', or: '(ମାଟିରେ ପ୍ରୟୋଗ)',
    as: '(মাটিত প্ৰয়োগ)', ur: '(مٹی میں ترسیل)', sa: '(मृत्तिकासिंचनम्)', ne: '(माटोमा हाल्ने)'
  }
};

const FREQ_PHRASES: Record<string, Record<string, string>> = {
  'Once before sowing': {
    ta: 'விதைப்பதற்கு முன் ஒருமுறை', hi: 'बुवाई से पहले एक बार', te: 'విత్తే ముందు ఒకసారి', kn: 'ಬಿತ್ತನೆಗೆ ಮುನ್ನ ಒಮ್ಮೆ', bn: 'বপনের আগে একবার',
    ml: 'വിതയ്ക്കുന്നതിന് മുൻപ് ഒരു തവണ', mr: 'पेरणीपूर्वी एकदा', gu: 'વાવણી પહેલાં એકવાર', pa: 'ਬਿਜਾਈ ਤੋਂ ਪਹਿਲਾਂ ਇੱਕ ਵਾਰ', or: 'ବୁଣିବା ପୂର୍ବରୁ ଥରେ',
    as: 'সিঁচাৰ আগতে এবাৰ', ur: 'بوائی سے پہلے ایک بار', sa: 'वपनात् पूर्वम् सकृत्', ne: 'छर्नु अघि एक पटक'
  },
  'repeat after 30 days': {
    ta: '30 நாட்களுக்குப் பின் மீண்டும்', hi: '30 दिनों के बाद पुनः', te: '30 రోజుల తర్వాత మళ్లీ', kn: '30 ದಿನಗಳ ನಂತರ ಪುನರಾವರ್ತಿಸಿ', bn: '৩০ দিন পর পুনরায়',
    ml: '30 ദിവസത്തിനു ശേഷം വീണ്ടും', mr: '३० दिवसांनंतर पुन्हा', gu: '૩૦ દિવસ પછી ફરીથી', pa: '30 ਦਿਨਾਂ ਬਾਅਦ ਦੁਬਾਰਾ', or: '୩୦ ଦିନ ପରେ ପୁନର୍ବାର',
    as: '৩০ দিনৰ পিছত পুনৰ', ur: '30 دن بعد دوبارہ', sa: 'त्रिंशत् दिनेभ्यः परम् पुनः', ne: '३० दिनपछि पुनः'
  },
  'Every 10–14 days': {
    ta: '10–14 நாட்களுக்கு ஒருமுறை', hi: '10–14 दिनों में एक बार', te: '10–14 రోజులకు ఒకసారి', kn: '10–14 ದಿನಗಳಿಗೊಮ್ಮೆ', bn: '১০–১৪ দিন অন্তর',
    ml: '10–14 ദിവസത്തിലൊരിക്കൽ', mr: '१०–१४ दिवसांनी एकदा', gu: '૧૦–૧૪ દિવસમાં એકવાર', pa: '10–14 ਦਿਨਾਂ ਵਿੱਚ ਇੱਕ ਵਾਰ', or: '୧୦–୧୪ ଦିନ ବ୍ୟବଧାନରେ',
    as: '১০–১৪ দিনৰ মূৰে মূৰে', ur: 'ہر 10 سے 14 دن بعد', sa: 'प्रति १०-१४ दिनेषु', ne: 'हरेक १०–१४ दिनमा'
  },
  'Every 7–10 days': {
    ta: '7–10 நாட்களுக்கு ஒருமுறை', hi: '7–10 दिनों में एक बार', te: '7–10 రోజులకు ఒకసారి', kn: '7–10 ದಿನಗಳಿಗೊಮ್ಮೆ', bn: '৭–১০ দিন অন্তর',
    ml: '7–10 ദിവസത്തിലൊരിക്കൽ', mr: '७–१० दिवसांनी एकदा', gu: '૭–૧૦ દિવસમાં એકવાર', pa: '7–10 ਦਿਨਾਂ ਵਿੱਚ ਇੱਕ ਵਾਰ', or: '୭–୧୦ ଦିନ ବ୍ୟବଧାନରେ',
    as: '৭–১০ দিনৰ মূৰে মূৰে', ur: 'ہر 7 سے 10 دن بعد', sa: 'प्रति ७-१० दिनेषु', ne: 'हरेक ७–१० दिनमा'
  },
  'Every 21 days': {
    ta: '21 நாட்களுக்கு ஒருமுறை', hi: '21 दिनों में एक बार', te: '21 రోజులకు ఒకసారి', kn: '21 ದಿನಗಳಿಗೊಮ್ಮೆ', bn: '২১ দিন অন্তর',
    ml: '21 ദിവസത്തിലൊരിക്കൽ', mr: '२१ दिवसांनी एकदा', gu: '૨૧ દિવસમાં એકવાર', pa: '21 ਦਿਨਾਂ ਵਿੱਚ ਇੱਕ ਵਾਰ', or: '୨୧ ଦିନ ବ୍ୟବଧାନରେ',
    as: '২১ দিনৰ মূৰে মূৰে', ur: 'ہر 21 دن بعد', sa: 'प्रति २१ दिनेषु', ne: 'हरेक २१ दिनमा'
  },
  'Once per crop season': {
    ta: 'பயிர் பருவத்திற்கு ஒருமுறை', hi: 'फसल चक्र में एक बार', te: 'పంట కాలంలో ఒకసారి', kn: 'ಬೆಳೆ ಹಂಗಾಮಿನಲ್ಲಿ ಒಮ್ಮೆ', bn: 'ফসল মৌসুমে একবার',
    ml: 'വിളവെടുപ്പ് കാലത്ത് ഒരു തവണ', mr: 'पिकाच्या हंगामात एकदा', gu: 'પાકની ઋતુમાં એકવાર', pa: 'ਫਸਲ ਦੇ ਸੀਜ਼ਨ ਵਿੱਚ ਇੱਕ ਵਾਰ', or: 'ଫସଲ ଋତୁରେ ଥରେ',
    as: 'শস্য ঋতুত এবাৰ', ur: 'فصل کے سیزن میں ایک بار', sa: 'प्रति सस्यकालम् सकृत्', ne: 'प्रति बाली मौसममा एक पटक'
  },
  'stop 7 days before harvest': {
    ta: 'அறுவடைக்கு 7 நாட்களுக்கு முன் நிறுத்தவும்', hi: 'कटाई से 7 दिन पहले बंद करें', te: 'కోతకు 7 రోజుల ముందు ఆపండి', kn: 'ಕೊಯ್ಲಿಗೆ 7 ದಿನ ಮುಂಚಿತವಾಗಿ ನಿಲ್ಲಿಸಿ', bn: 'ফসল তোলার ৭ দিন আগে বন্ধ করুন',
    ml: 'വിളവെടുപ്പിന് 7 ദിവസം മുൻപ് നിർത്തുക', mr: 'कापणीपूर्वी ७ दिवस थांबवा', gu: 'લણણીના ૭ દિવસ પહેલાં બંધ કરો', pa: 'ਵਾਢੀ ਤੋਂ 7 ਦਿਨ ਪਹਿਲਾਂ ਬੰਦ ਕਰੋ', or: 'ଅମଳର ୭ ଦିନ ପୂର୍ବରୁ ବନ୍ଦ କରନ୍ତୁ',
    as: 'চপোৱাৰ ৭ দিন আগতে বন্ধ কৰক', ur: 'کٹائی سے 7 دن پہلے روک دیں', sa: 'लवनात् ७ दिनानि पूर्वम् स्थगयतु', ne: 'बाली काट्नु भन्दा ७ दिन अघि रोक्नुहोस्'
  }
};

const COMMON_BENEFITS: Record<string, Record<string, string>> = {
  'Fixes atmospheric nitrogen': {
    ta: 'வளிமண்டல நைட்ரஜனை நிலைநிறுத்துகிறது', hi: 'वायुमंडलीय नाइट्रोजन को स्थिर करता है', te: 'వాతావరణ నత్రజనిని స్థిరీకరిస్తుంది', kn: 'ವಾತಾವರಣದ ಸಾರಜನಕವನ್ನು ಸ್ಥಿರಗೊಳಿಸುತ್ತದೆ', bn: 'বায়ুমণ্ডলীয় নাইট্রোজেন সংবন্ধন করে', ml: 'വായുമണ്ഡലത്തിലെ നൈട്രജൻ സ്ഥിരപ്പെടുത്തുന്നു', mr: 'हवेतील नत्र स्थिर करते', gu: 'વાતાવરણીય નાઇટ્રોજન સ્થિર કરે છે', ur: 'ہوائی نائٹروجن مستحکم کرتا ہے'
  },
  'Improves phosphorus availability': {
    ta: 'பாஸ்பரஸ் சத்து கிடைப்பதை மேம்படுத்துகிறது', hi: 'फास्फोरस की उपलब्धता में सुधार करता है', te: 'భాస్వరం లభ్యతను మెరుగుపరుస్తుంది', kn: 'ರಂಜಕದ ಲಭ್ಯತೆಯನ್ನು ಸುಧಾರಿಸುತ್ತದೆ', bn: 'ফসফরাস প্রাপ্যতা বৃদ্ধি করে', ml: 'ഫോസ്ഫറസ് ലഭ്യത വർദ്ധിപ്പിക്കുന്നു', mr: 'स्फुरदाची उपलब्धता वाढवते', gu: 'ફોસ્ફરસની ઉપલબ્ધતા સુધારે છે', ur: 'فاسفورس کی فراہمی بہتر بناتا ہے'
  },
  'Enhances root growth': {
    ta: 'வேர் வளர்ச்சியைத் தூண்டுகிறது', hi: 'जड़ों के विकास को बढ़ाता है', te: 'వేరు పెరుగుదలను పెంచుతుంది', kn: 'ಬೇರಿನ ಬೆಳವಣಿಗೆಯನ್ನು ಉತ್ತೇಜಿಸುತ್ತದೆ', bn: 'শিকড়ের বৃদ্ধি উন্নত করে', ml: 'വേരുകളുടെ വളർച്ച ത്വരിതപ്പെടുത്തുന്നു', mr: 'मुळांची वाढ वाढवते', gu: 'મૂળના વિકાસને વધારે છે', ur: 'جڑوں کی نشوونما بڑھاتا ہے'
  },
  'Boosts plant immunity': {
    ta: 'பயிரின் நோய் எதிர்ப்புச் சக்தியை அதிகரிக்கிறது', hi: 'पौधे की रोग प्रतिरोधक क्षमता को बढ़ाता है', te: 'మొక్క రోగనిరోధక శక్తిని పెంచుతుంది', kn: 'ಸಸ್ಯ ರೋಗನಿರೋಧಕ ಶಕ್ತಿಯನ್ನು ಹೆಚ್ಚಿಸುತ್ತದೆ', bn: 'গাছের রোগ প্রতিরোধ ক্ষমতা বৃদ্ধি করে', ml: 'ചെടിയുടെ രോഗപ്രതിരോധശേഷി വർദ്ധിപ്പിക്കുന്നു', mr: 'वनस्पतींची रोगप्रतिकारशक्ती वाढवते', gu: 'છોડની રોગપ્રતિકારક શક્તિ વધારે છે', ur: 'پودے کی قوت مدافعت بڑھاتا ہے'
  },
  'Broad-spectrum fungicide': {
    ta: 'பரந்த அளவிலான பூஞ்சைக் கொல்லி', hi: 'व्यापक स्पेक्ट्रम कवकनाशी', te: 'విస్తృత శ్రేణి శిలీంద్ర సంహారిణి', kn: 'ವ್ಯಾಪಕ-ಶ್ರೇಣಿಯ ಶಿಲೀಂಧ್ರನಾಶಕ', bn: 'বিস্তৃত-পরিসরের ছত্রাকনাশক', ml: 'വിശാലമായ കുമിൾനാശിനി', mr: 'सर्वसमावेशक बुरशीनाशक', gu: 'વિશાળ સ્પેક્ટ્રમ ફૂગનાશક', ur: 'وسیع الاثر پھپھوندی کش دوا'
  },
  'Rapid disease control': {
    ta: 'விரைவான நோய் கட்டுப்பாடு', hi: 'त्वरित रोग नियंत्रण', te: 'వేగవంతమైన తెగులు నివారణ', kn: 'ತ್ವರಿತ ರೋಗ ನಿಯಂತ್ರಣ', bn: 'দ্রুত রোগ নিয়ন্ত্রণ', ml: 'ദ്രുതഗതിയിലുള്ള രോഗനിയന്ത്രണം', mr: 'जलद रोग नियंत्रण', gu: 'ઝડપી રોગ નિયંત્રણ', ur: 'بیماری پر فوری قابو'
  },
  'Prevents spore germination': {
    ta: 'பூஞ்சை வித்திகள் முளைப்பதைத் தடுக்கிறது', hi: 'बीजाणुओं के अंकुरण को रोकता है', te: 'బీజాంశాల మొలకను అరికడుతుంది', kn: 'ಬೀಜಕ ಮೊಳಕೆಯೊಡೆಯುವುದನ್ನು ತಡೆಯುತ್ತದೆ', bn: 'স্পোর অঙ্কুরোদগম রোধ করে', ml: 'ബീജകോശങ്ങളുടെ മുളയ്ക്കൽ തടയുന്നു', mr: 'बीजाणूंचे अंकुरण रोखते', gu: 'બીજાણુઓનું અંકુરણ અટકાવે છે', ur: 'پھپھوندی کے بیضوں کو روکتا ہے'
  },
  'Induces systemic resistance': {
    ta: 'பயிரில் முறையான நோய் எதிர்ப்பை உருவாக்குகிறது', hi: 'प्रणालीगत प्रतिरोधक क्षमता विकसित करता है', te: 'వ్యవస్థాగత నిరోధకతను ప్రేరేపిస్తుంది', kn: 'ವ್ಯವಸ್ಥಿತ ಪ್ರತಿರೋಧವನ್ನು ಉಂಟುಮಾಡುತ್ತದೆ', bn: 'সিস্টেমিক প্রতিরোধ ক্ষমতা তৈরি করে', ml: 'സമ്പൂർണ്ണ പ്രതിരോധശേഷി ഉണ്ടാക്കുന്നു', mr: 'प्रणालीगत प्रतिकारशक्ती निर्माण करते', gu: 'સિસ્ટમિક પ્રતિકારકતા વધારે છે', ur: 'نظامیاتی مدافعت پیدا کرتا ہے'
  },
  'Environment-friendly': {
    ta: 'சுற்றுச்சூழலுக்கு உகந்தது', hi: 'पर्यावरण के अनुकूल', te: 'పర్యావరణ అనుకూలమైనది', kn: 'ಪರಿಸರ ಸ್ನೇಹಿ', bn: 'পরিবেশ-বান্ধব', ml: 'പരിസ്ഥിതി സൗഹൃദം', mr: 'पर्यावरणपूरक', gu: 'પર્યાવરણને અનુકૂળ', ur: 'ماحول دوست'
  },
  'Compatible with organic farming': {
    ta: 'இயற்கை விவசாயத்திற்கு ஏற்றது', hi: 'जैविक खेती के अनुकूल', te: 'సేంద్రీయ వ్యవసాయానికి అనుకూలమైనది', kn: 'ಸಾವಯವ ಕೃಷಿಗೆ ಸೂಕ್ತವಾಗಿದೆ', bn: 'জৈব চাষের জন্য উপযুক্ত', ml: 'ജൈവകൃഷിക്ക് അനുയോജ്യം', mr: 'सेंद्रिय शेतीसाठी योग्य', gu: 'ઓર્ગેનિક ખેતી સાથે સુસંગત', ur: 'نامیاتی کاشتکاری کے لیے موزوں'
  },
  'Protective action': {
    ta: 'பாதுகாப்பு நடவடிக்கை', hi: 'सुरक्षात्मक प्रभाव', te: 'రక్షణ చర్య', kn: 'ರಕ್ಷಣಾತ್ಮಕ ಕ್ರಮ', bn: 'প্রতিরক্ষামূলক ব্যবস্থা', ml: 'സംരക്ഷണ പ്രവർത്തനം', mr: 'संरक्षणात्मक उपाय', gu: 'રક્ષણાત્મક પગલાં', ur: 'حفاظتی کارروائی'
  },
  'Economical': {
    ta: 'சிக்கனமானது', hi: 'किफायती और लागत प्रभावी', te: 'మితవ్యయమైనది', kn: 'ಕಡಿಮೆ ವೆಚ್ಚದಾಯಕ', bn: 'সাশ্রয়ী', ml: 'ചിലവ് കുറഞ്ഞത്', mr: 'किफायतशीर', gu: 'કિફાયતી', ur: 'کم خرچ'
  }
};

const COMMON_PRECAUTIONS: Record<string, Record<string, string>> = {
  'Do not mix with chemical fungicides': {
    ta: 'ரசாயன பூஞ்சைக் கொல்லிகளுடன் கலக்கக் கூடாது', hi: 'रासायनिक कवकनाशी के साथ न मिलाएं', te: 'రసాయన మందులతో కలపవద్దు', kn: 'ರಾಸಾಯನಿಕ ಶಿಲೀಂಧ್ರನಾಶಕಗಳೊಂದಿಗೆ ಬೆರೆಸಬೇಡಿ', bn: 'রাসায়নিক ছত্রাকনাশকের সাথে মেশাবেন না', ml: 'രാസ കുമിൾനാശിനികളുമായി കലർത്തരുത്', mr: 'रासायनिक बुरशीनाशकांसोबत मिसळू नका', gu: 'રાસાયણિક ફૂગનાશક સાથે મિશ્રણ ન કરવું', ur: 'کیمیائی ادویات کے ساتھ نہ ملائیں'
  },
  'Apply in the evening or early morning': {
    ta: 'அதிகாலை அல்லது மாலை வேளையில் தெளிக்கவும்', hi: 'सुबह जल्दी या शाम के समय प्रयोग करें', te: 'ఉదయాన్నే లేదా సాయంత్రం వేళల్లో పిచికారీ చేయండి', kn: 'ಮುಂಜಾನೆ ಅಥವಾ ಸಂಜೆ ವೇಳೆ ಸಿಂಪಡಿಸಿ', bn: 'সকাল বা সন্ধ্যার সময় প্রয়োগ করুন', ml: 'അതിരാവിലെയോ വൈകുന്നേരമോ തളിക്കുക', mr: 'सकाळी लवकर किंवा संध्याकाळी फवारणी करा', gu: 'સવારે વહેલા અથવા સાંજે છંટકાવ કરો', ur: 'صبح سویرے یا شام کو چھڑکیں'
  },
  'Keep away from direct sunlight': {
    ta: 'நேரடி சூரிய ஒளி படாதவாறு வைக்கவும்', hi: 'सीधी धूप से दूर रखें', te: 'నేరుగా ఎండ తగలకుండా ఉంచండి', kn: 'ನೇರ ಸೂರ್ಯನ ಬೆಳಕಿನಿಂದ ದೂರವಿಡಿ', bn: 'সরাসরি সূর্যালোক থেকে দূরে রাখুন', ml: 'നേരിട്ടുള്ള സൂര്യപ്രകാശത്തിൽ നിന്ന് അകറ്റി സൂക്ഷിക്കുക', mr: 'थेट सूर्यप्रकाशापासून दूर ठेवा', gu: 'સીધા સૂર્યપ્રકાશથી દૂર રાખો', ur: 'براہ راست دھوپ سے دور رکھیں'
  },
  'Store in cool dry place': {
    ta: 'குளிர்ந்த, உலர்ந்த இடத்தில் சேமிக்கவும்', hi: 'ठंडी और सूखी जगह पर रखें', te: 'చల్లని, పొడి ప్రదేశంలో నిల్వ చేయండి', kn: 'ತಂಪಾದ ಮತ್ತು ಒಣ ಸ್ಥಳದಲ್ಲಿ ಸಂಗ್ರಹಿಸಿ', bn: 'ঠান্ডা ও শুকনো জায়গায় সংরক্ষণ করুন', ml: 'തണുത്തതും ഉണങ്ങിയതുമായ സ്ഥലത്ത് സൂക്ഷിക്കുക', mr: 'थंड आणि कोरड्या जागी साठवा', gu: 'ઠંડી અને સૂકી જગ્યાએ સંગ્રહ કરો', ur: 'ٹھنڈی اور خشک جگہ پر رکھیں'
  },
  'Wear gloves and mask during application': {
    ta: 'பயன்படுத்தும்போது கையுறைகள் மற்றும் முகக்கவசம் அணியவும்', hi: 'छिड़काव के समय दस्ताने और मास्क पहनें', te: 'పిచికారీ సమయంలో గ్లౌజులు మరియు మాస్క్ ధరించండి', kn: 'ಬಳಸುವಾಗ ಕೈಗವಸು ಮತ್ತು ಮಾಸ್ಕ್ ಧರಿಸಿ', bn: 'প্রয়োগের সময় গ্লাভস এবং মাস্ক ব্যবহার করুন', ml: 'ഉപയോഗിക്കുമ്പോൾ കയ്യുറകളും മാസ്കും ധരിക്കുക', mr: 'फवारणी करताना हातमोजे आणि मास्क वापरा', gu: 'છંટકાવ વખતે મોજાં અને માસ્ક પહેરો', ur: 'چھڑکاؤ کے دوران دستانے اور ماسک پہنیں'
  },
  'Do not spray near water bodies': {
    ta: 'நீர்நிலைகளுக்கு அருகில் தெளிக்கக் கூடாது', hi: 'जल स्रोतों के पास छिड़काव न करें', te: 'నీటి వనరుల దగ్గర పిచికారీ చేయవద్దు', kn: 'ಜಲಮೂಲಗಳ ಹತ್ತಿರ ಸಿಂಪಡಿಸಬೇಡಿ', bn: 'জলাশয়ের কাছে স্প্রে করবেন না', ml: 'ജലാശയങ്ങൾക്ക് സമീപം തളിക്കരുത്', mr: 'पाण्याच्या स्रोतांजवळ फवारणी करू नका', gu: 'જળાશયો નજીક છંટકાવ કરશો નહીં', ur: 'پانی کے ذخائر کے قریب نہ چھڑکیں'
  },
  'Avoid spraying during rain': {
    ta: 'மழை பெய்யும் போது தெளிப்பதைத் தவிர்க்கவும்', hi: 'बारिश के दौरान छिड़काव से बचें', te: 'వర్షం సమయంలో పిచికారీ చేయవద్దు', kn: 'ಮಳೆಯ ಸಮಯದಲ್ಲಿ ಸಿಂಪಡಿಸಬೇಡಿ', bn: 'বৃষ্টির সময় স্প্রে করা এড়িয়ে চলুন', ml: 'മഴയുള്ള സമയങ്ങളിൽ തളിക്കുന്നത് ഒഴിവാക്കുക', mr: 'पावसाच्या वेळी फवारणी टाळा', gu: 'વરસાદ દરમિયાન છંટકાવ ટાળો', ur: 'بارش میں چھڑکاؤ نہ کریں'
  }
};

function localizeRecommendation(rec: FertilizerRecommendation, lang: string): FertilizerRecommendation {
  if (!lang || lang === 'en') return rec;

  const code = lang.toLowerCase().trim();

  // 1. Localize Name
  let localizedName = rec.name;
  if (rec.name.includes('Trichoderma')) {
    const map: Record<string, string> = {
      ta: 'டிரைக்கோடெர்மா விரிடி (உயிர் பூஞ்சைக்கொல்லி)',
      hi: 'ट्राइकोडर्मा विरिडी (जैविक कवकनाशी)',
      te: 'ట్రైకోడెర్మా విరిడే (జీవ శిలీంద్ర సంహారిణి)',
      kn: 'ಟ್ರೈಕೋಡರ್ಮಾ ವಿರಿಡಿ (ಜೈವಿಕ ಶಿಲೀಂಧ್ರನಾಶಕ)',
      bn: 'ট্রাইকোডার্মা ভিরিডি (জৈব ছত্রাকনাশক)',
      ml: 'ട്രൈക്കോഡെർമ വിരിഡി (ജൈവ കുമിൾനാശിനി)',
      mr: 'ट्रायकोडर्मा विरिडी (जैविक बुरशीनाशक)',
      gu: 'ટ્રાઇકોડર્મા વિરીડી (જૈવિક ફૂગનાશક)',
      ur: 'ٹرائیکوڈرما وریڈی (حیاتیاتی پھپھوندی کش)'
    };
    if (map[code]) localizedName = map[code];
  } else if (rec.name.includes('Pseudomonas')) {
    const map: Record<string, string> = {
      ta: 'சூடோமோனாஸ் ஃப்ளோரசன்ஸ் (உயிர் பாக்டீரியா)',
      hi: 'स्यूडोमोनास फ्लोरेसेंस (जैविक संवर्धन)',
      te: 'సూడోమోనాస్ ఫ్లోరోసెన్స్ (జీవ ద్రావణం)',
      kn: 'ಸ್ಯೂಡೋಮೊನಾಸ್ ಫ್ಲೋರೊಸೆನ್ಸ್ (ಜೈವಿಕ ಸಂವರ್ಧಕ)',
      bn: 'সিউডোমোনাস ফ্লুরোসেন্স (জৈব সুরক্ষা)',
      ml: 'സ്യൂഡോമോണാസ് ഫ്ലൂറസെൻസ് (ജൈവ സംരക്ഷണം)',
      mr: 'स्यूडोमोनास फ्लोरेसेन्स (जैविक जीवाणू)',
      gu: 'સ્યુડોમોનાસ ફ્લોરેસન્સ (જૈવિક બેક્ટેરિયા)',
      ur: 'سیوڈوموناس فلوروسینس (حیاتیاتی تحفظ)'
    };
    if (map[code]) localizedName = map[code];
  } else if (rec.name.includes('Azospirillum')) {
    const map: Record<string, string> = {
      ta: 'அசோஸ்பைரில்லம் + பாஸ்போபாக்டீரியா கலவை',
      hi: 'एज़ोस्पिरिलम + PSB जैव उर्वरक मिश्रण',
      te: 'అజోస్పైరిల్లమ్ + PSB జీవ ఎరువుల మిశ్రమం',
      kn: 'ಅಜೋಸ್ಪಿರಿಲಮ್ + PSB ಜೈವಿಕ ಗೊಬ್ಬರ ಮಿಶ್ರಣ',
      bn: 'অ্যাজোস্পাইরিলাম + PSB জৈব সার মিশ্রণ',
      ml: 'അസോസ്പൈറില്ലം + PSB ജൈവവള മിശ്രിതം',
      mr: 'अझोस्पिरीलम + PSB जैव खत मिश्रण',
      gu: 'એઝોસ્પિરિલમ + PSB જૈવિક ખાતર મિશ્રણ',
      ur: 'ایزوسپائریلم + فاسفوبیکٹیریا نامیاتی کھاد'
    };
    if (map[code]) localizedName = map[code];
  }

  // 2. Localize Dosage
  let localizedDosage = rec.dosage;
  for (const [enPhrase, transMap] of Object.entries(DOSAGE_PHRASES)) {
    if (transMap[code] && localizedDosage.toLowerCase().includes(enPhrase.toLowerCase())) {
      localizedDosage = localizedDosage.replace(new RegExp(enPhrase, 'gi'), transMap[code]);
    }
  }

  // 3. Localize Application Method
  let localizedMethod = rec.applicationMethod;
  if (localizedMethod.toLowerCase().includes('foliar spray')) {
    const map: Record<string, string> = {
      ta: 'இலைவழித் தெளிப்பு; இலைகளின் இருபுறமும் நன்கு நனையுமாறு தெளிக்கவும்',
      hi: 'पत्तियों पर छिड़काव; पत्तियों के दोनों तरफ अच्छी तरह छिड़कें',
      te: 'ఆకులపై పిచికారీ; ఆకుల రెండు వైపులా తడిసేలా పిచికారీ చేయండి',
      kn: 'ಎಲೆಗಳ ಮೇಲೆ ಸಿಂಪಡಣೆ; ಎಲೆಗಳ ಎರಡೂ ಬದಿಗಳಿಗೆ ತಾಗುವಂತೆ ಸಿಂಪಡಿಸಿ',
      bn: 'পাতায় স্প্রে; পাতার উভয় পাশে ভালোভাবে স্প্রে করুন',
      ml: 'ഇലകളിൽ തളിക്കുക; ഇലകളുടെ ഇരുവശത്തും നന്നായി നനയത്തക്കവിധം തളിക്കുക',
      mr: 'पानांवर फवारणी; पानाच्या दोन्ही बाजूंनी व्यवस्थित फवारा',
      gu: 'પાંદડા પર છંટકાવ; પાંદડાની બંને બાજુએ સરખી રીતે છાંટો',
      ur: 'پتوں پر چھڑکاؤ؛ پتوں کے دونوں اطراف اچھی طرح تر کریں'
    };
    if (map[code]) localizedMethod = map[code];
  } else if (localizedMethod.toLowerCase().includes('soil drench')) {
    const map: Record<string, string> = {
      ta: 'வேர் நனைத்தல்; செடியின் வேர் பகுதியில் மண்ணில் ஊற்றவும்',
      hi: 'जड़ों के पास मिट्टी में डालें; पौधे के आधार पर मिट्टी को भिगोएँ',
      te: 'మట్టిలో వేయడం; మొక్క మొదట్లో వేర్ల దగ్గర మట్టిని తడపండి',
      kn: 'ಬೇರಿನ ಬುಡಕ್ಕೆ ಸುರಿಯಿರಿ; ಸಸ್ಯದ ಬುಡದ ಮಣ್ಣಿಗೆ ಹಾಕಿ',
      bn: 'মাটিতে প্রয়োগ; গাছের গোড়ার মাটি ভিজিয়ে দিন',
      ml: 'വേരുകളിൽ ഒഴിക്കുക; ചെടിയുടെ ചുവട്ടിൽ മണ്ണിലേക്ക് ഒഴിച്ച് കൊടുക്കുക',
      mr: 'मुळांजवळ मातीत ओतणे; रोपाच्या बुंध्याजवळील मातीत टाका',
      gu: 'મૂળ પાસે જમીનમાં આપવું; છોડના થડ પાસે જમીન ભીંજવો',
      ur: 'جڑوں کے پاس مٹی تر کریں؛ پودے کے تنے کے قریب ڈالیں'
    };
    if (map[code]) localizedMethod = map[code];
  } else if (localizedMethod.toLowerCase().includes('seed treatment')) {
    const map: Record<string, string> = {
      ta: 'விதை நேர்த்தி; விதைப்பதற்கு முன் விதைகளுடன் கலக்கவும்',
      hi: 'बीज उपचार; बुवाई से पहले बीजों पर लेप लगाएं',
      te: 'విత్తన శుద్ధి; విత్తే ముందు విత్తనాలకు పట్టించండి',
      kn: 'ಬೀಜೋಪಚಾರ; ಬಿತ್ತನೆಗೆ ಮುನ್ನ ಬೀಜಗಳೊಂದಿಗೆ ಬೆರೆಸಿ',
      bn: 'বীজ শোধন; বপনের আগে বীজের সাথে মিশিয়ে নিন',
      ml: 'വിത്തുചികിത്സ; വിതയ്ക്കുന്നതിന് മുൻപ് വിത്തുമായി കലർത്തുക',
      mr: 'बीजप्रक्रिया; पेरणीपूर्वी बियाणाला चोळा',
      gu: 'બીજ માવજત; વાવણી પહેલાં બીજ સાથે મિક્સ કરો',
      ur: 'بیج کا علاج؛ بوائی سے پہلے بیج پر لگائیں'
    };
    if (map[code]) localizedMethod = map[code];
  }

  // 4. Localize Frequency
  let localizedFreq = rec.frequency;
  for (const [enPhrase, transMap] of Object.entries(FREQ_PHRASES)) {
    if (transMap[code] && localizedFreq.toLowerCase().includes(enPhrase.toLowerCase())) {
      localizedFreq = localizedFreq.replace(new RegExp(enPhrase, 'gi'), transMap[code]);
    }
  }

  // 5. Localize Benefits
  const localizedBenefits = (rec.benefits || []).map((b) => {
    for (const [enKey, transMap] of Object.entries(COMMON_BENEFITS)) {
      if (b.toLowerCase().includes(enKey.toLowerCase()) && transMap[code]) {
        return transMap[code];
      }
    }
    return b;
  });

  // 6. Localize Precautions
  const localizedPrecautions = (rec.precautions || []).map((p) => {
    for (const [enKey, transMap] of Object.entries(COMMON_PRECAUTIONS)) {
      if (p.toLowerCase().includes(enKey.toLowerCase()) && transMap[code]) {
        return transMap[code];
      }
    }
    return p;
  });

  return {
    ...rec,
    name: localizedName,
    dosage: localizedDosage,
    applicationMethod: localizedMethod,
    frequency: localizedFreq,
    benefits: localizedBenefits,
    precautions: localizedPrecautions,
  };
}

export function getFertilizerRecommendations(
  crop: string,
  disease: string,
  lang: string = 'en'
): FertilizerRecommendation[] {
  let list: FertilizerRecommendation[] = [];

  // Check exact crop+disease match
  const key = `${crop}|${disease}`;
  if (FERTILIZER_DB[key]) {
    list = FERTILIZER_DB[key];
  } else if (disease.toLowerCase() === 'healthy') {
    list = FERTILIZER_DB['default|Healthy'];
  } else {
    // Partial disease name match within same crop
    const cropKey = Object.keys(FERTILIZER_DB).find(
      (k) => k.startsWith(`${crop}|`) && disease.toLowerCase().includes(k.split('|')[1].toLowerCase())
    );
    if (cropKey) {
      list = FERTILIZER_DB[cropKey];
    } else {
      // Generic biofertilizer fallback
      list = [
        {
          name: 'Trichoderma viride + Pseudomonas fluorescens',
          type: 'Bio',
          dosage: '2.5 kg each per acre',
          applicationMethod: 'Soil drench near root zone + foliar spray',
          frequency: 'Every 21 days during crop season',
          benefits: [
            `Controls fungal and bacterial pathogens causing ${disease}`,
            'Improves plant systemic resistance',
            'Promotes healthy root development',
            'Safe for environment and beneficial organisms',
          ],
          precautions: [
            'Do not mix with chemical fungicides within 48 hours',
            'Apply in early morning or evening',
            'Use fresh culture within validity period',
            'Store in cool, dry location away from sunlight',
          ],
          icon: '🛡️',
        },
        {
          name: 'Azospirillum + PSB Mix',
          type: 'Bio',
          dosage: '2 kg per acre',
          applicationMethod: 'Mix with compost; apply to soil around crop base',
          frequency: 'Once at planting + once at 30 days',
          benefits: ['Fixes nitrogen', 'Solubilizes phosphorus', 'Improves overall plant vigor'],
          precautions: ['Keep away from direct sunlight', 'Use within shelf life'],
          icon: '🌿',
        },
      ];
    }
  }

  return list.map((item) => localizeRecommendation(item, lang));
}
