import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Building2, Calendar, GraduationCap, Hash, Mail, Star, User } from 'lucide-react';
import { fetchUserProfile } from '../api/usersApi';
import { useAuth } from '../context/AuthContext';
import Alert from '../components/common/Alert';
import EmptyState from '../components/common/EmptyState';
import Spinner from '../components/common/Spinner';
import StatusBadge from '../components/common/StatusBadge';
import { formatDate, formatDateTime, getErrorMessage, resolveMediaUrl } from '../utils/formatters';

export default function ProfilePage() {
  const { userId } = useParams();
  const { user: currentUser } = useAuth();
  const targetId = userId || currentUser?.id;

  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!targetId) return;
    let active = true;
    async function loadProfile() {
      setLoading(true);
      setError('');
      try {
        const data = await fetchUserProfile(targetId);
        if (active) setProfile(data);
      } catch (err) {
        if (active) setError(getErrorMessage(err, 'Unable to load student profile.'));
      } finally {
        if (active) setLoading(false);
      }
    }
    loadProfile();
    return () => {
      active = false;
    };
  }, [targetId]);

  if (loading) {
    return <Spinner fullScreen label="Loading student profile..." />;
  }

  if (error || !profile) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
        <Alert type="error" message={error || 'Profile not found.'} />
      </div>
    );
  }

  const { user, reviews, transactions } = profile;

  return (
    <div className="mx-auto max-w-5xl space-y-8 px-4 py-8 sm:px-6">
      {/* Profile Header */}
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:p-8">
        <div className="flex flex-col justify-between gap-6 sm:flex-row sm:items-center">
          <div className="flex items-center gap-4">
            {user.photo_url ? (
              <img
                src={resolveMediaUrl(user.photo_url)}
                alt={user.name}
                className="h-16 w-16 shrink-0 rounded-full border border-slate-200 object-cover dark:border-slate-700"
              />
            ) : (
              <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                <User className="h-8 w-8" />
              </div>
            )}
            <div>
              <h1 className="text-2xl font-bold text-slate-900 dark:text-white">{user.name}</h1>
              <div className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-slate-600 dark:text-slate-400">
                <span className="inline-flex items-center gap-1.5">
                  <GraduationCap className="h-4 w-4 text-slate-400" />
                  {user.department}
                </span>
                {user.hostel && (
                  <span className="inline-flex items-center gap-1.5">
                    <Building2 className="h-4 w-4 text-slate-400" />
                    {user.hostel}
                  </span>
                )}
                {user.registration_number && (
                  <span className="inline-flex items-center gap-1.5 font-mono text-xs">
                    <Hash className="h-4 w-4 text-slate-400" />
                    {user.registration_number}
                  </span>
                )}
                <span className="inline-flex items-center gap-1.5">
                  <Mail className="h-4 w-4 text-slate-400" />
                  {user.email}
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <Calendar className="h-4 w-4 text-slate-400" />
                  Joined {formatDateTime(user.created_at)}
                </span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 dark:border-amber-800 dark:bg-amber-950/50">
            <Star className="h-6 w-6 fill-amber-400 text-amber-400" />
            <div>
              <p className="text-xl font-bold text-slate-900 dark:text-white">
                {user.rating_count > 0 ? user.rating_avg.toFixed(1) : 'New'}
              </p>
              <p className="text-xs text-slate-600 dark:text-slate-300">
                {user.rating_count} {user.rating_count === 1 ? 'review' : 'reviews'}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Ratings & Reviews */}
      <section>
        <h2 className="mb-4 text-lg font-bold text-slate-900 dark:text-white">
          Ratings & Reviews ({reviews.length})
        </h2>
        {reviews.length === 0 ? (
          <EmptyState
            icon={Star}
            title="No reviews yet"
            description="Ratings appear after completed item borrowings are reviewed."
          />
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {reviews.map((rev) => (
              <div
                key={rev.id}
                className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-1">
                    {Array.from({ length: 5 }).map((_, i) => (
                      <Star
                        key={i}
                        className={`h-4 w-4 ${
                          i < rev.rating
                            ? 'fill-amber-400 text-amber-400'
                            : 'text-slate-200 dark:text-slate-700'
                        }`}
                      />
                    ))}
                  </div>
                  <span className="text-xs text-slate-400">
                    {formatDateTime(rev.created_at)}
                  </span>
                </div>
                {rev.comment && (
                  <p className="mt-2.5 text-sm text-slate-700 dark:text-slate-300">
                    {rev.comment}
                  </p>
                )}
                <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
                  By{' '}
                  <span className="font-medium text-slate-700 dark:text-slate-200">
                    {rev.reviewer?.name || 'Student'}
                  </span>
                  {rev.item_name ? ` · ${rev.item_name}` : ''}
                </p>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Transaction History */}
      <section>
        <h2 className="mb-4 text-lg font-bold text-slate-900 dark:text-white">
          Completed Transaction History ({transactions.length})
        </h2>
        {transactions.length === 0 ? (
          <EmptyState
            icon={Calendar}
            title="No completed transactions yet"
            description="Returned lending and borrowing transactions will appear here."
          />
        ) : (
          <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <div className="divide-y divide-slate-100 dark:divide-slate-800">
              {transactions.map((tx) => {
                const wasOwner = tx.owner_id === user.id;
                const partner = wasOwner ? tx.borrower : tx.owner;
                return (
                  <div
                    key={tx.id}
                    className="flex flex-col justify-between gap-3 p-4 sm:flex-row sm:items-center"
                  >
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <Link
                          to={`/items/${tx.item_id}`}
                          className="font-semibold text-slate-900 hover:text-indigo-600 dark:text-white dark:hover:text-indigo-400"
                        >
                          {tx.item?.name || 'Item'}
                        </Link>
                        <span
                          className={`rounded-md px-2 py-0.5 text-xs font-medium ${
                            wasOwner
                              ? 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/70 dark:text-indigo-300'
                              : 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
                          }`}
                        >
                          {wasOwner ? 'Lent' : 'Borrowed'}
                        </span>
                        <StatusBadge status={tx.status} />
                      </div>
                      <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                        {formatDate(tx.start_date)} – {formatDate(tx.end_date)} ·{' '}
                        {wasOwner ? 'Borrowed by' : 'Owner'}:{' '}
                        {partner ? (
                          <Link
                            to={`/profile/${partner.id}`}
                            className="font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                          >
                            {partner.name}
                          </Link>
                        ) : (
                          'Student'
                        )}
                      </p>
                    </div>
                    {tx.returned_at && (
                      <span className="text-xs text-slate-500 dark:text-slate-400">
                        Returned {formatDateTime(tx.returned_at)}
                      </span>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
