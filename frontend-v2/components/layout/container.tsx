import * as React from 'react';
import { cn } from '@/lib/utils';

export interface ContainerProps extends React.HTMLAttributes<HTMLDivElement> {
  maxWidth?: 'sm' | 'md' | 'lg' | 'xl' | '2xl' | 'full';
  center?: boolean;
  padding?: boolean;
}

export function Container({
  children,
  className,
  maxWidth = 'xl',
  center = true,
  padding = true,
  ...props
}: ContainerProps) {
  return (
    <div
      className={cn(
        'w-full',
        padding && 'px-4 md:px-6 lg:px-8',
        center && 'mx-auto',
        {
          'max-w-screen-sm': maxWidth === 'sm',
          'max-w-screen-md': maxWidth === 'md',
          'max-w-screen-lg': maxWidth === 'lg',
          'max-w-screen-xl': maxWidth === 'xl',
          'max-w-screen-2xl': maxWidth === '2xl',
          'max-w-none': maxWidth === 'full',
        },
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}

