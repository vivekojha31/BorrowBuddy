import { useEffect, useRef, useState } from 'react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import { Camera, Eye, EyeOff, LogIn } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import Alert from '../components/common/Alert';
import { HOSTEL_OPTIONS } from '../utils/constants';
import { getErrorMessage } from '../utils/formatters';

export default function LoginPage() {
  const { isAuthenticated, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = location.state?.from?.pathname || '/';
  const alertRef = useRef(null);

  const [form, setForm] = useState({
    email: '',
    password: '',
    hostel: HOSTEL_OPTIONS[0],
    registration_number: '',
  });
  const [showPassword, setShowPassword] = useState(false);
  const [needsPhoto, setNeedsPhoto] = useState(false);
  const [photoFile, setPhotoFile] = useState(null);
  const [photoPreview, setPhotoPreview] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    return () => {
      if (photoPreview && photoPreview.startsWith('blob:')) {
        URL.revokeObjectURL(photoPreview);
      }
    };
  }, [photoPreview]);

  useEffect(() => {
    if (error && alertRef.current) {
      alertRef.current.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }, [error]);

  if (isAuthenticated) {
    return <Navigate to={from} replace />;
  }

  const handlePhotoChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      setError('Photograph must be 5 MB or less.');
      return;
    }
    setError('');
    setPhotoFile(file);
    setPhotoPreview(URL.createObjectURL(file));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    const cleanReg = form.registration_number.trim();
    if (!/^\d{8}$/.test(cleanReg)) {
      setError('Registration number must be exactly 8 numeric digits.');
      return;
    }
    if (needsPhoto && !photoFile) {
      setError('Please upload your student photograph to complete sign in.');
      return;
    }

    const payload = new FormData();
    payload.append('email', form.email.trim());
    payload.append('password', form.password);
    payload.append('hostel', form.hostel);
    payload.append('registration_number', cleanReg);
    if (photoFile) {
      payload.append('photo', photoFile);
    }

    setSubmitting(true);
    try {
      await login(payload);
      navigate(from, { replace: true });
    } catch (err) {
      const msg = getErrorMessage(err, 'Unable to log in. Please check your details.');
      if (msg.toLowerCase().includes('photograph')) {
        setNeedsPhoto(true);
      }
      setError(msg);
    } finally {
      setSubmitting(false);
    }
  };

  const inputClass =
    'mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:placeholder-slate-400';

  return (
    <div className="mx-auto flex min-h-[calc(100vh-8rem)] max-w-md flex-col justify-center px-4 py-10">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:p-8">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Welcome back</h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Sign in with your email, password, hostel, and 8-digit registration number.
          </p>
        </div>

        <div ref={alertRef}>
          <Alert type="error" message={error} onDismiss={() => setError('')} />
        </div>

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div>
            <label
              htmlFor="login-email"
              className="block text-sm font-medium text-slate-700 dark:text-slate-300"
            >
              Email
            </label>
            <input
              id="login-email"
              name="email"
              type="email"
              autoComplete="email"
              required
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              placeholder="alex.chen@university.edu"
              className={inputClass}
            />
          </div>

          <div>
            <div className="flex items-center justify-between">
              <label
                htmlFor="login-password"
                className="block text-sm font-medium text-slate-700 dark:text-slate-300"
              >
                Password
              </label>
              <Link
                to="/forgot-password"
                className="text-xs font-medium text-indigo-600 hover:text-indigo-700 dark:text-indigo-400 dark:hover:text-indigo-300"
              >
                Forgot password?
              </Link>
            </div>
            <div className="relative">
              <input
                id="login-password"
                name="password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="current-password"
                required
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                placeholder="Enter your password"
                className={`${inputClass} pr-10`}
              />
              <button
                type="button"
                onClick={() => setShowPassword((prev) => !prev)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                className="absolute right-2.5 top-[calc(50%+3px)] -translate-y-1/2 rounded p-1 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label
                htmlFor="login-hostel"
                className="block text-sm font-medium text-slate-700 dark:text-slate-300"
              >
                Hostel
              </label>
              <select
                id="login-hostel"
                name="hostel"
                required
                value={form.hostel}
                onChange={(e) => setForm({ ...form, hostel: e.target.value })}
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
                  htmlFor="login-regno"
                  className="block text-sm font-medium text-slate-700 dark:text-slate-300"
                >
                  Reg. Number
                </label>
                <span className="text-xs text-slate-400">
                  {form.registration_number.trim().length}/8
                </span>
              </div>
              <input
                id="login-regno"
                name="registration_number"
                type="text"
                inputMode="numeric"
                pattern="\d{8}"
                autoComplete="off"
                required
                minLength={8}
                maxLength={8}
                value={form.registration_number}
                onChange={(e) =>
                  setForm({
                    ...form,
                    registration_number: e.target.value.replace(/\D/g, ''),
                  })
                }
                placeholder="8 digits"
                className={`${inputClass} tracking-wider`}
              />
            </div>
          </div>

          {needsPhoto && (
            <div>
              <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
                Student Photograph *
              </label>
              <label className="mt-1.5 flex cursor-pointer items-center gap-4 rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-3 transition hover:border-indigo-400 hover:bg-indigo-50/40 dark:border-slate-700 dark:bg-slate-800/70 dark:hover:border-indigo-500">
                {photoPreview ? (
                  <img
                    src={photoPreview}
                    alt="Student preview"
                    className="h-12 w-12 shrink-0 rounded-full border border-slate-200 object-cover dark:border-slate-700"
                  />
                ) : (
                  <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-indigo-600 dark:bg-indigo-950 dark:text-indigo-400">
                    <Camera className="h-5 w-5" />
                  </div>
                )}
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-slate-700 dark:text-slate-200">
                    {photoFile ? photoFile.name : 'Upload your photograph'}
                  </p>
                  <p className="text-xs text-slate-500 dark:text-slate-400">
                    JPG, PNG, or WebP up to 5 MB
                  </p>
                </div>
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp,image/gif"
                  onChange={handlePhotoChange}
                  className="sr-only"
                />
              </label>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            <LogIn className="h-4 w-4" />
            {submitting ? 'Logging in...' : 'Log in'}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-600 dark:text-slate-400">
          New to BorrowBuddy?{' '}
          <Link
            to="/register"
            className="font-semibold text-indigo-600 hover:text-indigo-700 dark:text-indigo-400"
          >
            Create an account
          </Link>
        </p>
      </div>
    </div>
  );
}
