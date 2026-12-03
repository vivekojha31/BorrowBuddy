import { REQUEST_STATUS_STYLES } from '../../utils/constants';

export default function StatusBadge({ status }) {
  const key = (status || 'pending').toLowerCase();
  const style = REQUEST_STATUS_STYLES[key] || REQUEST_STATUS_STYLES.cancelled;

  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${style}`}
    >
      {key}
    </span>
  );
}
