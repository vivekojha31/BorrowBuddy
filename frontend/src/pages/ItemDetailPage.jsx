import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Calendar, CheckCircle2, Edit3, Mail, Send, Star, User } from 'lucide-react';
import { fetchItemById } from '../api/itemsApi';
import { createBorrowRequest } from '../api/requestsApi';
import { useAuth } from '../context/AuthContext';
import Alert from '../components/common/Alert';
import Spinner from '../components/common/Spinner';
import { formatDate, getErrorMessage, getTodayInputDate, resolveMediaUrl } from '../utils/formatters';

export default function ItemDetailPage() {
  const { itemId } = useParams();
  const { isAuthenticated, user } = useAuth();
  const navigate = useNavigate();

  const [item, setItem] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');

  const today = getTodayInputDate();
  const [startDate, setStartDate] = useState(today);
  const [endDate, setEndDate] = useState(today);
  const [note, setNote] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [requestError, setRequestError] = useState('');
  const [requestSuccess, setRequestSuccess] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setLoadError('');
      try {
        const data = await fetchItemById(itemId);
        if (active) setItem(data);
      } catch (err) {
        if (active) setLoadError(getErrorMessage(err, 'Unable to load item details.'));
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [itemId]);

  const isOwner = Boolean(user && item && user.id === item.owner_id);

  const handleRequestSubmit = async (e) => {
    e.preventDefault();
    setRequestError('');
    setRequestSuccess('');

    if (!isAuthenticated) {
      navigate('/login');
      return;
    }

    if (endDate < startDate) {
      setRequestError('Return date must be on or after the start date.');
      return;
    }

    setSubmitting(true);
    try {
      await createBorrowRequest({
        item_id: item.id,
        start_date: startDate,
        end_date: endDate,
        note: note.trim(),
      });
      setRequestSuccess('Borrowing request sent! Track its status in your Dashboard.');
      setNote('');
    } catch (err) {
      setRequestError(getErrorMessage(err, 'Could not submit borrowing request.'));
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <Spinner fullScreen label="Loading item details..." />;
  }

  if (loadError || !item) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
        <Alert type="error" message={loadError || 'Item not found.'} />
        <Link
          to="/"
          className="mt-4 inline-flex items-center gap-1.5 text-sm font-medium text-indigo-600 hover:text-indigo-700 dark:text-indigo-400"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Explore
        </Link>
      </div>
    );
  }

  const inputClass =
    'mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100';

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6">
      <Link
        to="/"
        className="mb-6 inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to Explore
      </Link>

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
        {/* Left: Image & Info */}
        <div className="space-y-6 lg:col-span-7">
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <div className="aspect-[4/3] w-full bg-slate-100 dark:bg-slate-800">
              <img
                src={resolveMediaUrl(item.image_url)}
                alt={item.name}
                className="h-full w-full object-cover"
              />
            </div>
            <div className="p-6">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                  {item.category}
                </span>
                <span className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-700 dark:bg-indigo-950/70 dark:text-indigo-300">
                  Condition: {item.condition}
                </span>
                <span
                  className={`rounded-full px-3 py-1 text-xs font-medium ${
                    item.is_available
                      ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300'
                      : 'bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300'
                  }`}
                >
                  {item.is_available ? 'Available' : 'Currently Unavailable'}
                </span>
              </div>

              <h1 className="mt-4 text-2xl font-bold text-slate-900 dark:text-white">
                {item.name}
              </h1>
              <p className="mt-3 whitespace-pre-line text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                {item.description}
              </p>
            </div>
          </div>

          {/* Owner Card */}
          {item.owner && (
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                Listed By
              </h2>
              <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
                <div className="flex items-center gap-3">
                  {item.owner.photo_url ? (
                    <img
                      src={resolveMediaUrl(item.owner.photo_url)}
                      alt={item.owner.name}
                      className="h-12 w-12 shrink-0 rounded-full border border-slate-200 object-cover dark:border-slate-700"
                    />
                  ) : (
                    <div className="flex h-11 w-11 items-center justify-center rounded-full bg-indigo-100 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                      <User className="h-5 w-5" />
                    </div>
                  )}
                  <div>
                    <p className="font-semibold text-slate-900 dark:text-white">
                      {item.owner.name}
                    </p>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      {item.owner.department}
                      {item.owner.hostel ? ` · Hostel: ${item.owner.hostel}` : ''}
                    </p>
                    <p className="mt-0.5 flex items-center gap-1 text-xs text-slate-500 dark:text-slate-400">
                      <Mail className="h-3.5 w-3.5" />
                      {item.owner.email}
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-3">
                  {item.owner.rating_count > 0 && (
                    <div className="flex items-center gap-1 rounded-lg bg-amber-50 px-2.5 py-1 text-sm font-semibold text-amber-700 dark:bg-amber-950/60 dark:text-amber-300">
                      <Star className="h-4 w-4 fill-amber-400 text-amber-400" />
                      {item.owner.rating_avg.toFixed(1)}
                      <span className="text-xs font-normal text-amber-600 dark:text-amber-400">
                        ({item.owner.rating_count})
                      </span>
                    </div>
                  )}
                  {isAuthenticated && (
                    <Link
                      to={`/profile/${item.owner.id}`}
                      className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                    >
                      View Profile
                    </Link>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Right: Borrow Request Panel */}
        <div className="lg:col-span-5">
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <h2 className="text-lg font-bold text-slate-900 dark:text-white">Borrow This Item</h2>

            {item.booked_ranges?.length > 0 && (
              <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-3.5 dark:border-amber-800 dark:bg-amber-950/50">
                <p className="flex items-center gap-1.5 text-xs font-semibold text-amber-800 dark:text-amber-300">
                  <Calendar className="h-4 w-4" />
                  Already Booked Dates
                </p>
                <ul className="mt-2 space-y-1 text-xs text-amber-700 dark:text-amber-200">
                  {item.booked_ranges.map((range, idx) => (
                    <li key={`${range.start_date}-${idx}`}>
                      {formatDate(range.start_date)} – {formatDate(range.end_date)}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {isOwner ? (
              <div className="mt-5 space-y-4">
                <Alert
                  type="info"
                  message="This is your own listing. Manage incoming requests and availability from your Dashboard."
                />
                <div className="flex gap-2">
                  <Link
                    to={`/edit-item/${item.id}`}
                    className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                  >
                    <Edit3 className="h-4 w-4" />
                    Edit Listing
                  </Link>
                  <Link
                    to="/dashboard"
                    className="inline-flex flex-1 items-center justify-center rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700"
                  >
                    Dashboard
                  </Link>
                </div>
              </div>
            ) : !item.is_available ? (
              <div className="mt-5">
                <Alert
                  type="info"
                  message="This item is currently marked unavailable by the owner."
                />
              </div>
            ) : !isAuthenticated ? (
              <div className="mt-5 space-y-4">
                <p className="text-sm text-slate-600 dark:text-slate-400">
                  Log in with your student account to send a borrowing request to {item.owner?.name}.
                </p>
                <Link
                  to="/login"
                  className="inline-flex w-full items-center justify-center rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700"
                >
                  Log in to Request
                </Link>
              </div>
            ) : (
              <form onSubmit={handleRequestSubmit} className="mt-5 space-y-4">
                <Alert
                  type="error"
                  message={requestError}
                  onDismiss={() => setRequestError('')}
                />
                <Alert
                  type="success"
                  message={requestSuccess}
                  onDismiss={() => setRequestSuccess('')}
                />

                {requestSuccess && (
                  <Link
                    to="/dashboard"
                    className="inline-flex items-center gap-1.5 text-xs font-semibold text-indigo-600 hover:text-indigo-700 dark:text-indigo-400"
                  >
                    <CheckCircle2 className="h-4 w-4" />
                    Go to Dashboard
                  </Link>
                )}

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div>
                    <label
                      htmlFor="borrow-start"
                      className="block text-sm font-medium text-slate-700 dark:text-slate-300"
                    >
                      Start Date
                    </label>
                    <input
                      id="borrow-start"
                      type="date"
                      required
                      min={today}
                      value={startDate}
                      onChange={(e) => {
                        const nextStart = e.target.value;
                        setStartDate(nextStart);
                        if (endDate < nextStart) setEndDate(nextStart);
                      }}
                      className={inputClass}
                    />
                  </div>

                  <div>
                    <label
                      htmlFor="borrow-end"
                      className="block text-sm font-medium text-slate-700 dark:text-slate-300"
                    >
                      Return Date
                    </label>
                    <input
                      id="borrow-end"
                      type="date"
                      required
                      min={startDate || today}
                      value={endDate}
                      onChange={(e) => setEndDate(e.target.value)}
                      className={inputClass}
                    />
                  </div>
                </div>

                <div>
                  <label
                    htmlFor="borrow-note"
                    className="block text-sm font-medium text-slate-700 dark:text-slate-300"
                  >
                    Message to Owner (optional)
                  </label>
                  <textarea
                    id="borrow-note"
                    rows={3}
                    maxLength={500}
                    value={note}
                    onChange={(e) => setNote(e.target.value)}
                    placeholder="e.g., Need it for my Physics lab exam; can meet near the main library."
                    className={inputClass}
                  />
                </div>

                <button
                  type="submit"
                  disabled={submitting}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  <Send className="h-4 w-4" />
                  {submitting ? 'Sending request...' : 'Send Borrowing Request'}
                </button>
              </form>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
