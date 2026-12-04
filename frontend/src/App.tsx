import { useEffect, useState } from 'react'
import './App.css'

type DeviceStatus = 'online' | 'offline'

type Device = {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: DeviceStatus
}

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function loadDevices() {
      try {
        setLoading(true)
        setError(null)
        const response = await fetch('/api/devices')
        if (!response.ok) throw new Error(`Request failed with ${response.status}`)
        const data: Device[] = await response.json()
        setDevices(data)
      } catch (caught) {
        setError(caught instanceof Error ? caught.message : 'Unable to load devices')
      } finally {
        setLoading(false)
      }
    }

    loadDevices()
  }, [])

  const onlineCount = devices.filter((device) => device.status === 'online').length
  const offlineCount = devices.filter((device) => device.status === 'offline').length

  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <div>
          <p className="eyebrow">Network operations</p>
          <h1>NetPulse</h1>
        </div>
        <p className="header-status"><span aria-hidden="true"></span> Inventory live</p>
      </header>

      <section className="summary-grid" aria-label="Device summary">
        <article className="summary-card">
          <p>Total Devices</p>
          <strong>{loading ? '—' : devices.length}</strong>
        </article>
        <article className="summary-card online">
          <p>Online Devices</p>
          <strong>{loading ? '—' : onlineCount}</strong>
        </article>
        <article className="summary-card offline">
          <p>Offline Devices</p>
          <strong>{loading ? '—' : offlineCount}</strong>
        </article>
      </section>

      <section className="inventory" aria-labelledby="inventory-heading">
        <div className="inventory-heading">
          <div>
            <p className="eyebrow">Asset register</p>
            <h2 id="inventory-heading">Device Inventory</h2>
          </div>
          <span>{devices.length} devices</span>
        </div>

        {loading && <p className="state" role="status">Loading device inventory...</p>}
        {!loading && error && <p className="state error" role="alert">{error}</p>}
        {!loading && !error && devices.length === 0 && (
          <p className="state">No devices are registered.</p>
        )}

        {!loading && !error && devices.length > 0 && (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Name</th>
                  <th>Type</th>
                  <th>IP Address</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {devices.map((device) => (
                  <tr key={device.device_id}>
                    <td><code>{device.device_id}</code></td>
                    <td>{device.name}</td>
                    <td>{device.device_type}</td>
                    <td>{device.ip_address}</td>
                    <td>
                      <span className={`status ${device.status}`}>
                        {device.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </main>
  )
}

export default App
