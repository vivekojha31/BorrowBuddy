import { useEffect, useState } from 'react';
import { Link, Navigate, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { ArrowLeft, MailCheck, RefreshCw, ShieldCheck } from 'lucide-react';
import { resendEmailOtp, verifyEmailOtp } from '../api/authApi';
import { useAuth } from '../context/AuthContext';
import Alert from '../components/common/Alert';
import { getErrorMessage } from '../utils/formatters';

export default function VerifyOtpPage() {
  const { isAuthenticated } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const initialEmail = location.state?.email || searchParams.get('email') || '';
  const initialInfo =
    location.state?.message ||
    (initialEmail
      ? `Enter the 6-digit OTP sent to ${initialEmail} (expires in 5 minutes).`
      : 'Enter your registered email and the 6-digit OTP sent to your inbox.');
  const initialCooldown = Number(location.state?.cooldown ?? (location.state?.email ? 60 : 0));

  const [email, setEmail] = useState(initialEmail);
  const [otp, setOtp] = useState('');
  const [cooldown, setCooldown] = useState(initialCooldown);
  const [verifying, setVerifying] = useState(false);
  const [resending, setResending] = useState(false);
  const [error, setError] = useState('');
  const [info, setInfo] = useState(initialInfo);

  useEffect(() => {
    if (cooldown <= 0) return;
    const timer = setInterval(() => {
      setCooldown((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [cooldown]);

  if (isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  const handleVerify = async (e) => {
    e.preventDefault();
    setError('');

    const cleanEmail = email.trim();
    const cleanOtp = otp.trim();
    if (!cleanEmail) {
      setError('Please enter your registered email address.');
      return;
    }
    if (!/^\d{6}$/.test(cleanOtp)) {
      setError('Please enter the 6-digit numeric OTP.');
      return;
    }

    setVerifying(true);
    try {
      const res = await verifyEmailOtp({ email: cleanEmail, otp: cleanOtp });
      navigate('/login', {
        replace: true,
        state: {
          email: res.email || cleanEmail,
          verifiedMessage:
            res.message || 'Email verified successfully! Log in with your password.',
        },
      });
    } catch (err) {
      setError(getErrorMessage(err, 'OTP verification failed. Please check the code and try again.'));
    } finally {
      setVerifying(false);
    }
  };

  const handleResend = async () => {
    setError('');
    const cleanEmail = email.trim();
    if (!cleanEmail) {
      setError('Please enter your registered email address before resending OTP.');
      return;
    }

    setResending(true);
    try {
      const res = await resendEmailOtp({ email: cleanEmail });
      setInfo(res.message || `A new 6-digit OTP has been sent to ${cleanEmail}.`);
      setCooldown(Number(res.resend_cooldown_seconds || 60));
      setOtp('');
    } catch (err) {
      const msg = getErrorMessage(err, 'Could not resend OTP.');
      setError(msg);
      const match = msg.match(/wait (\d+) seconds/i);
      if (match) {
        setCooldown(Number(match[1]));
      }
    } finally {
      setResending(false);
    }
  };

  const inputClass =
    'mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:placeholder-slate-400';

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

        <div className="mb-6 flex items-start gap-3">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-indigo-100 text-indigo-600 dark:bg-indigo-950 dark:text-indigo-400">
            <MailCheck className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
              Verify Your Email
            </h1>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              One-time verification to activate your account.
            </p>
          </div>
        </div>

        <div className="space-y-3">
          <Alert type="error" message={error} onDismiss={() => setError('')} />
          {info && !error && <Alert type="info" message={info} />}
        </div>

        <form onSubmit={handleVerify} className="mt-5 space-y-4">
          <div>
            <label
              htmlFor="otp-email"
              className="block text-sm font-medium text-slate-700 dark:text-slate-300"
            >
              Email
            </label>
            <input
              id="otp-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="alex.chen@university.edu"
              className={inputClass}
            />
          </div>

          <div>
            <div className="flex items-center justify-between">
              <label
                htmlFor="otp-code"
                className="block text-sm font-medium text-slate-700 dark:text-slate-300"
              >
                6-Digit OTP
              </label>
              <span className="text-xs text-slate-400">{otp.length}/6</span>
            </div>
            <input
              id="otp-code"
              type="text"
              inputMode="numeric"
              pattern="\d{6}"
              autoComplete="one-time-code"
              required
              minLength={6}
              maxLength={6}
              value={otp}
              onChange={(e) => setOtp(e.target.value.replace(/\D/g, ''))}
              placeholder="000000"
              className={`${inputClass} text-center font-mono text-lg font-semibold tracking-[0.4em]`}
            />
          </div>

          <button
            type="submit"
            disabled={verifying || resending}
            className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            <ShieldCheck className="h-4 w-4" />
            {verifying ? 'Verifying OTP...' : 'Verify Email'}
          </button>
        </form>

        <div className="mt-5 border-t border-slate-100 pt-4 text-center dark:border-slate-800">
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Didn&apos;t receive the code or did it expire?
          </p>
          <button
            type="button"
            disabled={cooldown > 0 || resending || verifying}
            onClick={handleResend}
            className="mt-2 inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${resending ? 'animate-spin' : ''}`} />
            {resending
              ? 'Sending OTP...'
              : cooldown > 0
                ? `Resend OTP in ${cooldown}s`
                : 'Resend OTP'}
          </button>
        </div>
      </div>
    </div>
  );
}
