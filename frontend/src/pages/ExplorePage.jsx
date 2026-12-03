import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Package, PackagePlus } from 'lucide-react';
import { fetchItems } from '../api/itemsApi';
import { useAuth } from '../context/AuthContext';
import Alert from '../components/common/Alert';
import EmptyState from '../components/common/EmptyState';
import Spinner from '../components/common/Spinner';
import ItemCard from '../components/items/ItemCard';
import ItemFilters from '../components/items/ItemFilters';
import { getErrorMessage } from '../utils/formatters';

export default function ExplorePage() {
  const { isAuthenticated } = useAuth();
  const [items, setItems] = useState([]);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [category, setCategory] = useState('All');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(search.trim());
    }, 250);
    return () => clearTimeout(timer);
  }, [search]);

  useEffect(() => {
    let active = true;
    async function loadItems() {
      setLoading(true);
      setError('');
      try {
        const params = { available_only: true };
        if (debouncedSearch) params.search = debouncedSearch;
        if (category && category !== 'All') params.category = category;
        const data = await fetchItems(params);
        if (active) setItems(data);
      } catch (err) {
        if (active) setError(getErrorMessage(err, 'Failed to load items.'));
      } finally {
        if (active) setLoading(false);
      }
    }
    loadItems();
    return () => {
      active = false;
    };
  }, [debouncedSearch, category]);

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div className="mb-8 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white sm:text-3xl">
            Explore Campus Items
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
            Borrow calculators, lab equipment, textbooks, and gear directly from fellow students.
          </p>
        </div>
        {isAuthenticated && (
          <Link
            to="/add-item"
            className="inline-flex shrink-0 items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700"
          >
            <PackagePlus className="h-4 w-4" />
            List an Item
          </Link>
        )}
      </div>

      <ItemFilters
        search={search}
        onSearchChange={setSearch}
        category={category}
        onCategoryChange={setCategory}
      />

      <div className="mt-6">
        <Alert type="error" message={error} onDismiss={() => setError('')} />
      </div>

      {loading ? (
        <Spinner label="Loading available campus items..." />
      ) : items.length === 0 ? (
        <div className="mt-6">
          <EmptyState
            icon={Package}
            title="No items found"
            description={
              debouncedSearch || category !== 'All'
                ? 'Try clearing your search term or switching to another category.'
                : 'No items are currently listed. Be the first student to share an item!'
            }
            action={
              isAuthenticated ? (
                <Link
                  to="/add-item"
                  className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
                >
                  <PackagePlus className="h-4 w-4" />
                  Add an Item
                </Link>
              ) : (
                <Link
                  to="/register"
                  className="inline-flex items-center rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
                >
                  Sign up to list an item
                </Link>
              )
            }
          />
        </div>
      ) : (
        <div className="mt-6 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((item) => (
            <ItemCard key={item.id} item={item} />
          ))}
        </div>
      )}
    </div>
  );
}
