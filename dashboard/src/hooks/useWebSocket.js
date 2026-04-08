import { useEffect, useRef, useState } from 'react'

export function useWebSocket(url) {
  const ws = useRef(null)
  const [events, setEvents] = useState([])
  const [connected, setConnected] = useState(false)

  useEffect(() => {
    const connect = () => {
      ws.current = new WebSocket(url)
      ws.current.onopen = () => setConnected(true)
      ws.current.onclose = () => {
        setConnected(false)
        setTimeout(connect, 3000)
      }
      ws.current.onmessage = (e) => {
        try {
          const msg = JSON.parse(e.data)
          setEvents((prev) => [msg, ...prev].slice(0, 100))
        } catch {}
      }
    }
    connect()
    return () => ws.current?.close()
  }, [url])

  return { events, connected }
}
