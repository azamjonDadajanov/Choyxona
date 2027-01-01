import { useCallback, useEffect, useRef, useState } from 'react';
import api, { getErrorMessage } from '../api/client';

/** Fetch a GET endpoint and expose loading / error / reload. */
export default function useApi(url, deps = [], { skip = false } = {}) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(!skip);
  const [error, setError] = useState('');
  const requestId = useRef(0);

  const load = useCallback(
    async (silent = false) => {
      if (!url || skip) {
        setLoading(false);
        return;
      }
      const id = ++requestId.current;
      if (!silent) setLoading(true);
      setError('');
      try {
        const res = await api.get(url);
        if (id === requestId.current) setData(res.data);
      } catch (err) {
        if (id === requestId.current) setError(getErrorMessage(err));
      } finally {
        if (id === requestId.current) setLoading(false);
      }
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [url, skip, ...deps],
  );

  useEffect(() => {
    load();
  }, [load]);

  return { data, loading, error, reload: load, setData };
}
