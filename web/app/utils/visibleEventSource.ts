const HIDDEN_TIMEOUT = 60_000

export function visibleEventSource(
  url: string,
  configure: (source: EventSource) => void,
  onConnection: (connected: boolean) => void = () => {},
) {
  let source: EventSource | undefined
  let timer: ReturnType<typeof setTimeout> | undefined

  function open() {
    if (source) return
    const connection = new EventSource(url)
    source = connection
    const updateConnection = () => {
      if (source === connection) onConnection(connection.readyState === EventSource.OPEN)
    }
    connection.addEventListener('open', updateConnection)
    connection.addEventListener('error', updateConnection)
    configure(connection)
  }

  function close() {
    source?.close()
    source = undefined
    onConnection(false)
  }

  function visibilityChanged() {
    clearTimeout(timer)
    if (document.visibilityState === 'visible') open()
    else if (source) timer = setTimeout(close, HIDDEN_TIMEOUT)
  }

  document.addEventListener('visibilitychange', visibilityChanged)
  visibilityChanged()
  return () => {
    document.removeEventListener('visibilitychange', visibilityChanged)
    clearTimeout(timer)
    close()
  }
}
