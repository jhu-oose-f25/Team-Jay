'use client';

import { Check, X } from 'lucide-react';

interface PasswordRequirementsProps {
  password: string;
  show?: boolean;
}

export function PasswordRequirements({ password, show = true }: PasswordRequirementsProps) {
  if (!show) return null;

  const requirements = [
    {
      label: 'At least 6 characters',
      met: password.length >= 6,
    },
    {
      label: 'Contains a lowercase letter',
      met: /[a-z]/.test(password),
    },
    {
      label: 'Contains an uppercase letter',
      met: /[A-Z]/.test(password),
    },
    {
      label: 'Contains a number',
      met: /[0-9]/.test(password),
    },
  ];

  return (
    <div className="mt-2 space-y-1.5">
      {requirements.map((req, index) => (
        <div
          key={index}
          className={`flex items-center gap-2 text-xs transition-colors ${
            req.met ? 'text-green-600' : 'text-muted-foreground'
          }`}
        >
          {req.met ? (
            <Check className="h-3.5 w-3.5 text-green-600" />
          ) : (
            <X className="h-3.5 w-3.5 text-muted-foreground" />
          )}
          <span>{req.label}</span>
        </div>
      ))}
    </div>
  );
}

