'use client';

import * as React from 'react';
import { motion } from 'framer-motion';
import { ExternalLink, Star, TrendingUp, Sparkles } from 'lucide-react';
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Separator } from '@/components/ui/separator';
import { staggerContainer, staggerItem } from '@/lib/animations';
import { formatCurrency } from '@/lib/utils';
import type { SearchResponse } from '@/types';

interface SearchResultsProps {
  results: SearchResponse;
}

export function SearchResults({ results }: SearchResultsProps) {
  if (!results || !results.items || results.items.length === 0) {
    return (
      <motion.div
        className="text-center py-12"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <Sparkles className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
        <p className="text-muted-foreground">Aucun résultat trouvé</p>
      </motion.div>
    );
  }

  return (
    <div className="w-full max-w-7xl mx-auto px-4">
      {/* AI Summary */}
      {results.ai_summary && (
        <motion.div
          className="mb-8"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <Card className="bg-primary/5 border-primary/20">
            <CardContent className="pt-6">
              <div className="flex items-start gap-3">
                <Sparkles className="h-5 w-5 text-primary mt-0.5 flex-shrink-0" />
                <div>
                  <h3 className="font-semibold mb-1 text-foreground">Recommandations IA</h3>
                  <p className="text-sm text-muted-foreground">{results.ai_summary}</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      )}

      {/* Results Header */}
      <motion.div
        className="flex items-center justify-between mb-6"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
      >
        <div>
          <h2 className="text-2xl font-bold text-foreground">
            {results.total_count || results.items.length} Recommandations
          </h2>
          {results.timings && (
            <p className="text-sm text-muted-foreground mt-1">
              Trouvé en {results.timings.total_ms || 0}ms
            </p>
          )}
        </div>
      </motion.div>

      {/* Results Grid */}
      <motion.div
        className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6"
        variants={staggerContainer}
        initial="hidden"
        animate="visible"
      >
        {results.items.map((item: any, index) => (
          <ProductCard key={item.id || index} recommendation={item} index={index} />
        ))}
      </motion.div>
    </div>
  );
}

interface ProductCardProps {
  recommendation: any;
  index: number;
}

function ProductCard({ recommendation }: ProductCardProps) {
  const { product, reason, score, bullets, badges } = recommendation;

  return (
    <motion.div variants={staggerItem} whileHover="hover" initial="rest">
      <Card className="h-full flex flex-col overflow-hidden transition-smooth hover-lift">
        {/* Product Image */}
        {product?.image && (
          <div className="relative aspect-square w-full overflow-hidden bg-muted">
            <img
              src={product.image}
              alt={product.title || 'Produit'}
              className="w-full h-full object-cover transition-transform duration-300 hover:scale-105"
            />
            {/* Score Badge */}
            {score && (
              <Badge className="absolute top-2 right-2" variant="success">
                <Star className="h-3 w-3 mr-1 fill-current" />
                {Math.round(score * 100)}%
              </Badge>
            )}
          </div>
        )}

        <CardHeader className="flex-grow">
          {/* Product Title */}
          <CardTitle className="text-base line-clamp-2 mb-2">
            {product?.title || 'Produit'}
          </CardTitle>

          {/* Price & Rating */}
          <div className="flex items-center justify-between text-sm mb-3">
            {product?.price && (
              <span className="text-lg font-bold text-primary">
                {formatCurrency(product.price, product.currency || 'EUR')}
              </span>
            )}
            {product?.rating && (
              <div className="flex items-center gap-1 text-muted-foreground">
                <Star className="h-4 w-4 fill-warning-500 text-warning-500" />
                <span>{product.rating.toFixed(1)}</span>
                {product?.reviews_count && (
                  <span className="text-xs">({product.reviews_count})</span>
                )}
              </div>
            )}
          </div>

          <Separator className="my-3" />

          {/* AI Recommendation Reason */}
          {reason && (
            <div className="mb-3">
              <p className="text-sm text-muted-foreground line-clamp-2">{reason}</p>
            </div>
          )}

          {/* Bullets */}
          {bullets && bullets.length > 0 && (
            <ul className="space-y-1 mb-3">
              {bullets.slice(0, 3).map((bullet: string, idx: number) => (
                <li key={idx} className="text-xs text-muted-foreground flex items-start gap-2">
                  <TrendingUp className="h-3 w-3 text-primary mt-0.5 flex-shrink-0" />
                  <span className="line-clamp-1">{bullet}</span>
                </li>
              ))}
            </ul>
          )}

          {/* Badges */}
          {badges && badges.length > 0 && (
            <div className="flex flex-wrap gap-1">
              {badges.slice(0, 3).map((badge: string, idx: number) => (
                <Badge key={idx} variant="secondary" className="text-xs">
                  {badge}
                </Badge>
              ))}
            </div>
          )}
        </CardHeader>

        <CardFooter className="pt-0">
          <Button
            variant="default"
            className="w-full"
            onClick={() => window.open(product?.url || '#', '_blank')}
          >
            Voir le produit
            <ExternalLink className="ml-2 h-4 w-4" />
          </Button>
        </CardFooter>
      </Card>
    </motion.div>
  );
}

