import { useEffect, useRef, useState } from 'react';
import { type ApiError, isAbort, toApiError } from '../api/client';

export interface ApiState<T> {
  data: T | null;
  error: ApiError | null;
  loading: boolean;
}

const IDLE = { data: null, error: null, loading: false } as const;

/**
 * Loads one API resource.
 *
 * `key` names the request (usually its URL). A new key starts a new request and drops the old one.
 * A null key means "off": nothing is loaded and old data is cleared.
 * While a new request runs the last good data stays, so the map does not flicker when it moves.
 */
export function useApi<T>(
  key: string | null,
  load: (signal: AbortSignal) => Promise<T>,
  reload = 0,
): ApiState<T> {
  const [state, setState] = useState<ApiState<T>>(key === null ? IDLE : { ...IDLE, loading: true });
  const loadRef = useRef(load);
  useEffect(() => {
    loadRef.current = load;
  });

  useEffect(() => {
    if (key === null) {
      setState(IDLE);
      return;
    }
    const ctrl = new AbortController();
    setState((s) => ({ data: s.data, error: null, loading: true }));
    loadRef.current(ctrl.signal).then(
      (data) => {
        if (!ctrl.signal.aborted) setState({ data, error: null, loading: false });
      },
      (err: unknown) => {
        if (ctrl.signal.aborted || isAbort(err)) return;
        setState({ data: null, error: toApiError(err), loading: false });
      },
    );
    return () => ctrl.abort();
  }, [key, reload]);

  return state;
}
