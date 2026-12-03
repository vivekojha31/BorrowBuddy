import { useState } from 'react';
import { Link, Navigate } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, KeyRound, ShieldCheck } from 'lucide-react';
import { resetPassword, verifyForgotPassword } from '../api/authApi';
import { useAuth } from '../context/AuthContext';
import Alert from '../components/common/Alert';
import { HOSTEL_OPTIONS } from '../utils/constants';
import { getErrorMessage } from '../utils/formatters';

export default function ForgotPasswordPage() {
  const { isAuthenticated } = useAuth();

  const [step, setStep] = useState(1); // 1 = verify identity, 2 = set password, 3 = done
  const [verifyForm, setVerifyForm] = useState({
    email: '',
    hostel: HOSTEL_OPTIONS[0],
    registration_number: '',
  });
  const [resetToken, setResetToken] = useState('');
  const [passwordForm, setPasswordForm] = useState({
    newPassword: '',
    confirmPassword: '',
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  if (isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  const handleVerify = async (e) => {
    e.preventDefault();
    setError('');

    const cleanReg = verifyForm.registration_number.trim();
    if (!/^\d{8}$/.test(cleanReg)) {
      setError('Registration number must be exactly 8 numeric digits.');
      return;
    }

    setSubmitting(true);
    try {
      const res = await verifyForgotPassword({
        email: verifyForm.email.trim(),
        hostel: verifyForm.hostel,
        registration_number: cleanReg,
      });
      setResetToken(res.reset_token);
      setStep(2);
    } catch (err) {
      setError(getErrorMessage(err, 'Could not verify your student account details.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleReset = async (e) => {
    e.preventDefault();
    setError('');

    if (passwordForm.newPassword.length < 6) {
      setError('Password must be at least 6 characters long.');
      return;
    }
    if (passwordForm.newPassword !== passwordForm.confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    setSubmitting(true);
    try {
      await resetPassword({
        reset_token: resetToken,
        new_password: passwordForm.newPassword,
      });
      setStep(3);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to reset password.'));
    } finally {
      setSubmitting(false);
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

        <div className="mb-6">
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Reset Password</h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            {step === 1 && 'Verify your student email, hostel, and 8-digit registration number.'}
            {step === 2 && 'Choose a new password for your BorrowBuddy account.'}
            {step === 3 && 'Your password has been updated.'}
          </p>
        </div>

        <Alert type="error" message={error} onDismiss={() => setError('')} />

        {step === 1 && (
          <form onSubmit={handleVerify} className="mt-5 space-y-4">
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
                value={verifyForm.email}
                onChange={(e) => setVerifyForm({ ...verifyForm, email: e.target.value })}
                placeholder="alex.chen@university.edu"
                className={inputClass}
              />
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label
                  htmlFor="fp-hostel"
                  className="block text-sm font-medium text-slate-700 dark:text-slate-300"
                >
                  Hostel
                </label>
                <select
                  id="fp-hostel"
                  required
                  value={verifyForm.hostel}
                  onChange={(e) => setVerifyForm({ ...verifyForm, hostel: e.target.value })}
                  className={inputClass}
                >
                  {HOSTEL_OPTIONS.map((hostel) => (
                    <option key={hostel} value={hostel}>
                      {hostel}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <div className="flex items-center justify-between">
                  <label
                    htmlFor="fp-regno"
                    className="block text-sm font-medium text-slate-700 dark:text-slate-300"
                  >
                    Reg. Number
                  </label>
                  <span className="text-xs text-slate-400">
                    {verifyForm.registration_number.trim().length}/8
                  </span>
                </div>
                <input
                  id="fp-regno"
                  type="text"
                  inputMode="numeric"
                  pattern="\d{8}"
                  required
                  minLength={8}
                  maxLength={8}
                  value={verifyForm.registration_number}
                  onChange={(e) =>
                    setVerifyForm({
                      ...verifyForm,
                      registration_number: e.target.value.replace(/\D/g, ''),
                    })
                  }
                  placeholder="8 digits"
                  className={`${inputClass} tracking-wider`}
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              <ShieldCheck className="h-4 w-4" />
              {submitting ? 'Verifying...' : 'Verify Account'}
            </button>
          </form>
        )}

        {step === 2 && (
          <form onSubmit={handleReset} className="mt-5 space-y-4">
            <Alert
              type="info"
              message={`Account verified for ${verifyForm.email} (${verifyForm.registration_number}).`}
            />

            <div>
              <label
                htmlFor="fp-new-pass"
                className="block text-sm font-medium text-slate-700 dark:text-slate-300"
              >
                New Password
              </label>
              <input
                id="fp-new-pass"
                type="password"
                required
                minLength={6}
                value={passwordForm.newPassword}
                onChange={(e) =>
                  setPasswordForm({ ...passwordForm, newPassword: e.target.value })
                }
                placeholder="At least 6 characters"
                className={inputClass}
              />
            </div>

            <div>
              <label
                htmlFor="fp-confirm-pass"
                className="block text-sm font-medium text-slate-700 dark:text-slate-300"
              >
                Confirm New Password
              </label>
              <input
                id="fp-confirm-pass"
                type="password"
                required
                value={passwordForm.confirmPassword}
                onChange={(e) =>
                  setPasswordForm({ ...passwordForm, confirmPassword: e.target.value })
                }
                placeholder="Re-enter new password"
                className={inputClass}
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              <KeyRound className="h-4 w-4" />
              {submitting ? 'Updating password...' : 'Update Password'}
            </button>
          </form>
        )}

        {step === 3 && (
          <div className="mt-4 space-y-5 text-center">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-emerald-100 text-emerald-600 dark:bg-emerald-950 dark:text-emerald-400">
              <CheckCircle2 className="h-6 w-6" />
            </div>
            <p className="text-sm text-slate-600 dark:text-slate-300">
              Your password has been reset successfully. You can now sign in with your new password.
            </p>
            <Link
              to="/login"
              className="inline-flex w-full items-center justify-center rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700"
            >
              Go to Log in
            </Link>
          </div>
        )}
      </div>
    </div>
  );
}
