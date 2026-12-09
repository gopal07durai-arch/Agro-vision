import { useState, useRef, useEffect, useMemo } from 'react';
import { Globe, Check, Search, X, Sparkles } from 'lucide-react';
import { useLanguage } from '../i18n/useLanguage';
import { SUPPORTED_LANGUAGES, type LanguageCode } from '../i18n/types';

export function Translator() {
  const { language, setLanguage, t } = useLanguage();
  const [isOpen, setIsOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const searchInputRef = useRef<HTMLInputElement>(null);

  const currentLangInfo = useMemo(() => {
    return SUPPORTED_LANGUAGES.find((l) => l.code === language) || SUPPORTED_LANGUAGES[0];
  }, [language]);

  // Focus search input when modal opens
  useEffect(() => {
    if (isOpen) {
      setTimeout(() => searchInputRef.current?.focus(), 80);
    } else {
      setSearchQuery('');
    }
  }, [isOpen]);

  // Close on Escape key
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isOpen) {
        setIsOpen(false);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen]);

  // Filter languages by English name, native name, code, or script
  const filteredLanguages = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return SUPPORTED_LANGUAGES;
    return SUPPORTED_LANGUAGES.filter(
      (l) =>
        l.name.toLowerCase().includes(q) ||
        l.nativeName.toLowerCase().includes(q) ||
        l.code.toLowerCase().includes(q) ||
        l.script.toLowerCase().includes(q)
    );
  }, [searchQuery]);

  const handleLanguageSelect = (code: LanguageCode) => {
    setLanguage(code);
    setIsOpen(false);
  };

  return (
    <>
      {/* Header Trigger Button */}
      <button
        type="button"
        onClick={() => setIsOpen(true)}
        className="flex items-center gap-2 px-3 py-2 rounded-2xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-800 dark:text-slate-100 border border-slate-200/80 dark:border-slate-700/80 transition-all font-medium text-xs sm:text-sm shadow-soft-sm active:scale-95 group"
        title={`${t('settings_language')}: ${currentLangInfo.nativeName} (${currentLangInfo.name})`}
        aria-label={t('a11y_change_language')}
        id="header-translator-btn"
      >
        <div className="w-5 h-5 rounded-lg bg-emerald-500/10 dark:bg-emerald-400/20 flex items-center justify-center text-emerald-600 dark:text-emerald-400 group-hover:scale-110 transition-transform">
          <Globe size={14} />
        </div>
        <span className="font-bold text-xs sm:text-sm tracking-tight text-slate-900 dark:text-white">
          {currentLangInfo.nativeName}
        </span>
        <span className="text-[10px] text-slate-400 dark:text-slate-500 hidden xl:inline">
          ({currentLangInfo.name})
        </span>
      </button>

      {/* Searchable Language Modal Dialog */}
      {isOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6 bg-slate-950/60 backdrop-blur-md animate-fade-in">
          {/* Overlay click to close */}
          <div className="fixed inset-0" onClick={() => setIsOpen(false)} />

          <div
            className="relative w-full max-w-xl bg-white dark:bg-slate-900 rounded-3xl shadow-soft-2xl border border-slate-200/90 dark:border-slate-800 overflow-hidden z-10 flex flex-col max-h-[85vh] animate-scale-up"
            role="dialog"
            aria-modal="true"
            aria-labelledby="language-modal-title"
          >
            {/* Modal Header */}
            <div className="p-5 sm:p-6 pb-4 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between bg-slate-50/50 dark:bg-slate-950/30">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-2xl bg-gradient-to-br from-emerald-500 to-green-600 flex items-center justify-center text-white shadow-glow-green">
                  <Globe size={20} />
                </div>
                <div>
                  <h3
                    id="language-modal-title"
                    className="text-base sm:text-lg font-black font-display text-slate-900 dark:text-white leading-tight"
                  >
                    {t('select_language')}
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 font-medium">
                    22 Scheduled Languages of India + English
                  </p>
                </div>
              </div>

              <button
                type="button"
                onClick={() => setIsOpen(false)}
                className="p-2 rounded-xl text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                aria-label={t('close')}
              >
                <X size={18} />
              </button>
            </div>

            {/* Search Input Bar */}
            <div className="p-4 border-b border-slate-100 dark:border-slate-800 bg-white dark:bg-slate-900">
              <div className="relative flex items-center">
                <Search size={16} className="absolute left-3.5 text-slate-400 pointer-events-none" />
                <input
                  ref={searchInputRef}
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search by language name or native script..."
                  className="w-full pl-10 pr-9 py-2.5 rounded-2xl bg-slate-100 dark:bg-slate-800/80 border border-slate-200/80 dark:border-slate-700 text-xs sm:text-sm text-slate-900 dark:text-white placeholder-slate-400 outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-500/20 transition-all font-medium"
                />
                {searchQuery && (
                  <button
                    type="button"
                    onClick={() => setSearchQuery('')}
                    className="absolute right-3 p-1 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
                  >
                    <X size={14} />
                  </button>
                )}
              </div>
            </div>

            {/* Language Grid / List */}
            <div className="flex-1 overflow-y-auto p-3 sm:p-4 grid grid-cols-1 sm:grid-cols-2 gap-2 scrollbar-thin">
              {filteredLanguages.length === 0 ? (
                <div className="col-span-full py-12 text-center text-slate-400 dark:text-slate-500">
                  <p className="text-sm font-bold">No language found matching "{searchQuery}"</p>
                  <p className="text-xs mt-1">Try searching by English or native script</p>
                </div>
              ) : (
                filteredLanguages.map((lang) => {
                  const isSelected = language === lang.code;
                  return (
                    <button
                      key={lang.code}
                      type="button"
                      onClick={() => handleLanguageSelect(lang.code)}
                      className={`flex items-center justify-between p-3 rounded-2xl text-left transition-all border ${
                        isSelected
                          ? 'bg-emerald-50/90 dark:bg-emerald-950/60 border-emerald-300 dark:border-emerald-700 text-emerald-900 dark:text-emerald-100 shadow-soft-xs'
                          : 'bg-white dark:bg-slate-900/60 border-slate-200/70 dark:border-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800/60 hover:border-slate-300 dark:hover:border-slate-700'
                      }`}
                    >
                      <div className="flex items-center gap-3 min-w-0">
                        <span className="text-lg flex-shrink-0">{lang.flag}</span>
                        <div className="min-w-0">
                          <p className="font-bold text-xs sm:text-sm text-slate-900 dark:text-white truncate">
                            {lang.nativeName}
                          </p>
                          <p className="text-[11px] text-slate-500 dark:text-slate-400 truncate flex items-center gap-1.5 mt-0.5">
                            <span>{lang.name}</span>
                            {lang.dir === 'rtl' && (
                              <span className="text-[9px] font-bold px-1.5 py-0.2 bg-amber-100 dark:bg-amber-950/80 text-amber-700 dark:text-amber-300 rounded">
                                RTL
                              </span>
                            )}
                          </p>
                        </div>
                      </div>

                      {isSelected && (
                        <div className="w-6 h-6 rounded-full bg-emerald-600 flex items-center justify-center text-white flex-shrink-0 shadow-soft-xs">
                          <Check size={14} />
                        </div>
                      )}
                    </button>
                  );
                })
              )}
            </div>

            {/* Modal Footer */}
            <div className="p-3.5 px-6 border-t border-slate-100 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/40 text-center">
              <p className="text-[11px] text-slate-400 dark:text-slate-500 font-medium">
                Active language: <strong className="text-slate-700 dark:text-slate-300">{currentLangInfo.nativeName} ({currentLangInfo.name})</strong> • Instant application-wide update
              </p>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
