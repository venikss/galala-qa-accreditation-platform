import { forwardRef, type ButtonHTMLAttributes } from 'react';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from './cn';
import './toolkit.css';

const buttonStyles = cva('toolkit-button', {
  variants: {
    variant: { primary: 'toolkit-button-primary', secondary: 'toolkit-button-secondary' },
    size: { default: '', compact: 'toolkit-button-compact' },
  },
  defaultVariants: { variant: 'primary', size: 'default' },
});

export type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & VariantProps<typeof buttonStyles>;

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { className, variant, size, type = 'button', ...props }, ref,
) {
  return <button ref={ref} type={type} className={cn(buttonStyles({ variant, size }), className)} {...props} />;
});
