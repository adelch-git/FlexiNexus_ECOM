'use client';

import * as React from 'react';
import { motion } from 'framer-motion';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';
import { Container } from '@/components/layout';
import { AlertTriangle, Home, RefreshCcw } from 'lucide-react';

interface ErrorProps {
  error: Error & { digest?: string };
  reset: () => void;
}

export default function Error({ error, reset }: ErrorProps) {
  React.useEffect(() => {
    // Log error to monitoring service (e.g., Sentry)
    if (process.env.NODE_ENV === 'production') {
      console.error('Error:', error);
    }
  }, [error]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-background p-4">
      <Container maxWidth="md">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
        >
          <Card className="text-center">
            <CardHeader>
              <div className="flex justify-center mb-4">
                <div className="rounded-full bg-destructive/10 p-4">
                  <AlertTriangle className="h-12 w-12 text-destructive" />
                </div>
              </div>
              <CardTitle className="text-3xl">
                Oups ! Une erreur s'est produite
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-muted-foreground mb-4">
                Nous sommes désolés, quelque chose s'est mal passé.
              </p>
              {process.env.NODE_ENV === 'development' && error.message && (
                <div className="mt-4 p-4 bg-muted rounded-md text-left">
                  <p className="text-sm font-mono text-foreground break-all">
                    {error.message}
                  </p>
                </div>
              )}
            </CardContent>
            <CardFooter className="flex justify-center gap-4">
              <Button onClick={reset} size="lg">
                <RefreshCcw className="mr-2 h-4 w-4" />
                Réessayer
              </Button>
              <Button onClick={() => (window.location.href = '/')} variant="outline" size="lg">
                <Home className="mr-2 h-4 w-4" />
                Accueil
              </Button>
            </CardFooter>
          </Card>
        </motion.div>
      </Container>
    </div>
  );
}

