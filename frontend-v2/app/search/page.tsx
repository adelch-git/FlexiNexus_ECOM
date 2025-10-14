'use client';

import * as React from 'react';
import { motion } from 'framer-motion';
import { SearchInterface } from '@/components/features/search-interface';
import { SearchResults } from '@/components/features/search-results';
import { Container } from '@/components/layout';
import { useAppStore } from '@/store/useAppStore';
import { fadeInUp } from '@/lib/animations';

export default function SearchPage() {
  const { results, isLoading, error } = useAppStore();

  return (
    <div className="min-h-screen bg-background">
      {/* Hero Section */}
      <motion.section
        className="bg-gradient-to-b from-primary/5 to-background pt-16 pb-8"
        initial="hidden"
        animate="visible"
        variants={fadeInUp}
      >
        <Container maxWidth="2xl">
          <div className="text-center mb-8">
            <h1 className="text-4xl md:text-5xl font-bold text-foreground mb-4">
              Trouvez le cadeau <span className="text-primary">parfait</span>
            </h1>
            <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
              Notre IA analyse des millions de produits pour vous recommander les cadeaux qui feront vraiment plaisir
            </p>
          </div>

          <SearchInterface />
        </Container>
      </motion.section>

      {/* Results Section */}
      <section className="py-8">
        <Container maxWidth="2xl">
          {error && (
            <motion.div
              className="mb-8 p-6 bg-destructive/10 border border-destructive/20 rounded-lg"
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
            >
              <h3 className="text-lg font-semibold text-destructive mb-2">
                Une erreur s'est produite
              </h3>
              <p className="text-destructive/80">{error}</p>
            </motion.div>
          )}

          {isLoading && (
            <motion.div
              className="text-center py-12"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
            >
              <div className="inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-primary border-r-transparent mb-4" />
              <p className="text-muted-foreground">Recherche en cours...</p>
            </motion.div>
          )}

          {!isLoading && !error && results && results.items && results.items.length > 0 && (
            <SearchResults results={results} />
          )}

          {!isLoading && !error && !results && (
            <motion.div
              className="text-center py-12"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
            >
              <p className="text-muted-foreground">
                Commencez par décrire votre recherche ci-dessus
              </p>
            </motion.div>
          )}
        </Container>
      </section>
    </div>
  );
}

