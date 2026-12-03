import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Clock,
  Edit3,
  Inbox,
  Package,
  PackageCheck,
  PackagePlus,
  Send,
  Trash2,
} from 'lucide-react';
import { deleteItem, updateItem } from '../api/itemsApi';
import {
  approveBorrowRequest,
  cancelBorrowRequest,
  confirmItemReturned,
  fetchDashboardData,
  rejectBorrowRequest,
} from '../api/requestsApi';
import Alert from '../components/common/Alert';
import EmptyState from '../components/common/EmptyState';
import Spinner from '../components/common/Spinner';
import RequestRowCard from '../components/dashboard/RequestRowCard';
import ReviewModal from '../components/profile/ReviewModal';
import { getErrorMessage, resolveMediaUrl } from '../utils/formatters';

const TABS = [
  { id: 'listed', label: 'My Listed Items', icon: Package },
  { id: 'received', label: 'Received Requests', icon: Inbox },
  { id: 'sent', label: 'Sent Requests', icon: Send },
  { id: 'borrowed', label: 'Current Borrowed', icon: PackageCheck },
  { id: 'history', label: 'Borrowing History', icon: Clock },
];

export default function DashboardPage() {
  const [data, setData] = useState({
    listed_items: [],
    received_requests: [],
    sent_requests: [],
    current_borrowed: [],
    borrowing_history: [],
  });
  const [activeTab, setActiveTab] = useState('listed');
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [reviewTarget, setReviewTarget] = useState(null);

  const loadDashboard = useCallback(async () => {
    setError('');
    try {
      const res = await fetchDashboardData();
      setData(res);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load dashboard data.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const runAction = async (id, fn, okMessage) => {
    setError('');
    setSuccess('');
    setBusyId(id);
    try {
      await fn();
      setSuccess(okMessage);
      await loadDashboard();
    } catch (err) {
      setError(getErrorMessage(err, 'Action could not be completed.'));
    } finally {
      setBusyId(null);
    }
  };

  const handleToggleAvailability = (item) => {
    const formData = new FormData();
    formData.append('is_available', String(!item.is_available));
    runAction(
      item.id,
      () => updateItem(item.id, formData),
      `"${item.name}" marked as ${!item.is_available ? 'available' : 'unavailable'}.`
    );
  };

  const handleDeleteItem = (item) => {
    if (!window.confirm(`Delete "${item.name}"? This action cannot be undone.`)) return;
    runAction(item.id, () => deleteItem(item.id), `"${item.name}" has been deleted.`);
  };

  const pendingReceivedCount = data.received_requests.filter(
    (r) => r.status === 'pending'
  ).length;

  const counts = {
    listed: data.listed_items.length,
    received: data.received_requests.length,
    sent: data.sent_requests.length,
    borrowed: data.current_borrowed.length,
    history: data.borrowing_history.length,
  };

  if (loading) {
    return <Spinner fullScreen label="Loading your dashboard..." />;
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white sm:text-3xl">
            Dashboard
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Manage your listed items, incoming borrowing requests, and return confirmations.
          </p>
        </div>
        <Link
          to="/add-item"
          className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700"
        >
          <PackagePlus className="h-4 w-4" />
          Add New Item
        </Link>
      </div>

      {/* Summary Stats */}
      <div className="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Listed Items</p>
          <p className="mt-1 text-2xl font-bold text-slate-900 dark:text-white">
            {data.listed_items.length}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
            Pending Approvals
          </p>
          <p className="mt-1 text-2xl font-bold text-amber-600 dark:text-amber-400">
            {pendingReceivedCount}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
            Currently Borrowed
          </p>
          <p className="mt-1 text-2xl font-bold text-indigo-600 dark:text-indigo-400">
            {data.current_borrowed.length}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400">Past Requests</p>
          <p className="mt-1 text-2xl font-bold text-emerald-600 dark:text-emerald-400">
            {data.borrowing_history.length}
          </p>
        </div>
      </div>

      <div className="mb-4 space-y-2">
        <Alert type="error" message={error} onDismiss={() => setError('')} />
        <Alert type="success" message={success} onDismiss={() => setSuccess('')} />
      </div>

      {/* Tabs */}
      <div className="mb-6 flex gap-2 overflow-x-auto border-b border-slate-200 pb-2 dark:border-slate-800">
        {TABS.map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={`inline-flex shrink-0 items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition ${
                active
                  ? 'bg-indigo-600 text-white'
                  : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white'
              }`}
            >
              <Icon className="h-4 w-4" />
              <span>{tab.label}</span>
              <span
                className={`rounded-full px-2 py-0.5 text-xs ${
                  active
                    ? 'bg-indigo-500 text-white'
                    : 'bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
                }`}
              >
                {counts[tab.id]}
              </span>
            </button>
          );
        })}
      </div>

      {/* Tab Content */}
      {activeTab === 'listed' && (
        <div>
          {data.listed_items.length === 0 ? (
            <EmptyState
              icon={Package}
              title="You haven't listed any items yet"
              description="Share a scientific calculator, textbook, or lab gear to help fellow students."
              action={
                <Link
                  to="/add-item"
                  className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
                >
                  <PackagePlus className="h-4 w-4" />
                  List Your First Item
                </Link>
              }
            />
          ) : (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {data.listed_items.map((item) => (
                <div
                  key={item.id}
                  className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:flex-row sm:items-center"
                >
                  <div className="flex items-center gap-4">
                    <Link to={`/items/${item.id}`} className="shrink-0">
                      <img
                        src={resolveMediaUrl(item.image_url)}
                        alt={item.name}
                        className="h-16 w-20 rounded-lg border border-slate-200 object-cover dark:border-slate-700"
                      />
                    </Link>
                    <div className="min-w-0">
                      <Link
                        to={`/items/${item.id}`}
                        className="block truncate font-semibold text-slate-900 hover:text-indigo-600 dark:text-white dark:hover:text-indigo-400"
                      >
                        {item.name}
                      </Link>
                      <p className="text-xs text-slate-500 dark:text-slate-400">
                        {item.category} · {item.condition}
                      </p>
                      <span
                        className={`mt-1.5 inline-block rounded-full px-2 py-0.5 text-xs font-medium ${
                          item.is_available
                            ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300'
                            : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'
                        }`}
                      >
                        {item.is_available ? 'Available' : 'Unavailable'}
                      </span>
                    </div>
                  </div>

                  <div className="flex shrink-0 flex-wrap items-center gap-2">
                    <button
                      type="button"
                      disabled={busyId === item.id}
                      onClick={() => handleToggleAvailability(item)}
                      className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                    >
                      {item.is_available ? 'Mark Unavailable' : 'Mark Available'}
                    </button>
                    <Link
                      to={`/edit-item/${item.id}`}
                      className="rounded-lg border border-slate-300 p-1.5 text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
                      title="Edit item"
                    >
                      <Edit3 className="h-4 w-4" />
                    </Link>
                    <button
                      type="button"
                      disabled={busyId === item.id}
                      onClick={() => handleDeleteItem(item)}
                      className="rounded-lg border border-rose-200 p-1.5 text-rose-600 hover:bg-rose-50 disabled:opacity-50 dark:border-rose-900 dark:text-rose-400 dark:hover:bg-rose-950/50"
                      title="Delete item"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {activeTab === 'received' && (
        <div className="space-y-3">
          {data.received_requests.length === 0 ? (
            <EmptyState
              icon={Inbox}
              title="No received requests"
              description="When students request to borrow your listed items, they will appear here."
            />
          ) : (
            data.received_requests.map((req) => (
              <RequestRowCard
                key={req.id}
                request={req}
                role="owner"
                busyId={busyId}
                onApprove={(id) =>
                  runAction(id, () => approveBorrowRequest(id), 'Borrowing request approved.')
                }
                onReject={(id) =>
                  runAction(id, () => rejectBorrowRequest(id), 'Borrowing request rejected.')
                }
                onConfirmReturn={(id) =>
                  runAction(
                    id,
                    () => confirmItemReturned(id),
                    'Return confirmed! Item availability has been updated.'
                  )
                }
                onOpenReview={(r, targetName) => setReviewTarget({ request: r, targetName })}
              />
            ))
          )}
        </div>
      )}

      {activeTab === 'sent' && (
        <div className="space-y-3">
          {data.sent_requests.length === 0 ? (
            <EmptyState
              icon={Send}
              title="No sent requests"
              description="Browse Explore to find items you need and send a borrowing request."
              action={
                <Link
                  to="/"
                  className="inline-flex items-center rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
                >
                  Explore Items
                </Link>
              }
            />
          ) : (
            data.sent_requests.map((req) => (
              <RequestRowCard
                key={req.id}
                request={req}
                role="borrower"
                busyId={busyId}
                onCancel={(id) =>
                  runAction(id, () => cancelBorrowRequest(id), 'Request cancelled.')
                }
                onOpenReview={(r, targetName) => setReviewTarget({ request: r, targetName })}
              />
            ))
          )}
        </div>
      )}

      {activeTab === 'borrowed' && (
        <div className="space-y-3">
          {data.current_borrowed.length === 0 ? (
            <EmptyState
              icon={PackageCheck}
              title="No active borrowed items"
              description="Items with approved borrowing requests that haven't been returned yet will show here."
            />
          ) : (
            data.current_borrowed.map((req) => (
              <RequestRowCard
                key={req.id}
                request={req}
                role="borrower"
                busyId={busyId}
              />
            ))
          )}
        </div>
      )}

      {activeTab === 'history' && (
        <div className="space-y-3">
          {data.borrowing_history.length === 0 ? (
            <EmptyState
              icon={Clock}
              title="No borrowing history yet"
              description="Completed returns and past requests will appear here."
            />
          ) : (
            data.borrowing_history.map((req) => (
              <RequestRowCard
                key={req.id}
                request={req}
                role="borrower"
                busyId={busyId}
                onOpenReview={(r, targetName) => setReviewTarget({ request: r, targetName })}
              />
            ))
          )}
        </div>
      )}

      {reviewTarget && (
        <ReviewModal
          request={reviewTarget.request}
          targetName={reviewTarget.targetName}
          onClose={() => setReviewTarget(null)}
          onSubmitted={async () => {
            setReviewTarget(null);
            setSuccess('Thank you! Your rating has been saved.');
            await loadDashboard();
          }}
        />
      )}
    </div>
  );
}
