import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import './App.css'

type DeviceStatus = 'online' | 'offline'
type DeviceType = 'router' | 'switch' | 'server'

type Device = {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

const emptyForm = {
  device_id: '',
  name: '',
  device_type: 'router' as DeviceType,
  ip_address: '',
  status: 'online' as DeviceStatus,
}

function App() {
  const [fullInventory, setFullInventory] = useState<Device[]>([])
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [typeFilter, setTypeFilter] = useState('')
  const [formOpen, setFormOpen] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  const [form, setForm] = useState(emptyForm)

  async function loadFullInventory() {
    const response = await fetch('/api/devices')
    if (!response.ok) throw new Error(`Request failed with ${response.status}`)
    const data: Device[] = await response.json()
    setFullInventory(data)
  }

  async function loadFilteredInventory() {
    try {
      setLoading(true)
      setError(null)

      const params = new URLSearchParams()
      if (search.trim()) params.set('search', search.trim())
      if (statusFilter) params.set('status', statusFilter)
      if (typeFilter) params.set('device_type', typeFilter)

      const response = await fetch(`/api/devices${params.size ? `?${params}` : ''}`)
      if (!response.ok) throw new Error(`Request failed with ${response.status}`)
      const data: Device[] = await response.json()
      setDevices(data)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Unable to load devices')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadFullInventory().catch((caught) => {
      setError(caught instanceof Error ? caught.message : 'Unable to load devices')
      setLoading(false)
    })
  }, [])

  useEffect(() => {
    const timeout = window.setTimeout(loadFilteredInventory, 250)
    return () => window.clearTimeout(timeout)
  }, [search, statusFilter, typeFilter])

  const onlineCount = fullInventory.filter((device) => device.status === 'online').length
  const offlineCount = fullInventory.filter((device) => device.status === 'offline').length

  function clearFilters() {
    setSearch('')
    setStatusFilter('')
    setTypeFilter('')
  }

  async function submitDevice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError(null)

    if (!form.device_id.trim() || !form.name.trim() || !form.ip_address.trim()) {
      setFormError('Device ID, name and IP address are required.')
      return
    }

    setSubmitting(true)
    try {
      const response = await fetch('/api/devices', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          device_id: form.device_id.trim(),
          name: form.name.trim(),
          device_type: form.device_type,
          ip_address: form.ip_address.trim(),
          status: form.status,
        }),
      })

      const body = await response.json().catch(() => null)
      if (!response.ok) {
        const detail = Array.isArray(body?.detail)
          ? body.detail.map((item: { msg?: string }) => item.msg).join(', ')
          : body?.detail
        throw new Error(detail || `Registration failed with ${response.status}`)
      }

      setSuccess(`${form.name.trim()} was registered successfully.`)
      setForm(emptyForm)
      setFormOpen(false)
      await Promise.all([loadFullInventory(), loadFilteredInventory()])
    } catch (caught) {
      setFormError(caught instanceof Error ? caught.message : 'Unable to register device')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <div>
          <p className="eyebrow">Network operations</p>
          <h1>NetPulse</h1>
        </div>
        <button className="primary-button" type="button" onClick={() => setFormOpen(true)}>
          Add Device
        </button>
      </header>

      {success && <p className="success-message" role="status">{success}</p>}

      <section className="summary-grid" aria-label="Device summary">
        <article className="summary-card">
          <p>Total Devices</p>
          <strong>{fullInventory.length}</strong>
        </article>
        <article className="summary-card online">
          <p>Online Devices</p>
          <strong>{onlineCount}</strong>
        </article>
        <article className="summary-card offline">
          <p>Offline Devices</p>
          <strong>{offlineCount}</strong>
        </article>
      </section>

      <section className="inventory" aria-labelledby="inventory-heading">
        <div className="inventory-heading">
          <div>
            <p className="eyebrow">Asset register</p>
            <h2 id="inventory-heading">Device Inventory</h2>
          </div>
          <span>{devices.length} matching devices</span>
        </div>

        <div className="filter-bar" aria-label="Inventory filters">
          <label>
            Search
            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Name or IP address"
            />
          </label>
          <label>
            Status
            <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
              <option value="">All</option>
              <option value="online">Online</option>
              <option value="offline">Offline</option>
            </select>
          </label>
          <label>
            Device Type
            <select value={typeFilter} onChange={(event) => setTypeFilter(event.target.value)}>
              <option value="">All</option>
              <option value="router">Router</option>
              <option value="switch">Switch</option>
              <option value="server">Server</option>
            </select>
          </label>
          <button className="secondary-button" type="button" onClick={clearFilters}>Clear Filters</button>
        </div>

        {loading && <p className="state" role="status">Loading device inventory...</p>}
        {!loading && error && <p className="state error" role="alert">{error}</p>}
        {!loading && !error && devices.length === 0 && (
          <p className="state">No devices match the selected filters.</p>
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
                    <td><span className={`status ${device.status}`}>{device.status}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {formOpen && (
        <div className="modal-backdrop" role="presentation" onMouseDown={() => setFormOpen(false)}>
          <section
            className="device-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="add-device-heading"
            onMouseDown={(event) => event.stopPropagation()}
          >
            <div className="modal-heading">
              <div>
                <p className="eyebrow">New asset</p>
                <h2 id="add-device-heading">Add Device</h2>
              </div>
              <button className="icon-button" type="button" aria-label="Close" onClick={() => setFormOpen(false)}>×</button>
            </div>

            <form onSubmit={submitDevice}>
              {formError && <p className="form-error" role="alert">{formError}</p>}
              <div className="form-grid">
                <label>
                  Device ID
                  <input value={form.device_id} onChange={(event) => setForm({ ...form, device_id: event.target.value })} required />
                </label>
                <label>
                  Device Name
                  <input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} required />
                </label>
                <label>
                  Device Type
                  <select value={form.device_type} onChange={(event) => setForm({ ...form, device_type: event.target.value as DeviceType })}>
                    <option value="router">Router</option>
                    <option value="switch">Switch</option>
                    <option value="server">Server</option>
                  </select>
                </label>
                <label>
                  IP Address
                  <input value={form.ip_address} onChange={(event) => setForm({ ...form, ip_address: event.target.value })} required />
                </label>
                <label>
                  Status
                  <select value={form.status} onChange={(event) => setForm({ ...form, status: event.target.value as DeviceStatus })}>
                    <option value="online">Online</option>
                    <option value="offline">Offline</option>
                  </select>
                </label>
              </div>
              <div className="modal-actions">
                <button className="secondary-button" type="button" onClick={() => setFormOpen(false)}>Cancel</button>
                <button className="primary-button" type="submit" disabled={submitting}>{submitting ? 'Adding...' : 'Add Device'}</button>
              </div>
            </form>
          </section>
        </div>
      )}
    </main>
  )
}

export default App
