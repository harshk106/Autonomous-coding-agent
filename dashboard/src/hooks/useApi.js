import { useState, useEffect, useCallback } from 'react'

const BASE = '/api'

export function useApi(path, interval = null) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  const refresh = useCallback(() => {
    fetch(`${BASE}${path}`)
      .then((r) => r.json())
      .then(setData)
      .catch(console.error)
      .finally(() => setLoading(false))
  }, [path])

  useEffect(() => {
    refresh()
    if (interval) {
      const id = setInterval(refresh, interval)
      return () => clearInterval(id)
    }
  }, [refresh, interval])

  return { data, loading, refresh }
}

export async function postApi(path, body) {
  const r = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  return r.json()
}
