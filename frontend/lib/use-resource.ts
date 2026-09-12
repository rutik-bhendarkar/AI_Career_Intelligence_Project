"use client";

import { useCallback, useEffect, useState } from "react";

export function useResource<T>(load: () => Promise<T>) {
  const [data, setData] = useState<T>(); const [error, setError] = useState<string>(); const [loading, setLoading] = useState(true);
  const refresh = useCallback(async () => { setLoading(true); setError(undefined); try { setData(await load()); } catch (reason) { setError(reason instanceof Error ? reason.message : "Unable to load this information."); } finally { setLoading(false); } }, [load]);
  useEffect(() => { void refresh(); }, [refresh]);
  return { data, error, loading, refresh, setData };
}
