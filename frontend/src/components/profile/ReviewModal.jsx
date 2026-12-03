import { useState } from 'react';
import { Star, X } from 'lucide-react';
import { submitReview } from '../../api/usersApi';
import Alert from '../common/Alert';
import { getErrorMessage } from '../../utils/formatters';

export default function ReviewModal({ request, targetName, onClose, onSubmitted }) {
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await submitReview({
        request_id: request.id,
        rating,
        comment: comment.trim(),
      });
      onSubmitted(request.id);
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to submit review.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h3 className="text-lg font-bold text-slate-900">Rate Your Experience</h3>
            <p className="mt-0.5 text-sm text-slate-500">
              Review <span className="font-medium text-slate-700">{targetName}</span> for{' '}
              <span className="font-medium text-slate-700">{request.item?.name}</span>
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="mt-4">
          <Alert type="error" message={error} onDismiss={() => setError('')} />
        </div>

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700">Rating</label>
            <div className="mt-2 flex items-center gap-1.5">
              {[1, 2, 3, 4, 5].map((num) => (
                <button
                  key={num}
                  type="button"
                  onClick={() => setRating(num)}
                  className="rounded-md p-1 transition hover:bg-amber-50"
                  aria-label={`Rate ${num} star${num > 1 ? 's' : ''}`}
                >
                  <Star
                    className={`h-7 w-7 ${
                      num <= rating ? 'fill-amber-400 text-amber-400' : 'text-slate-300'
                    }`}
                  />
                </button>
              ))}
              <span className="ml-2 text-sm font-semibold text-slate-700">{rating} / 5</span>
            </div>
          </div>

          <div>
            <label htmlFor="review-comment" className="block text-sm font-medium text-slate-700">
              Comment (optional)
            </label>
            <textarea
              id="review-comment"
              rows={3}
              maxLength={500}
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              placeholder="Was the item in great shape and returned on time?"
              className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              {submitting ? 'Submitting...' : 'Submit Review'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
