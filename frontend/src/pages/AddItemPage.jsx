import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ImagePlus, Save } from 'lucide-react';
import { createItem, fetchItemById, updateItem } from '../api/itemsApi';
import Alert from '../components/common/Alert';
import Spinner from '../components/common/Spinner';
import { ITEM_CATEGORIES, ITEM_CONDITIONS } from '../utils/constants';
import { getErrorMessage, resolveMediaUrl } from '../utils/formatters';

export default function AddItemPage() {
  const { itemId } = useParams();
  const isEditing = Boolean(itemId);
  const navigate = useNavigate();

  const [form, setForm] = useState({
    name: '',
    description: '',
    category: ITEM_CATEGORIES[0],
    condition: 'Good',
    is_available: true,
  });
  const [imageFile, setImageFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [loadingInitial, setLoadingInitial] = useState(isEditing);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!isEditing) return;
    let active = true;
    async function loadItem() {
      try {
        const data = await fetchItemById(itemId);
        if (!active) return;
        setForm({
          name: data.name,
          description: data.description,
          category: data.category,
          condition: data.condition,
          is_available: data.is_available,
        });
        setPreviewUrl(resolveMediaUrl(data.image_url));
      } catch (err) {
        if (active) setError(getErrorMessage(err, 'Unable to load item details.'));
      } finally {
        if (active) setLoadingInitial(false);
      }
    }
    loadItem();
    return () => {
      active = false;
    };
  }, [isEditing, itemId]);

  useEffect(() => {
    return () => {
      if (previewUrl && previewUrl.startsWith('blob:')) {
        URL.revokeObjectURL(previewUrl);
      }
    };
  }, [previewUrl]);

  const handleImageChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      setError('Image size must be 5 MB or less.');
      return;
    }
    setError('');
    setImageFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!isEditing && !imageFile) {
      setError('Please upload a clear photo of the item.');
      return;
    }

    const payload = new FormData();
    payload.append('name', form.name.trim());
    payload.append('description', form.description.trim());
    payload.append('category', form.category);
    payload.append('condition', form.condition);
    payload.append('is_available', String(form.is_available));
    if (imageFile) {
      payload.append('image', imageFile);
    }

    setSubmitting(true);
    try {
      const saved = isEditing
        ? await updateItem(itemId, payload)
        : await createItem(payload);
      navigate(`/items/${saved.id}`);
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to save item listing.'));
    } finally {
      setSubmitting(false);
    }
  };

  if (loadingInitial) {
    return <Spinner fullScreen label="Loading item..." />;
  }

  const inputClass =
    'mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:placeholder-slate-400';

  return (
    <div className="mx-auto max-w-2xl px-4 py-8 sm:px-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:p-8">
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
          {isEditing ? 'Edit Item Listing' : 'List an Item to Lend'}
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Share unused gear with fellow students on campus.
        </p>

        <div className="mt-4">
          <Alert type="error" message={error} onDismiss={() => setError('')} />
        </div>

        <form onSubmit={handleSubmit} className="mt-6 space-y-5">
          <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
              Item Image {isEditing ? '(optional to replace)' : '*'}
            </label>
            <label className="mt-1.5 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 p-4 text-center transition hover:border-indigo-400 hover:bg-indigo-50/40 dark:border-slate-700 dark:bg-slate-800/70 dark:hover:border-indigo-500">
              {previewUrl ? (
                <img
                  src={previewUrl}
                  alt="Preview"
                  className="max-h-56 w-full rounded-lg object-contain"
                />
              ) : (
                <div className="py-6">
                  <ImagePlus className="mx-auto h-8 w-8 text-slate-400" />
                  <p className="mt-2 text-sm font-medium text-slate-700 dark:text-slate-200">
                    Click to upload an item photo
                  </p>
                  <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                    PNG, JPG, WebP up to 5 MB
                  </p>
                </div>
              )}
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp,image/gif"
                onChange={handleImageChange}
                className="sr-only"
              />
            </label>
          </div>

          <div>
            <label
              htmlFor="item-name"
              className="block text-sm font-medium text-slate-700 dark:text-slate-300"
            >
              Item Name *
            </label>
            <input
              id="item-name"
              type="text"
              required
              minLength={2}
              maxLength={100}
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="e.g., Casio fx-991EX Scientific Calculator"
              className={inputClass}
            />
          </div>

          <div>
            <label
              htmlFor="item-desc"
              className="block text-sm font-medium text-slate-700 dark:text-slate-300"
            >
              Description *
            </label>
            <textarea
              id="item-desc"
              rows={4}
              required
              minLength={10}
              maxLength={1500}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="Describe the item, included accessories, and pickup details on campus..."
              className={inputClass}
            />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label
                htmlFor="item-cat"
                className="block text-sm font-medium text-slate-700 dark:text-slate-300"
              >
                Category *
              </label>
              <select
                id="item-cat"
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className={inputClass}
              >
                {ITEM_CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label
                htmlFor="item-cond"
                className="block text-sm font-medium text-slate-700 dark:text-slate-300"
              >
                Condition *
              </label>
              <select
                id="item-cond"
                value={form.condition}
                onChange={(e) => setForm({ ...form, condition: e.target.value })}
                className={inputClass}
              >
                {ITEM_CONDITIONS.map((cond) => (
                  <option key={cond} value={cond}>
                    {cond}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <label className="flex items-center gap-3 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3 dark:border-slate-700 dark:bg-slate-800/70">
            <input
              type="checkbox"
              checked={form.is_available}
              onChange={(e) => setForm({ ...form, is_available: e.target.checked })}
              className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
            />
            <div>
              <span className="block text-sm font-medium text-slate-800 dark:text-slate-200">
                Available for borrowing
              </span>
              <span className="block text-xs text-slate-500 dark:text-slate-400">
                Students can see this item in Explore and send borrowing requests.
              </span>
            </div>
          </label>

          <div className="flex items-center justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={() => navigate(-1)}
              className="rounded-lg border border-slate-300 px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              <Save className="h-4 w-4" />
              {submitting
                ? isEditing
                  ? 'Saving changes...'
                  : 'Publishing...'
                : isEditing
                  ? 'Save Changes'
                  : 'Publish Item'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
