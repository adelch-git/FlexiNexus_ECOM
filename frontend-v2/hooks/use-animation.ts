import { useEffect, useState } from 'react';
import { prefersReducedMotion } from '@/lib/animations';

/**
 * Hook to check if animations should be reduced
 */
export function useReducedMotion(): boolean {
  const [shouldReduce, setShouldReduce] = useState(false);

  useEffect(() => {
    setShouldReduce(prefersReducedMotion());

    const mediaQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
    const handleChange = () => setShouldReduce(mediaQuery.matches);

    mediaQuery.addEventListener('change', handleChange);
    return () => mediaQuery.removeEventListener('change', handleChange);
  }, []);

  return shouldReduce;
}

/**
 * Hook for stagger animation delays
 */
export function useStaggerDelay(index: number, baseDelay: number = 0.1): number {
  return index * baseDelay;
}

