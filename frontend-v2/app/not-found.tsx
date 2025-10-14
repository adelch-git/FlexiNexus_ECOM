import { Button } from '@/components/ui/button';
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';
import { Container } from '@/components/layout';
import { FileQuestion, Home, ArrowLeft } from 'lucide-react';
import Link from 'next/link';

export default function NotFound() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-background p-4">
      <Container maxWidth="md">
        <Card className="text-center">
          <CardHeader>
            <div className="flex justify-center mb-4">
              <div className="rounded-full bg-muted p-4">
                <FileQuestion className="h-12 w-12 text-muted-foreground" />
              </div>
            </div>
            <div className="text-6xl font-bold text-primary mb-2">404</div>
            <CardTitle className="text-3xl">Page non trouvée</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-muted-foreground">
              Désolé, la page que vous recherchez n'existe pas ou a été déplacée.
            </p>
          </CardContent>
          <CardFooter className="flex justify-center gap-4">
            <Link href="/">
              <Button size="lg">
                <Home className="mr-2 h-4 w-4" />
                Retour à l'accueil
              </Button>
            </Link>
            <Button onClick={() => window.history.back()} variant="outline" size="lg">
              <ArrowLeft className="mr-2 h-4 w-4" />
              Retour
            </Button>
          </CardFooter>
        </Card>
      </Container>
    </div>
  );
}

