import { useCallback, useEffect, useRef, useState } from "react";
import { errorMessage } from "@/services/api";

export function useApi(fn, deps = []) {
  const [state, setState] = useState({ data: null, loading: true, error: null });
  const [tick, setTick] = useState(0);
  const quietRef = useRef(false);

  useEffect(() => {
    let cancelled = false;
    const quiet = quietRef.current;
    quietRef.current = false;
    if (!quiet) setState((s) => ({ ...s, loading: true, error: null }));
    fn()
      .then((data) => { if (!cancelled) setState({ data, loading: false, error: null }); })
      .catch((err) => { if (!cancelled && !quiet) setState({ data: null, loading: false, error: errorMessage(err) }); });
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);

  const reload = useCallback(() => setTick((t) => t + 1), []);
  const refresh = useCallback(() => { quietRef.current = true; setTick((t) => t + 1); }, []);
  return { ...state, reload, refresh };
}
