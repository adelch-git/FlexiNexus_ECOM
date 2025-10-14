import { LoadingSpinner } from '@/components/ui/loading-spinner';
import { Container } from '@/components/layout';

export default function Loading() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-background">
      <Container className="text-center">
        <LoadingSpinner size="lg" className="mb-4" />
        <p className="text-muted-foreground">Chargement...</p>
      </Container>
    </div>
  );
}

