'use client';

import * as React from 'react';
import { motion } from 'framer-motion';
import { Search, Sparkles, Mic, MicOff } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Card } from '@/components/ui/card';
import { LoadingSpinner } from '@/components/ui/loading-spinner';
import { useAppStore } from '@/store/useAppStore';
import { searchRecommendations } from '@/lib/api';
import { fadeInUp } from '@/lib/animations';
import type { SearchRequest } from '@/types';
import toast from 'react-hot-toast';

interface SearchInterfaceProps {
  onResults?: (results: any) => void;
}

export function SearchInterface({ onResults }: SearchInterfaceProps) {
  const {
    searchQuery,
    setSearchQuery,
    isLoading,
    setLoading,
    setError,
    setResults,
    addToHistory,
    isVoiceSearchActive,
    setVoiceSearchActive,
  } = useAppStore();

  const [suggestions] = React.useState<string[]>([]);
  const [showSuggestions, setShowSuggestions] = React.useState(false);
  const [activeIndex, setActiveIndex] = React.useState(-1);

  // Voice search setup
  React.useEffect(() => {
    if (typeof window === 'undefined') return;

    const SpeechRecognition =
      (window as any).webkitSpeechRecognition || (window as any).SpeechRecognition;

    if (!SpeechRecognition) return;

    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.lang = 'fr-FR';

    recognition.onstart = () => {
      setVoiceSearchActive(true);
      toast.success('🎤 Écoute en cours...', { id: 'voice-start' });
    };

    recognition.onresult = (event: any) => {
      const transcript = event.results[0]?.item(0)?.transcript || '';
      setSearchQuery(transcript);
    };

    recognition.onend = () => {
      setVoiceSearchActive(false);
      toast.dismiss('voice-start');
    };

    recognition.onerror = () => {
      setVoiceSearchActive(false);
      toast.error('Erreur de reconnaissance vocale');
    };

    (window as any).giftGenieRecognition = recognition;
  }, [setSearchQuery, setVoiceSearchActive]);

  const handleSearch = async (query?: string) => {
    const q = (query ?? searchQuery).trim();
    if (!q) {
      toast.error('Veuillez décrire votre besoin');
      return;
    }

    setLoading(true);
    setError(null);
    setShowSuggestions(false);

    try {
      const req: SearchRequest = {
        query: q,
        mode: 'gift',
        page_size: 12,
      };

      const start = Date.now();
      const data = await searchRecommendations(req);
      const ms = Date.now() - start;

      setResults(data);
      addToHistory(q);
      onResults?.(data);

      toast.success(`${data.items?.length || 0} recommandations trouvées en ${ms}ms`, {
        duration: 2500,
      });
    } catch (e: any) {
      setError(e.message || 'Erreur de recherche');
      toast.error(e.message || 'Erreur lors de la recherche');
    } finally {
      setLoading(false);
    }
  };

  const toggleVoiceSearch = () => {
    const recognition = (window as any).giftGenieRecognition;
    if (!recognition) {
      toast.error('Reconnaissance vocale non supportée');
      return;
    }

    if (isVoiceSearchActive) {
      recognition.stop();
    } else {
      recognition.start();
    }
  };

  return (
    <motion.div
      className="w-full max-w-3xl mx-auto"
      initial="hidden"
      animate="visible"
      variants={fadeInUp}
    >
      <Card className="p-6 bg-card border-border shadow-elevated">
        {/* Header */}
        <div className="text-center mb-6">
          <div className="flex items-center justify-center gap-2 mb-3">
            <Sparkles className="h-7 w-7 text-primary" />
            <h2 className="text-2xl font-bold text-foreground">Gift Genie</h2>
          </div>
          <p className="text-sm text-muted-foreground">
            Décrivez votre besoin, notre IA trouve les cadeaux parfaits
          </p>
        </div>

        {/* Search Bar */}
        <div className="relative mb-4">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-muted-foreground" />
            <Input
              type="text"
              placeholder="Ex: un cadeau original pour un homme de 30 ans fan de tech"
              value={searchQuery}
              onChange={(e) => {
                setSearchQuery(e.target.value);
                setActiveIndex(-1);
              }}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  e.preventDefault();
                  if (activeIndex > -1 && suggestions[activeIndex]) {
                    handleSearch(suggestions[activeIndex]);
                  } else {
                    handleSearch();
                  }
                } else if (e.key === 'ArrowDown') {
                  e.preventDefault();
                  setActiveIndex((prev) => (prev < suggestions.length - 1 ? prev + 1 : prev));
                } else if (e.key === 'ArrowUp') {
                  e.preventDefault();
                  setActiveIndex((prev) => (prev > 0 ? prev - 1 : -1));
                } else if (e.key === 'Escape') {
                  setShowSuggestions(false);
                }
              }}
              className="pl-10 pr-12 h-12 text-base"
              aria-label="Champ de recherche de cadeaux"
            />
            <Button
              variant="ghost"
              size="icon"
              onClick={toggleVoiceSearch}
              className="absolute right-2 top-1/2 -translate-y-1/2"
              aria-label={
                isVoiceSearchActive ? 'Désactiver la recherche vocale' : 'Activer la recherche vocale'
              }
            >
              {isVoiceSearchActive ? (
                <MicOff className="h-5 w-5 text-destructive" />
              ) : (
                <Mic className="h-5 w-5 text-muted-foreground hover:text-foreground transition-smooth" />
              )}
            </Button>
          </div>

          {/* Suggestions dropdown */}
          {showSuggestions && suggestions.length > 0 && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              className="absolute z-50 w-full bg-popover border border-border rounded-lg mt-2 shadow-elevated max-h-60 overflow-y-auto"
            >
              {suggestions.map((s, idx) => (
                <button
                  key={s}
                  onClick={() => handleSearch(s)}
                  onMouseEnter={() => setActiveIndex(idx)}
                  className={`w-full px-4 py-2 text-left text-sm transition-smooth ${
                    activeIndex === idx
                      ? 'bg-accent text-accent-foreground'
                      : 'hover:bg-accent/50'
                  }`}
                >
                  {s}
                </button>
              ))}
            </motion.div>
          )}
        </div>

        {/* Search Button */}
        <Button
          onClick={() => handleSearch()}
          disabled={isLoading}
          size="lg"
          className="w-full"
        >
          {isLoading ? (
            <>
              <LoadingSpinner size="sm" className="mr-2" />
              Recherche en cours...
            </>
          ) : (
            <>
              <Search className="mr-2 h-4 w-4" />
              Rechercher le cadeau parfait
            </>
          )}
        </Button>

        {/* Quick filters */}
        <div className="flex flex-wrap gap-2 mt-4">
          <Badge variant="secondary" className="cursor-pointer hover:bg-accent">
            Homme
          </Badge>
          <Badge variant="secondary" className="cursor-pointer hover:bg-accent">
            Femme
          </Badge>
          <Badge variant="secondary" className="cursor-pointer hover:bg-accent">
            Anniversaire
          </Badge>
          <Badge variant="secondary" className="cursor-pointer hover:bg-accent">
            Tech
          </Badge>
          <Badge variant="secondary" className="cursor-pointer hover:bg-accent">
            Mode
          </Badge>
        </div>
      </Card>
    </motion.div>
  );
}

