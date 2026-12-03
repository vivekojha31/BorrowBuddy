import { useState } from 'react';
import { Link, Navigate } from 'react-router-dom';
import { ArrowLeft, ExternalLink, MailCheck, Send } from 'lucide-react';
import { verifyForgotPassword } from '../api/authApi';
import { useAuth } from '../context/AuthContext';
import Alert from '../components/common/Alert';
import { getErrorMessage } from '../utils/formatters';

export default function ForgotPasswordPage() {
  const { isAuthenticated } = useAuth();

  const [email, setEmail] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  if (isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setResult(null);

    setSubmitting(true);
    try {
      const res = await verifyForgotPassword({ email: email.trim() });
      setResult(res);
    } catch (err) {
      setError(getErrorMessage(err, 'Could not process password reset request.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto flex min-h-[calc(100vh-8rem)] max-w-md flex-col justify-center px-4 py-10">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:p-8">
        <Link
          to="/login"
          className="mb-4 inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Log in
        </Link>

        <div className="mb-6">
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Forgot Password</h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Enter your registered email and we&apos;ll send you a password reset link.
          </p>
        </div>

        <Alert type="error" message={error} onDismiss={() => setError('')} />

        {result ? (
          <div className="mt-4 space-y-4">
            <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800 dark:border-emerald-900/60 dark:bg-emerald-950/50 dark:text-emerald-200">
              <div className="flex items-start gap-2.5">
                <MailCheck className="mt-0.5 h-5 w-5 shrink-0" />
                <div>
                  <p className="font-semibold">
                    {result.email_sent ? 'Reset Link Sent' : 'Reset Link Ready'}
                  </p>
                  <p className="mt-1 text-xs leading-relaxed">{result.message}</p>
                </div>
              </div>
            </div>

            {result.reset_link && (
              <a
                href={result.reset_link}
                className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700"
              >
                <ExternalLink className="h-4 w-4" />
                Open Reset Password Link
              </a>
            )}

            <button
              type="button"
              onClick={() => {
                setResult(null);
                setError('');
              }}
              className="w-full rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              Try another email
            </button>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            <div>
              <label
                htmlFor="fp-email"
                className="block text-sm font-medium text-slate-700 dark:text-slate-300"
              >
                Email
              </label>
              <input
                id="fp-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="alex.chen@university.edu"
                className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:placeholder-slate-400"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              <Send className="h-4 w-4" />
              {submitting ? 'Sending reset link...' : 'Verify & Send Reset Link'}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
