import React, { createContext, useState, useEffect, useCallback } from 'react';
import type { LanguageCode, TranslationKey, TranslationDictionary } from './types';
import { SUPPORTED_LANGUAGES } from './types';

// All 22 Scheduled Languages of India + English
import { en } from './translations/en';
import { as } from './translations/as';
import { bn } from './translations/bn';
import { brx } from './translations/brx';
import { doi } from './translations/doi';
import { gu } from './translations/gu';
import { hi } from './translations/hi';
import { kn } from './translations/kn';
import { ks } from './translations/ks';
import { kok } from './translations/kok';
import { mai } from './translations/mai';
import { ml } from './translations/ml';
import { mni } from './translations/mni';
import { mr } from './translations/mr';
import { ne } from './translations/ne';
import { or } from './translations/or';
import { pa } from './translations/pa';
import { sa } from './translations/sa';
import { sat } from './translations/sat';
import { sd } from './translations/sd';
import { ta } from './translations/ta';
import { te } from './translations/te';
import { ur } from './translations/ur';

const TRANSLATIONS: Record<LanguageCode, TranslationDictionary> = {
  en,
  as,
  bn,
  brx,
  doi,
  gu,
  hi,
  kn,
  ks,
  kok,
  mai,
  ml,
  mni,
  mr,
  ne,
  or,
  pa,
  sa,
  sat,
  sd,
  ta,
  te,
  ur,
};

const STORAGE_KEY = 'agrovision-language-v2';

export interface LanguageContextType {
  language: LanguageCode;
  setLanguage: (lang: LanguageCode) => void;
  t: (key: TranslationKey, params?: Record<string, string | number>) => string;
  translateCrop: (cropName: string) => string;
  translateDisease: (diseaseName: string) => string;
  translateSeverity: (severity: string) => string;
  formatDate: (dateInput: string | number | Date) => string;
  languageName: string;
  isRtl: boolean;
}

export const LanguageContext = createContext<LanguageContextType | undefined>(undefined);

// Crop aliases and normalization mapping
const CROP_NORMALIZATION: Record<string, string> = {
  tomato: 'Tomato',
  tamatar: 'Tomato',
  thakkali: 'Tomato',
  thakali: 'Tomato',
  kamata: 'Tomato',
  tomata: 'Tomato',
  paddy: 'Paddy',
  rice: 'Paddy',
  'paddy / rice': 'Paddy',
  'paddy (rice)': 'Paddy',
  chawal: 'Paddy',
  dhan: 'Paddy',
  arisi: 'Paddy',
  nellu: 'Paddy',
  bhat: 'Paddy',
  wheat: 'Wheat',
  gehun: 'Wheat',
  gothumai: 'Wheat',
  godhuma: 'Wheat',
  godhi: 'Wheat',
  gandum: 'Wheat',
  cotton: 'Cotton',
  kapas: 'Cotton',
  patti: 'Cotton',
  paruthi: 'Cotton',
  prathi: 'Cotton',
  hatti: 'Cotton',
  sugarcane: 'Sugarcane',
  ganna: 'Sugarcane',
  karumbu: 'Sugarcane',
  cheruku: 'Sugarcane',
  kabbu: 'Sugarcane',
  kamand: 'Sugarcane',
  groundnut: 'Groundnut',
  peanut: 'Groundnut',
  moongphali: 'Groundnut',
  nilakkadalai: 'Groundnut',
  verukadalai: 'Groundnut',
  verusenaga: 'Groundnut',
  kadale: 'Groundnut',
  chinabadam: 'Groundnut',
  sunflower: 'Sunflower',
  surajmukhi: 'Sunflower',
  sooriyagandhi: 'Sunflower',
  poduthirugudu: 'Sunflower',
  suryakanti: 'Sunflower',
  blackgram: 'Blackgram',
  urad: 'Blackgram',
  ulunthu: 'Blackgram',
  uzhunnu: 'Blackgram',
  minumulu: 'Blackgram',
  uddu: 'Blackgram',
  eggplant: 'Eggplant',
  brinjal: 'Eggplant',
  'eggplant / brinjal': 'Eggplant',
  'eggplant (brinjal)': 'Eggplant',
  baingan: 'Eggplant',
  kathirikai: 'Eggplant',
  vazhutana: 'Eggplant',
  vankaya: 'Eggplant',
  badanekayi: 'Eggplant',
  begun: 'Eggplant',
  turmeric: 'Turmeric',
  haldi: 'Turmeric',
  manjal: 'Turmeric',
  pasupu: 'Turmeric',
  arisina: 'Turmeric',
  halad: 'Turmeric',
};

// Disease aliases and normalization mapping
const DISEASE_NORMALIZATION: Record<string, string> = {
  healthy: 'Healthy',
  earlyblight: 'EarlyBlight',
  lateblight: 'LateBlight',
  bacterialspot: 'BacterialSpot',
  leafmold: 'LeafMold',
  mosaicvirus: 'MosaicVirus',
  septorialeafspot: 'SeptoriaLeafSpot',
  spidermites: 'SpiderMites',
  targetspot: 'TargetSpot',
  yellowleafcurlvirus: 'YellowLeafCurlVirus',
  brownspot: 'BrownSpot',
  leafblast: 'LeafBlast',
  leafblight: 'LeafBlight',
  leafscald: 'LeafScald',
  sheathblight: 'SheathBlight',
  crownrootrot: 'CrownRootRot',
  leafrust: 'LeafRust',
  loosesmut: 'LooseSmut',
  aphids: 'Aphids',
  armyworm: 'ArmyWorm',
  bacterialblight: 'BacterialBlight',
  powderymildew: 'PowderyMildew',
  redrot: 'RedRot',
  redrust: 'RedRust',
  lateleafspot: 'LateLeafSpot',
  leafspot: 'LeafSpot',
  nutritiondeficiency: 'NutritionDeficiency',
  rust: 'Rust',
  alternarialeafspot: 'AlternariaLeafSpot',
  downymildew: 'DownyMildew',
  rhizopusheadrot: 'RhizopusHeadRot',
  sclerotinia: 'Sclerotinia',
  anthracnose: 'Anthracnose',
  leafcrinkle: 'LeafCrinkle',
  yellowmosaic: 'YellowMosaic',
  insectpest: 'InsectPest',
  smallleaf: 'SmallLeaf',
  whitemold: 'WhiteMold',
  wiltdisease: 'WiltDisease',
  dryleaf: 'DryLeaf',
  leafblotch: 'LeafBlotch',
  rhizomedisease: 'RhizomeDisease',
};

export const LanguageProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [language, setLanguageState] = useState<LanguageCode>(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY) as LanguageCode;
      if (saved && SUPPORTED_LANGUAGES.some((l) => l.code === saved)) {
        return saved;
      }
    } catch {
      /* ignore */
    }
    return 'en';
  });

  const langInfo = SUPPORTED_LANGUAGES.find((l) => l.code === language) || SUPPORTED_LANGUAGES[0];
  const isRtl = langInfo.dir === 'rtl';

  // Apply direction and language attribute to HTML tag immediately
  useEffect(() => {
    try {
      document.documentElement.setAttribute('dir', isRtl ? 'rtl' : 'ltr');
      document.documentElement.setAttribute('lang', language);
    } catch {
      /* ignore */
    }
  }, [language, isRtl]);

  const setLanguage = useCallback((lang: LanguageCode) => {
    setLanguageState(lang);
    try {
      localStorage.setItem(STORAGE_KEY, lang);
      const info = SUPPORTED_LANGUAGES.find((l) => l.code === lang);
      const rtl = info?.dir === 'rtl';
      document.documentElement.setAttribute('dir', rtl ? 'rtl' : 'ltr');
      document.documentElement.setAttribute('lang', lang);
    } catch {
      /* ignore */
    }
  }, []);

  // Primary dictionary lookup with fallback to English
  const t = useCallback(
    (key: TranslationKey, params?: Record<string, string | number>): string => {
      const currentDict = TRANSLATIONS[language] || TRANSLATIONS.en;
      let text = currentDict[key] || TRANSLATIONS.en[key] || String(key);

      if (params) {
        Object.entries(params).forEach(([pKey, val]) => {
          text = text.replace(new RegExp(`{\\s*${pKey}\\s*}`, 'g'), String(val));
        });
      }

      return text;
    },
    [language]
  );

  // Translate crop names dynamically with full alias support
  const translateCrop = useCallback(
    (cropName: string): string => {
      if (!cropName) return '';
      const clean = cropName.trim().toLowerCase();
      const normalized = CROP_NORMALIZATION[clean] || (clean.charAt(0).toUpperCase() + clean.slice(1));
      const key = `crop_${normalized}` as TranslationKey;
      const currentDict = TRANSLATIONS[language] || TRANSLATIONS.en;
      return currentDict[key] || TRANSLATIONS.en[key] || cropName;
    },
    [language]
  );

  // Translate disease names dynamically with robust mapping
  const translateDisease = useCallback(
    (diseaseName: string): string => {
      if (!diseaseName) return '';
      const rawClean = diseaseName.toLowerCase().replace(/[^a-z0-9]/g, '');
      const normalized = DISEASE_NORMALIZATION[rawClean] || diseaseName.replace(/[^a-zA-Z0-9]/g, '');
      const key = `disease_${normalized}` as TranslationKey;
      const currentDict = TRANSLATIONS[language] || TRANSLATIONS.en;
      return currentDict[key] || TRANSLATIONS.en[key] || diseaseName;
    },
    [language]
  );

  // Translate severity labels
  const translateSeverity = useCallback(
    (severity: string): string => {
      const currentDict = TRANSLATIONS[language] || TRANSLATIONS.en;
      switch (severity?.toLowerCase()) {
        case 'high':
          return currentDict.severity_high || TRANSLATIONS.en.severity_high;
        case 'medium':
          return currentDict.severity_medium || TRANSLATIONS.en.severity_medium;
        case 'low':
          return currentDict.severity_low || TRANSLATIONS.en.severity_low;
        case 'none':
        case 'healthy':
          return currentDict.severity_none || TRANSLATIONS.en.severity_none;
        default:
          return severity || currentDict.severity_medium || 'Medium';
      }
    },
    [language]
  );

  // Format date in current language locale
  const formatDate = useCallback(
    (dateInput: string | number | Date): string => {
      try {
        const d = typeof dateInput === 'string' || typeof dateInput === 'number' ? new Date(dateInput) : dateInput;
        const localeMap: Record<LanguageCode, string> = {
          en: 'en-IN',
          as: 'as-IN',
          bn: 'bn-IN',
          brx: 'brx-IN',
          doi: 'doi-IN',
          gu: 'gu-IN',
          hi: 'hi-IN',
          kn: 'kn-IN',
          ks: 'ks-IN',
          kok: 'kok-IN',
          mai: 'mai-IN',
          ml: 'ml-IN',
          mni: 'mni-IN',
          mr: 'mr-IN',
          ne: 'ne-IN',
          or: 'or-IN',
          pa: 'pa-IN',
          sa: 'sa-IN',
          sat: 'sat-IN',
          sd: 'sd-IN',
          ta: 'ta-IN',
          te: 'te-IN',
          ur: 'ur-IN',
        };
        return d.toLocaleDateString(localeMap[language] || 'en-IN', {
          day: 'numeric',
          month: 'short',
          year: 'numeric',
          hour: '2-digit',
          minute: '2-digit',
        });
      } catch {
        return String(dateInput);
      }
    },
    [language]
  );

  const languageNames: Record<LanguageCode, string> = {
    en: 'English',
    as: 'Assamese',
    bn: 'Bengali',
    brx: 'Bodo',
    doi: 'Dogri',
    gu: 'Gujarati',
    hi: 'Hindi',
    kn: 'Kannada',
    ks: 'Kashmiri',
    kok: 'Konkani',
    mai: 'Maithili',
    ml: 'Malayalam',
    mni: 'Manipuri',
    mr: 'Marathi',
    ne: 'Nepali',
    or: 'Odia',
    pa: 'Punjabi',
    sa: 'Sanskrit',
    sat: 'Santali',
    sd: 'Sindhi',
    ta: 'Tamil',
    te: 'Telugu',
    ur: 'Urdu',
  };

  return (
    <LanguageContext.Provider
      value={{
        language,
        setLanguage,
        t,
        translateCrop,
        translateDisease,
        translateSeverity,
        formatDate,
        languageName: languageNames[language] || 'English',
        isRtl,
      }}
    >
      {children}
    </LanguageContext.Provider>
  );
};
