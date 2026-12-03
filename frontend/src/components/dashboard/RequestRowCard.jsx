import { Link } from 'react-router-dom';
import { Calendar, Check, RotateCcw, Star, X } from 'lucide-react';
import StatusBadge from '../common/StatusBadge';
import { formatDate, resolveMediaUrl } from '../../utils/formatters';

export default function RequestRowCard({
  request,
  role,
  busyId,
  onApprove,
  onReject,
  onConfirmReturn,
  onCancel,
  onOpenReview,
}) {
  const peer = role === 'owner' ? request.borrower : request.owner;
  const peerLabel = role === 'owner' ? 'Requested by' : 'Owner';
  const isBusy = busyId === request.id;

  return (
    <div className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:flex-row sm:items-center">
      <div className="flex items-start gap-4">
        {request.item?.image_url && (
          <Link to={`/items/${request.item.id}`} className="shrink-0">
            <img
              src={resolveMediaUrl(request.item.image_url)}
              alt={request.item.name}
              className="h-16 w-20 rounded-lg border border-slate-200 object-cover dark:border-slate-700"
            />
          </Link>
        )}

        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <Link
              to={`/items/${request.item_id}`}
              className="truncate text-base font-semibold text-slate-900 hover:text-indigo-600 dark:text-white dark:hover:text-indigo-400"
            >
              {request.item?.name || 'Item'}
            </Link>
            <StatusBadge status={request.status} />
          </div>

          <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-600 dark:text-slate-400">
            <span className="inline-flex items-center gap-1">
              <Calendar className="h-3.5 w-3.5 text-slate-400" />
              {formatDate(request.start_date)} – {formatDate(request.end_date)}
            </span>
            {peer && (
              <span>
                {peerLabel}:{' '}
                <Link
                  to={`/profile/${peer.id}`}
                  className="font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                >
                  {peer.name}
                </Link>{' '}
                ({peer.department})
              </span>
            )}
          </div>

          {request.note && (
            <p className="mt-2 rounded-md bg-slate-50 px-2.5 py-1.5 text-xs text-slate-600 dark:bg-slate-800 dark:text-slate-300">
              “{request.note}”
            </p>
          )}
        </div>
      </div>

      {/* Action Buttons */}
      <div className="flex shrink-0 flex-wrap items-center gap-2">
        {role === 'owner' && request.status === 'pending' && (
          <>
            <button
              type="button"
              disabled={isBusy}
              onClick={() => onApprove(request.id)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              <Check className="h-3.5 w-3.5" />
              Accept
            </button>
            <button
              type="button"
              disabled={isBusy}
              onClick={() => onReject(request.id)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100 disabled:opacity-50 dark:border-rose-900 dark:bg-rose-950/60 dark:text-rose-300"
            >
              <X className="h-3.5 w-3.5" />
              Reject
            </button>
          </>
        )}

        {role === 'owner' && request.status === 'approved' && (
          <button
            type="button"
            disabled={isBusy}
            onClick={() => onConfirmReturn(request.id)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Confirm Returned
          </button>
        )}

        {role === 'borrower' && request.status === 'pending' && (
          <button
            type="button"
            disabled={isBusy}
            onClick={() => onCancel(request.id)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            Cancel Request
          </button>
        )}

        {request.status === 'returned' && !request.has_reviewed && (
          <button
            type="button"
            onClick={() => onOpenReview(request, peer?.name || 'Student')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-amber-200 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-800 hover:bg-amber-100 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-300"
          >
            <Star className="h-3.5 w-3.5" />
            Rate {role === 'owner' ? 'Borrower' : 'Owner'}
          </button>
        )}

        {request.status === 'returned' && request.has_reviewed && (
          <span className="text-xs font-medium text-emerald-700 dark:text-emerald-400">
            Reviewed ✓
          </span>
        )}
      </div>
    </div>
  );
}
