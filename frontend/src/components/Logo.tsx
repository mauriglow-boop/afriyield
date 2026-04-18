import React from 'react';

interface LogoProps {
  size?: 'sm' | 'md' | 'lg' | 'xl';
  className?: string;
  showText?: boolean;
}

const sizeMap = {
  sm: { width: 32, height: 32, fontSize: 'text-sm' },
  md: { width: 48, height: 48, fontSize: 'text-base' },
  lg: { width: 64, height: 64, fontSize: 'text-lg' },
  xl: { width: 80, height: 80, fontSize: 'text-xl' },
};

export function Logo({ size = 'md', className = '', showText = false }: LogoProps) {
  const { width, height, fontSize } = sizeMap[size];

  return (
    <div className={`flex items-center justify-center gap-2 ${className}`}>
      <img
        src="/logo.png"
        alt="AfriYield Logo"
        width={width}
        height={height}
        className="flex-shrink-0 object-contain"
      />

      {showText && (
        <div className={`font-bold bg-gradient-to-r from-green-400 to-yellow-500 bg-clip-text text-transparent ${fontSize}`}>
          AfriYield
        </div>
      )}
    </div>
  );
}
