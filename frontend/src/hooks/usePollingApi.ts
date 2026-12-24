import { useCallback, useEffect, useState } from 'react'

interface PollingApiState<T> {
  data: T | null
  error: string | null
  loading: boolean
  refreshing: boolean
  updatedAt: Date | null
  refresh: () => Promise<void>
}

async function requestJson<T>(url: string): Promise<T> {
  const response = await fetch(url)
  if (!response.ok) {
    throw new Error(`Request failed (${response.status}).`)
  }
  return (await response.json()) as T
}

function messageFor(error: unknown): string {
  return error instanceof Error ? error.message : 'Unable to load monitor data.'
}

export default function usePollingApi<T>(
  url: string,
  intervalMs = 30_000,
): PollingApiState<T> {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null)

  useEffect(() => {
    let active = true
    const load = () => {
      void requestJson<T>(url)
        .then((result) => {
          if (active) {
            setData(result)
            setError(null)
            setUpdatedAt(new Date())
          }
        })
        .catch((requestError: unknown) => {
          if (active) setError(messageFor(requestError))
        })
        .finally(() => {
          if (active) setLoading(false)
        })
    }

    load()
    const timer = window.setInterval(load, intervalMs)
    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [intervalMs, url])

  const refresh = useCallback(async () => {
    setRefreshing(true)
    try {
      setData(await requestJson<T>(url))
      setError(null)
      setUpdatedAt(new Date())
    } catch (requestError) {
      setError(messageFor(requestError))
    } finally {
      setRefreshing(false)
      setLoading(false)
    }
  }, [url])

  return { data, error, loading, refreshing, updatedAt, refresh }
}
