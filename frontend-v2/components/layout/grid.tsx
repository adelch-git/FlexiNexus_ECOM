import * as React from 'react';
import { cn } from '@/lib/utils';

export interface GridProps extends React.HTMLAttributes<HTMLDivElement> {
  cols?: 1 | 2 | 3 | 4 | 5 | 6 | 12;
  gap?: 'none' | 'xs' | 'sm' | 'md' | 'lg' | 'xl' | '2xl';
  responsive?: boolean;
}

export function Grid({
  children,
  className,
  cols = 3,
  gap = 'md',
  responsive = true,
  ...props
}: GridProps) {
  return (
    <div
      className={cn(
        'grid',
        {
          'grid-cols-1': !responsive && cols === 1,
          'grid-cols-2': !responsive && cols === 2,
          'grid-cols-3': !responsive && cols === 3,
          'grid-cols-4': !responsive && cols === 4,
          'grid-cols-5': !responsive && cols === 5,
          'grid-cols-6': !responsive && cols === 6,
          'grid-cols-12': !responsive && cols === 12,
        },
        responsive && {
          'grid-cols-1': cols === 1,
          'grid-cols-1 sm:grid-cols-2': cols === 2,
          'grid-cols-1 sm:grid-cols-2 lg:grid-cols-3': cols === 3,
          'grid-cols-1 sm:grid-cols-2 lg:grid-cols-4': cols === 4,
          'grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5': cols === 5,
          'grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6': cols === 6,
          'grid-cols-12': cols === 12,
        },
        {
          'gap-0': gap === 'none',
          'gap-1': gap === 'xs',
          'gap-2': gap === 'sm',
          'gap-4': gap === 'md',
          'gap-6': gap === 'lg',
          'gap-8': gap === 'xl',
          'gap-12': gap === '2xl',
        },
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}

