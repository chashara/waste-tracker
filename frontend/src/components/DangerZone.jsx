import { useState } from "react";
import { deleteAllWaste } from "../api";

export default function DangerZone() {
  const [open, setOpen] = useState(false);
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  function close() {
    setOpen(false);
    setTyped("");
  }

  async function handleDelete() {
    if (typed !== "DELETE" || busy) return;
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const { deleted } = await deleteAllWaste();
      setMessage(`Deleted ${deleted} waste ${deleted === 1 ? "entry" : "entries"}.`);
      close();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card danger-zone">
      <h1>Danger zone</h1>
      <p className="muted">
        Deletes every waste entry for all restaurants. Ingredients, prices and restaurants stay. This can't be undone, so
        download the CSV above first if you want a copy.
      </p>

      {message && <p className="banner success">{message}</p>}
      {error && <p className="banner error">{error}</p>}

      {!open ? (
        <button type="button" className="btn-danger" onClick={() => setOpen(true)}>
          Delete all waste entries
        </button>
      ) : (
        <div className="inline-panel">
          <label className="field">
            <span className="label">Type DELETE to confirm</span>
            <input
              className="input"
              value={typed}
              onChange={(e) => setTyped(e.target.value)}
              autoComplete="off"
              autoFocus
            />
          </label>
          <div className="form-actions">
            <button type="button" className="btn-danger" onClick={handleDelete} disabled={typed !== "DELETE" || busy}>
              {busy ? "Deleting..." : "Delete everything"}
            </button>
            <button type="button" className="btn-ghost" onClick={close}>
              Cancel
            </button>
          </div>
        </div>
      )}
    </section>
  );
}