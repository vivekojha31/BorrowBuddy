import { Link } from 'react-router-dom';
import { Star, User } from 'lucide-react';
import { resolveMediaUrl } from '../../utils/formatters';

export default function ItemCard({ item }) {
  return (
    <Link
      to={`/items/${item.id}`}
      className="group flex flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm transition hover:border-indigo-300 hover:shadow-md dark:border-slate-800 dark:bg-slate-900 dark:hover:border-indigo-500/60"
    >
      <div className="relative aspect-[4/3] w-full overflow-hidden bg-slate-100 dark:bg-slate-800">
        <img
          src={resolveMediaUrl(item.image_url)}
          alt={item.name}
          className="h-full w-full object-cover transition duration-300 group-hover:scale-[1.02]"
          loading="lazy"
        />
        <span className="absolute left-3 top-3 rounded-full bg-white/95 px-2.5 py-1 text-xs font-medium text-slate-700 shadow-sm dark:bg-slate-900/90 dark:text-slate-200">
          {item.category}
        </span>
        {!item.is_available && (
          <span className="absolute right-3 top-3 rounded-full bg-slate-900/80 px-2.5 py-1 text-xs font-medium text-white">
            Unavailable
          </span>
        )}
      </div>

      <div className="flex flex-1 flex-col justify-between p-4">
        <div>
          <div className="flex items-start justify-between gap-2">
            <h3 className="line-clamp-1 text-base font-semibold text-slate-900 group-hover:text-indigo-600 dark:text-white dark:group-hover:text-indigo-400">
              {item.name}
            </h3>
            <span className="shrink-0 rounded-md bg-indigo-50 px-2 py-0.5 text-xs font-medium text-indigo-700 dark:bg-indigo-950/70 dark:text-indigo-300">
              {item.condition}
            </span>
          </div>
          <p className="mt-1.5 line-clamp-2 text-sm text-slate-500 dark:text-slate-400">
            {item.description}
          </p>
        </div>

        {item.owner && (
          <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-xs text-slate-600 dark:border-slate-800 dark:text-slate-400">
            <div className="flex items-center gap-1.5 truncate">
              {item.owner.photo_url ? (
                <img
                  src={resolveMediaUrl(item.owner.photo_url)}
                  alt={item.owner.name}
                  className="h-4 w-4 shrink-0 rounded-full object-cover"
                />
              ) : (
                <User className="h-3.5 w-3.5 shrink-0 text-slate-400" />
              )}
              <span className="truncate font-medium text-slate-700 dark:text-slate-200">
                {item.owner.name}
              </span>
              <span className="text-slate-400">·</span>
              <span className="truncate text-slate-500 dark:text-slate-400">
                {item.owner.hostel ? `${item.owner.hostel} · ` : ''}
                {item.owner.department}
              </span>
            </div>
            {item.owner.rating_count > 0 && (
              <div className="ml-2 flex shrink-0 items-center gap-1 font-medium text-amber-600 dark:text-amber-400">
                <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
                <span>{item.owner.rating_avg.toFixed(1)}</span>
              </div>
            )}
          </div>
        )}
      </div>
    </Link>
  );
}
