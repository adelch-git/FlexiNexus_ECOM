export type Locale = 'fr' | 'en';

export const messages = {
  fr: {
    appName: 'Gift Genie',
    features: {
      ai: {
        title: 'IA Next-Gen',
        desc: 'Intelligence artificielle avancée pour des recommandations ultra-personnalisées',
      },
      precision: {
        title: 'Précision Laser',
        desc: 'Analyse sémantique profonde de vos besoins pour des suggestions parfaites',
      },
      realtime: {
        title: 'Temps Réel',
        desc: 'Recherche instantanée parmi millions de produits avec mise à jour live',
      },
      emotions: {
        title: 'Émotions Comprises',
        desc: 'Compréhension des relations et occasions pour des cadeaux qui touchent',
      },
    },
    stats: {
      analyzed: 'Produits analysés',
      satisfaction: 'Satisfaction client',
      responseTime: 'Temps de réponse',
      gifts: 'Cadeaux trouvés',
    },
    api: {
      network: 'Problème de connexion. Vérifiez votre internet.',
      badRequest: 'Requête invalide',
      unauthorized: 'Accès non autorisé',
      forbidden: 'Accès interdit',
      notFound: 'Ressource non trouvée',
      rateLimit: 'Trop de requêtes. Veuillez patienter.',
      serverError: 'Erreur serveur. Réessayez dans quelques instants.',
      serviceUnavailable: 'Service temporairement indisponible',
    },
  },
  en: {
    appName: 'Gift Genie',
    features: {
      ai: {
        title: 'Next‑Gen AI',
        desc: 'Advanced AI for ultra‑personalized recommendations',
      },
      precision: {
        title: 'Laser Precision',
        desc: 'Deep semantic analysis for perfect suggestions',
      },
      realtime: {
        title: 'Real‑Time',
        desc: 'Instant search across millions of products with live updates',
      },
      emotions: {
        title: 'Understands Emotions',
        desc: 'Understands relations and occasions for gifts that matter',
      },
    },
    stats: {
      analyzed: 'Products analyzed',
      satisfaction: 'Customer satisfaction',
      responseTime: 'Response time',
      gifts: 'Gifts found',
    },
    api: {
      network: 'Connection problem. Check your internet.',
      badRequest: 'Invalid request',
      unauthorized: 'Unauthorized',
      forbidden: 'Forbidden',
      notFound: 'Resource not found',
      rateLimit: 'Too many requests. Please wait.',
      serverError: 'Server error. Try again soon.',
      serviceUnavailable: 'Service temporarily unavailable',
    },
  },
};

// Default locale
export const defaultLocale: Locale = 'fr';

// Get translations for locale
export function getMessages(locale: Locale = defaultLocale) {
  return messages[locale] || messages[defaultLocale];
}

// Simplified translation helper
export const t = messages[defaultLocale];

// Translation function with fallback
export function translate(key: string, locale: Locale = defaultLocale): string {
  const keys = key.split('.');
  let value: any = messages[locale];
  
  for (const k of keys) {
    if (value && typeof value === 'object' && k in value) {
      value = value[k];
    } else {
      // Fallback to default locale
      value = messages[defaultLocale];
      for (const fallbackKey of keys) {
        if (value && typeof value === 'object' && fallbackKey in value) {
          value = value[fallbackKey];
        } else {
          return key; // Return key if not found
        }
      }
      break;
    }
  }
  
  return typeof value === 'string' ? value : key;
}

