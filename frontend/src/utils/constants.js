export const ITEM_CATEGORIES = [
  'Electronics',
  'Books & Notes',
  'Lab Equipment',
  'Sports & Fitness',
  'Musical Instruments',
  'Tools & Hardware',
  'Other',
];

export const EXPLORE_CATEGORIES = ['All', ...ITEM_CATEGORIES];

export const ITEM_CONDITIONS = ['New', 'Like New', 'Good', 'Fair'];

export const HOSTEL_OPTIONS = [
  'BH1',
  'BH2',
  'BH3',
  'BH4',
  'BH5',
  'BH6',
  'BH7',
  'BH8',
  'GH1',
  'GH2',
  'GH3',
  'GH4',
  'GH5',
  'GH6',
  'Day Scholar',
];

export const REQUEST_STATUS_STYLES = {
  pending:
    'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800',
  approved:
    'bg-indigo-50 text-indigo-700 border-indigo-200 dark:bg-indigo-950/60 dark:text-indigo-300 dark:border-indigo-800',
  rejected:
    'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950/60 dark:text-rose-300 dark:border-rose-800',
  returned:
    'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800',
  cancelled:
    'bg-slate-100 text-slate-600 border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700',
};
