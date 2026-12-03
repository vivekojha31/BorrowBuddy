import { AlertCircle, CheckCircle2, Info } from 'lucide-react';

const VARIANTS = {
  error: {
    container: 'border-rose-200 bg-rose-50 text-rose-800',
    icon: AlertCircle,
  },
  success: {
    container: 'border-emerald-200 bg-emerald-50 text-emerald-800',
    icon: CheckCircle2,
  },
  info: {
    container: 'border-indigo-200 bg-indigo-50 text-indigo-800',
    icon: Info,
  },
};

export default function Alert({ type = 'error', message, onDismiss }) {
  if (!message) return null;
  const variant = VARIANTS[type] || VARIANTS.error;
  const Icon = variant.icon;

  return (
    <div
      role="alert"
      className={`flex items-start justify-between gap-3 rounded-lg border px-4 py-3 text-sm ${variant.container}`}
    >
      <div className="flex items-start gap-2.5">
        <Icon className="mt-0.5 h-4 w-4 shrink-0" />
        <span>{message}</span>
      </div>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className="text-xs font-semibold opacity-75 hover:opacity-100"
        >
          Dismiss
        </button>
      )}
    </div>
  );
}
