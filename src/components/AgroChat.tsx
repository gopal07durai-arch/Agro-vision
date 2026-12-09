import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  MessageSquare,
  Plus,
  Trash2,
  Send,
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  Copy,
  Check,
  RotateCcw,
  Sparkles,
  Bot,
  User,
  PanelLeftClose,
  PanelLeftOpen,
  Sprout,
  AlertCircle,
  HelpCircle,
  Leaf,
  Bug,
  Droplet,
  FlaskConical,
} from 'lucide-react';
import { CHAT_ENDPOINT } from '../config/apiConfig';
import { useLanguage } from '../i18n';
import type { PredictionResult } from '../types';

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: number;
}

export interface ChatSession {
  id: string;
  title: string;
  createdAt: number;
  updatedAt: number;
  messages: ChatMessage[];
  cropContext?: {
    crop: string;
    disease: string;
    severity?: string;
  };
}

const STORAGE_KEY = 'agrovision_chat_sessions_v2';
const ACTIVE_SESSION_KEY = 'agrovision_active_session_id';

interface AgroChatProps {
  initialContext?: PredictionResult | null;
  onClose?: () => void;
}

export function AgroChat({ initialContext, onClose }: AgroChatProps) {
  const { t, language, languageName, translateCrop, translateDisease } = useLanguage();

  // Sessions state
  const [sessions, setSessions] = useState<ChatSession[]>(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (Array.isArray(parsed) && parsed.length > 0) return parsed;
      }
    } catch (e) {
      console.warn('Failed to load chat sessions:', e);
    }
    const newSession: ChatSession = {
      id: `session-${Date.now()}`,
      title: 'New Conversation',
      createdAt: Date.now(),
      updatedAt: Date.now(),
      messages: [],
    };
    return [newSession];
  });

  const [activeSessionId, setActiveSessionId] = useState<string>(() => {
    const saved = localStorage.getItem(ACTIVE_SESSION_KEY);
    return saved || sessions[0]?.id || `session-${Date.now()}`;
  });

  const [inputText, setInputText] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [speakingMsgId, setSpeakingMsgId] = useState<string | null>(null);
  const [deleteConfirmId, setDeleteConfirmId] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const recognitionRef = useRef<any>(null);

  // Active session helper
  const activeSession = sessions.find(s => s.id === activeSessionId) || sessions[0];

  // Save sessions to localStorage
  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(sessions));
    } catch (e) {
      console.warn('Failed to save sessions to localStorage:', e);
    }
  }, [sessions]);

  // Save active session ID
  useEffect(() => {
    if (activeSessionId) {
      localStorage.setItem(ACTIVE_SESSION_KEY, activeSessionId);
    }
  }, [activeSessionId]);

  // Auto-scroll to bottom of messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [activeSession?.messages, isLoading]);

  // If initialContext is passed (e.g. from prediction page), seed or update active session
  useEffect(() => {
    if (!initialContext) return;
    const cropName = translateCrop(initialContext.crop);
    const diseaseName = translateDisease(initialContext.disease);

    // Check if current active session already has this context
    if (
      activeSession?.cropContext?.crop === initialContext.crop &&
      activeSession?.cropContext?.disease === initialContext.disease
    ) {
      return;
    }

    const newId = `session-${Date.now()}`;
    const newTitle = `${cropName} • ${diseaseName}`;
    const welcomeMsg: ChatMessage = {
      id: `msg-${Date.now()}`,
      role: 'assistant',
      content: getLocalizedWelcome(language, cropName, diseaseName),
      timestamp: Date.now(),
    };

    const newSession: ChatSession = {
      id: newId,
      title: newTitle,
      createdAt: Date.now(),
      updatedAt: Date.now(),
      messages: [welcomeMsg],
      cropContext: {
        crop: initialContext.crop,
        disease: initialContext.disease,
        severity: initialContext.severity,
      },
    };

    setSessions(prev => [newSession, ...prev]);
    setActiveSessionId(newId);
  }, [initialContext]);

  // Helper for welcome greeting
  function getLocalizedWelcome(lang: string, crop: string, disease: string): string {
    return `${t('chat_welcome_msg')} **${crop}** (${disease}). ${t('chat_subtitle')}`;
  }

  // Create new session
  const handleNewSession = useCallback(() => {
    const newId = `session-${Date.now()}`;
    const newSession: ChatSession = {
      id: newId,
      title: t('chat_new') || 'New Conversation',
      createdAt: Date.now(),
      updatedAt: Date.now(),
      messages: [],
    };
    setSessions(prev => [newSession, ...prev]);
    setActiveSessionId(newId);
    setSidebarOpen(false);
  }, [t]);

  // Delete session
  const handleDeleteSession = useCallback((sessionId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setSessions(prev => {
      const filtered = prev.filter(s => s.id !== sessionId);
      if (filtered.length === 0) {
        const fresh: ChatSession = {
          id: `session-${Date.now()}`,
          title: t('chat_new') || 'New Conversation',
          createdAt: Date.now(),
          updatedAt: Date.now(),
          messages: [],
        };
        setActiveSessionId(fresh.id);
        return [fresh];
      }
      if (sessionId === activeSessionId) {
        setActiveSessionId(filtered[0].id);
      }
      return filtered;
    });
    setDeleteConfirmId(null);
  }, [activeSessionId, t]);

  // Clear current chat
  const handleClearCurrentSession = useCallback(() => {
    setSessions(prev =>
      prev.map(s => (s.id === activeSessionId ? { ...s, messages: [], updatedAt: Date.now() } : s))
    );
  }, [activeSessionId]);

  // Speech Recognition (Voice Input)
  useEffect(() => {
    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (SpeechRecognition) {
      const recognition = new SpeechRecognition();
      recognition.continuous = false;
      recognition.interimResults = false;

      const langMap: Record<string, string> = {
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
        ne: 'ne-NP',
        or: 'or-IN',
        pa: 'pa-IN',
        sa: 'sa-IN',
        sat: 'sat-IN',
        sd: 'sd-IN',
        ta: 'ta-IN',
        te: 'te-IN',
        ur: 'ur-IN',
      };
      recognition.lang = langMap[language] || 'en-IN';

      recognition.onresult = (event: any) => {
        const transcript = event.results[0][0].transcript;
        if (transcript) {
          setInputText(prev => (prev ? `${prev} ${transcript}` : transcript));
        }
        setIsListening(false);
      };

      recognition.onerror = () => setIsListening(false);
      recognition.onend = () => setIsListening(false);

      recognitionRef.current = recognition;
    }
  }, [language]);

  const toggleListening = () => {
    if (!recognitionRef.current) {
      alert('Speech recognition is not supported in your browser.');
      return;
    }
    if (isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
    } else {
      try {
        recognitionRef.current.start();
        setIsListening(true);
      } catch (err) {
        console.warn('Speech recognition start failed:', err);
      }
    }
  };

  // Text-to-Speech (Read Aloud)
  const handleSpeak = (text: string, msgId: string) => {
    if (!('speechSynthesis' in window)) return;

    if (speakingMsgId === msgId) {
      window.speechSynthesis.cancel();
      setSpeakingMsgId(null);
      return;
    }

    window.speechSynthesis.cancel();
    const cleanText = text.replace(/[*#_`]/g, '').trim();
    const utterance = new SpeechSynthesisUtterance(cleanText);

    const langCodeMap: Record<string, string> = {
      ta: 'ta-IN',
      hi: 'hi-IN',
      ml: 'ml-IN',
      en: 'en-IN',
    };
    utterance.lang = langCodeMap[language] || 'en-IN';
    utterance.rate = 0.95;

    utterance.onend = () => setSpeakingMsgId(null);
    utterance.onerror = () => setSpeakingMsgId(null);

    setSpeakingMsgId(msgId);
    window.speechSynthesis.speak(utterance);
  };

  // Copy to clipboard
  const handleCopy = (content: string, id: string) => {
    navigator.clipboard.writeText(content);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  // Send message
  const handleSendMessage = async (textToSend?: string) => {
    const raw = textToSend ?? inputText;
    const message = raw.trim();
    if (!message || isLoading) return;

    setInputText('');
    if (inputRef.current) {
      inputRef.current.style.height = 'auto';
    }

    const userMsg: ChatMessage = {
      id: `msg-${Date.now()}`,
      role: 'user',
      content: message,
      timestamp: Date.now(),
    };

    // Update active session with user message & generate title if first user message
    const currentMsgs = activeSession?.messages || [];
    const updatedMsgs = [...currentMsgs, userMsg];

    setSessions(prev =>
      prev.map(s => {
        if (s.id === activeSessionId) {
          const isFirstUserMsg = !s.messages.some(m => m.role === 'user');
          const title = isFirstUserMsg
            ? message.slice(0, 32) + (message.length > 32 ? '...' : '')
            : s.title;
          return {
            ...s,
            title,
            messages: updatedMsgs,
            updatedAt: Date.now(),
          };
        }
        return s;
      })
    );

    setIsLoading(true);

    try {
      // Prepare history for backend
      const historyPayload = currentMsgs.map(m => ({
        role: m.role === 'user' ? 'user' : 'assistant',
        content: m.content,
      }));

      const bodyPayload: any = {
        message,
        language,
        conversation_id: activeSessionId,
        history: historyPayload,
      };

      if (activeSession?.cropContext) {
        bodyPayload.scan_context = {
          crop: activeSession.cropContext.crop,
          disease: activeSession.cropContext.disease,
          severity: activeSession.cropContext.severity || 'Medium',
        };
      }

      const res = await fetch(CHAT_ENDPOINT, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(bodyPayload),
      });

      if (!res.ok) {
        throw new Error(`Server returned ${res.status}`);
      }

      const data = await res.json();
      const replyContent = data.response || data.answer || 'Thank you for your question.';

      const botMsg: ChatMessage = {
        id: `msg-${Date.now() + 1}`,
        role: 'assistant',
        content: replyContent,
        timestamp: Date.now(),
      };

      setSessions(prev =>
        prev.map(s =>
          s.id === activeSessionId
            ? { ...s, messages: [...s.messages, botMsg], updatedAt: Date.now() }
            : s
        )
      );
    } catch (err: any) {
      console.error('Chat error:', err);
      // Fallback response in appropriate language
      let fallbackText = '';
      if (language === 'ta') {
        fallbackText =
          'மன்னிக்கவும், AI சேவையைத் தொடர்புகொள்வதில் சிக்கல் ஏற்பட்டுள்ளது. உங்கள் இணைய இணைப்பைச் சரிபார்த்து மீண்டும் முயற்சிக்கவும்.';
      } else if (language === 'hi') {
        fallbackText =
          'क्षमा करें, AI सेवा से जुड़ने में समस्या हुई। कृपया इंटरनेट कनेक्शन की जांच करें और पुनः प्रयास करें।';
      } else if (language === 'ml') {
        fallbackText =
          'ക്ഷമിക്കണം, AI സേവനവുമായി ബന്ധപ്പെടാൻ കഴിഞ്ഞില്ല. ദയവായി ഇന്റർനെറ്റ് കണക്ഷൻ പരിശോധിച്ച് വീണ്ടും ശ്രമിക്കുക.';
      } else {
        fallbackText =
          'Unable to reach AgroVision AI assistant. Please check your network connection and try again.';
      }

      const errMsg: ChatMessage = {
        id: `msg-${Date.now() + 1}`,
        role: 'assistant',
        content: fallbackText,
        timestamp: Date.now(),
      };

      setSessions(prev =>
        prev.map(s =>
          s.id === activeSessionId
            ? { ...s, messages: [...s.messages, errMsg], updatedAt: Date.now() }
            : s
        )
      );
    } finally {
      setIsLoading(false);
    }
  };

  // Quick suggestions for farmers by category
  const suggestedCategories = [
    {
      icon: Leaf,
      label: language === 'ta' ? 'பயிர் பராமரிப்பு' : language === 'hi' ? 'फसल देखभाल' : language === 'ml' ? 'വിള പരിചരണം' : 'Crop Care',
      questions: [
        language === 'ta' ? 'தக்காளி நாற்றங்கால் தயாரிப்பது எப்படி?' :
        language === 'hi' ? 'टमाटर की नर्सरी कैसे तैयार करें?' :
        language === 'ml' ? 'തക്കാളി നഴ്സറി എങ്ങനെ ഉണ്ടാക്കാം?' :
        'How to prepare a healthy tomato nursery bed?',

        language === 'ta' ? 'நெல் பயிரில் களையெடுக்கும் சிறந்த முறைகள் யாவை?' :
        language === 'hi' ? 'धान में खरपतवार नियंत्रण की सर्वोत्तम विधियां क्या हैं?' :
        language === 'ml' ? 'നെല്ലിലെ കള നിയന്ത്രണ മാർഗ്ഗങ്ങൾ ഏവ?' :
        'What are the best weed management methods for paddy?',
      ],
    },
    {
      icon: Bug,
      label: language === 'ta' ? 'பூச்சி & நோய் கட்டுப்பாடு' : language === 'hi' ? 'कीट व रोग नियंत्रण' : language === 'ml' ? 'കീട നിയന്ത്രണം' : 'Pests & Diseases',
      questions: [
        language === 'ta' ? 'வேப்ப எண்ணெய் கரைசல் தயாரித்து தெளிப்பது எப்படி?' :
        language === 'hi' ? 'नीम तेल का घोल कैसे बनाएं और छिड़काव करें?' :
        language === 'ml' ? 'വേപ്പെണ്ണ മിശ്രിതം എങ്ങനെ തയ്യാറാക്കാം?' :
        'How to prepare and spray organic neem oil solution?',

        language === 'ta' ? 'பருத்தியில் சாறு உறிஞ்சும் பூச்சிகளை கட்டுப்படுத்துவது எப்படி?' :
        language === 'hi' ? 'कपास में रस चूसक कीटों को कैसे नियंत्रित करें?' :
        language === 'ml' ? 'കോട്ടണിൽ കീടങ്ങളെ എങ്ങനെ നിയന്ത്രിക്കാം?' :
        'How to manage sucking pests in cotton organically?',
      ],
    },
    {
      icon: FlaskConical,
      label: language === 'ta' ? 'இயற்கை உரங்கள்' : language === 'hi' ? 'जैविक खाद' : language === 'ml' ? 'ജൈവവളങ്ങൾ' : 'Fertilizers',
      questions: [
        language === 'ta' ? 'ஜீவாமிர்தம் தயாரிக்கும் எளிய முறை என்ன?' :
        language === 'hi' ? 'जीवामृत बनाने की सही विधि क्या है?' :
        language === 'ml' ? 'ജീവാമൃതം എങ്ങനെ ഉണ്ടാക്കാം?' :
        'How to prepare Jeevamrutha organic fertilizer at home?',

        language === 'ta' ? 'கரும்பு பயிருக்கு தழைச்சத்து மற்றும் பொட்டாஷ் உரம் எப்போது இட வேண்டும்?' :
        language === 'hi' ? 'गन्ने की फसल में नाइट्रोजन और पोटाश कब डालना चाहिए?' :
        language === 'ml' ? 'കരിമ്പിന് വളപ്രയോഗം എപ്പോഴാണ് നടത്തേണ്ടത്?' :
        'What is the recommended NPK application timing for sugarcane?',
      ],
    },
    {
      icon: Droplet,
      label: language === 'ta' ? 'நீர்ப்பாசனம்' : language === 'hi' ? 'सिंचाई प्रबंधन' : language === 'ml' ? 'ജലസേചനം' : 'Irrigation',
      questions: [
        language === 'ta' ? 'சொட்டு நீர்ப்பாசனத்தின் நன்மைகள் மற்றும் பராமரிப்பு என்ன?' :
        language === 'hi' ? 'ड्रिप सिंचाई के क्या फायदे हैं और इसका रखरखाव कैसे करें?' :
        language === 'ml' ? 'തുള്ളിനനയുടെ ഗുണങ്ങൾ എന്തൊക്കെയാണ്?' :
        'What are the benefits and maintenance tips for drip irrigation?',
      ],
    },
  ];

  // Helper to format assistant responses
  const renderFormattedContent = (content: string) => {
    const lines = content.split('\n');
    return (
      <div className="space-y-2 text-sm leading-relaxed">
        {lines.map((line, idx) => {
          const trimmed = line.trim();
          if (!trimmed) return <div key={idx} className="h-1" />;

          // Heading ###
          if (trimmed.startsWith('###')) {
            return (
              <h4 key={idx} className="font-bold text-base text-emerald-800 dark:text-emerald-300 mt-2">
                {trimmed.replace(/^###\s*/, '')}
              </h4>
            );
          }
          if (trimmed.startsWith('##')) {
            return (
              <h3 key={idx} className="font-extrabold text-lg text-emerald-900 dark:text-emerald-200 mt-3 border-b border-emerald-100 dark:border-emerald-800/40 pb-1">
                {trimmed.replace(/^##\s*/, '')}
              </h3>
            );
          }

          // Bullet point
          if (trimmed.startsWith('- ') || trimmed.startsWith('* ') || trimmed.startsWith('• ')) {
            const text = trimmed.replace(/^[-*•]\s*/, '');
            const boldFormatted = text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
            return (
              <div key={idx} className="flex items-start gap-2 ml-2">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 mt-2 flex-shrink-0" />
                <span dangerouslySetInnerHTML={{ __html: boldFormatted }} />
              </div>
            );
          }

          // Numbered list
          if (/^\d+\.\s/.test(trimmed)) {
            const num = trimmed.match(/^(\d+)\.\s/)?.[1];
            const text = trimmed.replace(/^\d+\.\s*/, '');
            const boldFormatted = text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
            return (
              <div key={idx} className="flex items-start gap-2 ml-2">
                <span className="font-bold text-emerald-600 dark:text-emerald-400 text-xs mt-0.5 min-w-[16px]">
                  {num}.
                </span>
                <span dangerouslySetInnerHTML={{ __html: boldFormatted }} />
              </div>
            );
          }

          // Regular paragraph with bold support
          const boldFormatted = trimmed.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
          return <p key={idx} dangerouslySetInnerHTML={{ __html: boldFormatted }} />;
        })}
      </div>
    );
  };

  return (
    <div className="flex h-[calc(100vh-64px)] bg-slate-50 dark:bg-slate-950 overflow-hidden relative">
      {/* ── Left Sidebar: Sessions (ChatGPT-Style) ── */}
      <aside
        className={`fixed inset-y-0 left-0 z-30 w-72 bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 flex flex-col transition-transform duration-300 ease-in-out md:static md:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {/* Sidebar Header */}
        <div className="p-3.5 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-xl bg-emerald-600 flex items-center justify-center text-white shadow-soft-xs">
              <Sprout size={18} />
            </div>
            <div>
              <h2 className="text-sm font-bold text-slate-900 dark:text-white leading-tight">
                {t('app_name')}
              </h2>
              <p className="text-[10px] text-slate-500 dark:text-slate-400 font-medium">
                {languageName} • AI Chat
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            className="md:hidden p-1.5 text-slate-500 hover:text-slate-700 dark:hover:text-slate-300 rounded-lg"
          >
            <PanelLeftClose size={18} />
          </button>
        </div>

        {/* New Chat Button */}
        <div className="p-3">
          <button
            type="button"
            onClick={handleNewSession}
            className="w-full flex items-center justify-center gap-2 py-2.5 px-3 bg-gradient-to-r from-emerald-600 to-green-600 hover:from-emerald-500 hover:to-green-500 text-white text-xs font-bold rounded-xl shadow-glow-green transition-all active:scale-95"
          >
            <Plus size={16} />
            <span>{t('chat_new') || 'New Chat'}</span>
          </button>
        </div>

        {/* Sessions List */}
        <div className="flex-1 overflow-y-auto px-2 space-y-1 scrollbar-thin">
          <div className="px-2 py-1 text-[11px] font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wider">
            Conversations
          </div>
          {sessions.map(s => {
            const isActive = s.id === activeSessionId;
            return (
              <div
                key={s.id}
                onClick={() => {
                  setActiveSessionId(s.id);
                  setSidebarOpen(false);
                }}
                className={`group flex items-center justify-between p-2.5 rounded-xl cursor-pointer text-xs transition-all ${
                  isActive
                    ? 'bg-emerald-50 dark:bg-emerald-950/60 text-emerald-900 dark:text-emerald-200 font-bold border border-emerald-200/80 dark:border-emerald-800/80'
                    : 'text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 font-medium'
                }`}
              >
                <div className="flex items-center gap-2 min-w-0 flex-1">
                  <MessageSquare
                    size={14}
                    className={isActive ? 'text-emerald-600 dark:text-emerald-400 flex-shrink-0' : 'text-slate-400 flex-shrink-0'}
                  />
                  <span className="truncate">{s.title}</span>
                </div>

                {/* Delete button */}
                <button
                  type="button"
                  onClick={e => handleDeleteSession(s.id, e)}
                  className="opacity-0 group-hover:opacity-100 p-1 text-slate-400 hover:text-rose-500 rounded transition-opacity"
                  title="Delete chat"
                >
                  <Trash2 size={13} />
                </button>
              </div>
            );
          })}
        </div>

        {/* Sidebar Footer */}
        <div className="p-3 border-t border-slate-200 dark:border-slate-800 text-center">
          <p className="text-[10px] text-slate-400 dark:text-slate-500">
            Powered by AgroVision AI & Gemini
          </p>
        </div>
      </aside>

      {/* Overlay for mobile sidebar */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/40 z-20 md:hidden backdrop-blur-xs"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* ── Main Chat Area ── */}
      <div className="flex-1 flex flex-col min-w-0 bg-white dark:bg-slate-900">
        {/* Chat Header Bar */}
        <div className="h-14 px-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between bg-white/80 dark:bg-slate-900/80 backdrop-blur-md sticky top-0 z-10">
          <div className="flex items-center gap-2 min-w-0">
            <button
              type="button"
              onClick={() => setSidebarOpen(o => !o)}
              className="p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
              title="Toggle sidebar"
            >
              <PanelLeftOpen size={18} />
            </button>

            <div className="min-w-0">
              <h1 className="text-sm font-bold text-slate-900 dark:text-white truncate">
                {activeSession?.title || 'AgroVision AI Assistant'}
              </h1>
              {activeSession?.cropContext && (
                <p className="text-[11px] text-emerald-600 dark:text-emerald-400 font-medium truncate flex items-center gap-1">
                  <span>🌾 {translateCrop(activeSession.cropContext.crop)}</span>
                  <span>•</span>
                  <span>{translateDisease(activeSession.cropContext.disease)}</span>
                </p>
              )}
            </div>
          </div>

          <div className="flex items-center gap-1.5">
            {activeSession?.messages.length > 0 && (
              <button
                type="button"
                onClick={handleClearCurrentSession}
                className="flex items-center gap-1 px-2.5 py-1.5 text-xs text-slate-500 hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40 rounded-xl transition-colors font-medium"
                title="Clear messages in this conversation"
              >
                <RotateCcw size={13} />
                <span className="hidden sm:inline">{t('chat_clear') || 'Clear'}</span>
              </button>
            )}
          </div>
        </div>

        {/* Messages Stream */}
        <div className="flex-1 overflow-y-auto px-4 py-6 scrollbar-thin">
          <div className="max-w-3xl mx-auto space-y-6">
            {/* Empty State / Welcome Screen with Suggestions */}
            {activeSession?.messages.length === 0 && (
              <div className="py-8 animate-fade-in text-center">
                <div className="w-16 h-16 rounded-3xl bg-gradient-to-br from-emerald-400 to-green-600 flex items-center justify-center text-white mx-auto mb-4 shadow-glow-green">
                  <Bot size={32} />
                </div>
                <h2 className="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mb-2 font-display">
                  {t('chat_assistant') || 'AgroVision Agricultural AI'}
                </h2>
                <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 max-w-md mx-auto mb-8 leading-relaxed">
                  {language === 'ta'
                    ? 'விவசாயம், பயிர் நோய்கள், இயற்கை உரங்கள், நீர்ப்பாசனம் மற்றும் கள மேலாண்மை குறித்த உங்கள் சந்தேகங்களை என்னிடம் கேளுங்கள்.'
                    : language === 'hi'
                    ? 'फसल रोग, जैविक खाद, सिंचाई प्रबंधन और खेती से जुड़े अपने सभी प्रश्न पूछें।'
                    : language === 'ml'
                    ? 'വിള രോഗങ്ങൾ, ജൈവവളങ്ങൾ, കൃഷി രീതികൾ എന്നിവയെക്കുറിച്ച് ചോദിക്കാം.'
                    : 'Ask any questions about crop cultivation, disease diagnosis, organic remedies, fertilizer schedules, and field care.'}
                </p>

                {/* Categorized Agricultural Prompt Chips */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-left max-w-2xl mx-auto">
                  {suggestedCategories.map((cat, cIdx) => (
                    <div
                      key={cIdx}
                      className="bg-slate-50 dark:bg-slate-800/60 p-3.5 rounded-2xl border border-slate-200/80 dark:border-slate-700/80 hover:border-emerald-300 dark:hover:border-emerald-700 transition-colors"
                    >
                      <div className="flex items-center gap-2 mb-2 text-xs font-bold text-emerald-700 dark:text-emerald-400">
                        <cat.icon size={15} />
                        <span>{cat.label}</span>
                      </div>
                      <div className="space-y-1.5">
                        {cat.questions.map((q, qIdx) => (
                          <button
                            key={qIdx}
                            type="button"
                            onClick={() => handleSendMessage(q)}
                            className="w-full text-left p-2 rounded-xl text-xs text-slate-700 dark:text-slate-300 hover:bg-white dark:hover:bg-slate-700 border border-transparent hover:border-slate-200 dark:hover:border-slate-600 transition-all font-medium leading-relaxed group"
                          >
                            <span className="group-hover:text-emerald-600 dark:group-hover:text-emerald-400">
                              "{q}"
                            </span>
                          </button>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Rendered Messages */}
            {activeSession?.messages.map(msg => {
              const isUser = msg.role === 'user';
              const isSpeaking = speakingMsgId === msg.id;

              return (
                <div
                  key={msg.id}
                  className={`flex gap-3 sm:gap-4 animate-fade-in ${isUser ? 'justify-end' : 'justify-start'}`}
                >
                  {!isUser && (
                    <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-emerald-500 to-green-600 flex items-center justify-center text-white flex-shrink-0 shadow-soft-xs mt-1">
                      <Bot size={17} />
                    </div>
                  )}

                  <div className={`max-w-[85%] sm:max-w-[75%] space-y-2`}>
                    <div
                      className={`p-4 rounded-2xl text-xs sm:text-sm leading-relaxed shadow-soft-xs ${
                        isUser
                          ? 'bg-gradient-to-r from-emerald-600 to-green-600 text-white rounded-tr-xs font-medium'
                          : 'bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-100 rounded-tl-xs border border-slate-200/80 dark:border-slate-700/80'
                      }`}
                    >
                      {isUser ? (
                        <p className="whitespace-pre-wrap">{msg.content}</p>
                      ) : (
                        renderFormattedContent(msg.content)
                      )}
                    </div>

                    {/* Action buttons on bot messages */}
                    {!isUser && (
                      <div className="flex items-center gap-1 text-slate-400 dark:text-slate-500 pl-1">
                        <button
                          type="button"
                          onClick={() => handleCopy(msg.content, msg.id)}
                          className="p-1 hover:text-slate-700 dark:hover:text-slate-300 rounded transition-colors"
                          title="Copy reply"
                        >
                          {copiedId === msg.id ? (
                            <Check size={14} className="text-emerald-500" />
                          ) : (
                            <Copy size={14} />
                          )}
                        </button>

                        <button
                          type="button"
                          onClick={() => handleSpeak(msg.content, msg.id)}
                          className={`p-1 rounded transition-colors ${
                            isSpeaking ? 'text-emerald-600 dark:text-emerald-400 animate-pulse' : 'hover:text-slate-700 dark:hover:text-slate-300'
                          }`}
                          title={isSpeaking ? 'Stop speech' : 'Listen aloud'}
                        >
                          {isSpeaking ? <VolumeX size={14} /> : <Volume2 size={14} />}
                        </button>
                      </div>
                    )}
                  </div>

                  {isUser && (
                    <div className="w-8 h-8 rounded-xl bg-slate-200 dark:bg-slate-700 flex items-center justify-center text-slate-700 dark:text-slate-200 flex-shrink-0 shadow-soft-xs mt-1">
                      <User size={17} />
                    </div>
                  )}
                </div>
              );
            })}

            {/* Loading Indicator */}
            {isLoading && (
              <div className="flex gap-3 sm:gap-4 justify-start animate-fade-in">
                <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-emerald-500 to-green-600 flex items-center justify-center text-white flex-shrink-0 shadow-soft-xs mt-1">
                  <Bot size={17} />
                </div>
                <div className="bg-slate-100 dark:bg-slate-800 p-4 rounded-2xl rounded-tl-xs border border-slate-200/80 dark:border-slate-700/80 shadow-soft-xs">
                  <div className="flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full bg-emerald-500 animate-bounce" />
                    <span className="w-2 h-2 rounded-full bg-emerald-500 animate-bounce delay-150" />
                    <span className="w-2 h-2 rounded-full bg-emerald-500 animate-bounce delay-300" />
                    <span className="text-xs text-slate-500 dark:text-slate-400 font-medium ml-1">
                      {t('chat_thinking') || 'Thinking...'}
                    </span>
                  </div>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>
        </div>

        {/* Input Bar */}
        <div className="p-3 sm:p-4 border-t border-slate-200 dark:border-slate-800 bg-white/95 dark:bg-slate-900/95 backdrop-blur-md">
          <form
            onSubmit={e => {
              e.preventDefault();
              handleSendMessage();
            }}
            className="max-w-3xl mx-auto flex items-end gap-2 bg-slate-100 dark:bg-slate-800/90 rounded-2xl p-2 border border-slate-200/90 dark:border-slate-700/90 focus-within:border-emerald-500 focus-within:ring-2 focus-within:ring-emerald-500/20 transition-all shadow-soft-xs"
          >
            {/* Voice Input Mic */}
            <button
              type="button"
              onClick={toggleListening}
              className={`p-2.5 rounded-xl transition-all flex-shrink-0 ${
                isListening
                  ? 'bg-rose-500 text-white animate-pulse shadow-glow-rose'
                  : 'text-slate-500 hover:text-slate-700 dark:hover:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700'
              }`}
              title={isListening ? 'Stop listening' : 'Voice input (Speak in your language)'}
            >
              {isListening ? <MicOff size={18} /> : <Mic size={18} />}
            </button>

            {/* Textarea */}
            <textarea
              ref={inputRef}
              rows={1}
              value={inputText}
              onChange={e => {
                setInputText(e.target.value);
                e.target.style.height = 'auto';
                e.target.style.height = `${Math.min(e.target.scrollHeight, 120)}px`;
              }}
              onKeyDown={e => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  handleSendMessage();
                }
              }}
              placeholder={
                isListening
                  ? 'Listening... speak now'
                  : (t('chat_ask_placeholder') || 'Ask AgroVision AI anything about your crops...')
              }
              className="flex-1 max-h-28 bg-transparent text-xs sm:text-sm text-slate-900 dark:text-white placeholder-slate-400 dark:placeholder-slate-500 resize-none outline-none py-2 px-1 scrollbar-thin font-medium"
            />

            {/* Send Button */}
            <button
              type="submit"
              disabled={!inputText.trim() || isLoading}
              className="p-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-green-600 hover:from-emerald-500 hover:to-green-500 text-white disabled:opacity-40 disabled:cursor-not-allowed shadow-glow-green transition-all active:scale-95 flex-shrink-0"
              title="Send message"
            >
              <Send size={16} />
            </button>
          </form>

          <p className="text-[10px] text-center text-slate-400 dark:text-slate-500 mt-2 max-w-md mx-auto">
            AgroVision AI provides agricultural guidance. For critical field interventions, verify with local extension specialists.
          </p>
        </div>
      </div>
    </div>
  );
}
