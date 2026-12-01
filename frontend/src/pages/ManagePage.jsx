import { useEffect, useMemo, useState } from "react";
import { deleteIngredient, exportWasteUrl, getIngredients, getRestaurants } from "../api";
import IngredientForm from "../components/IngredientForm";
import { formatMoney, todayISO } from "../utils";

function daysAgo(n) {
  const d = new Date();
  d.setDate(d.getDate() - n);
  return d.toLocaleDateString("sv-SE"); // YYYY-MM-DD in local time
}

export default function ManagePage() {
  const [ingredients, setIngredients] = useState([]);
  const [restaurants, setRestaurants] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [editingId, setEditingId] = useState(null); // an ingredient id, or "new"
  const [message, setMessage] = useState("");

  const [exportRestaurant, setExportRestaurant] = useState("");
  const [exportFrom, setExportFrom] = useState(daysAgo(29));
  const [exportTo, setExportTo] = useState(todayISO());

  useEffect(() => {
    Promise.all([getIngredients(), getRestaurants()])
      .then(([ingredientList, restaurantList]) => {
        setIngredients(ingredientList);
        setRestaurants(restaurantList);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  const categories = useMemo(() => [...new Set(ingredients.map((i) => i.category))], [ingredients]);
  const visible = useMemo(() => {
    const q = search.trim().toLowerCase();
    return q ? ingredients.filter((i) => i.name.toLowerCase().includes(q)) : ingredients;
  }, [ingredients, search]);

  const byName = (a, b) => a.name.localeCompare(b.name, "fi");

  function handleSaved(saved) {
    setIngredients((list) => [...list.filter((i) => i.id !== saved.id), saved].sort(byName));
    setEditingId(null);
    setMessage(`Saved ${saved.name} at ${formatMoney(saved.price_per_kg)}/kg.`);
  }

  async function handleDelete(ingredient) {
    if (!window.confirm(`Delete ${ingredient.name}?`)) return;
    try {
      await deleteIngredient(ingredient.id);
      setIngredients((list) => list.filter((i) => i.id !== ingredient.id));
      setMessage(`Deleted ${ingredient.name}.`);
    } catch (err) {
      setMessage("");
      setError(err.message);
    }
  }

  if (loading) return <p className="muted">Loading...</p>;

  return (
    <div className="manage-layout">
      <section className="card">
        <div className="card-head">
          <h1>Ingredients</h1>
          {editingId !== "new" && (
            <button type="button" className="btn-primary small" onClick={() => setEditingId("new")}>
              Add ingredient
            </button>
          )}
        </div>
        <p className="muted">
          Found a price on a supplier site? Add it here once and it is saved for everyone. Changing a price only
          affects new entries.
        </p>

        {editingId === "new" && (
          <div className="inline-panel">
            <IngredientForm categories={categories} onSaved={handleSaved} onCancel={() => setEditingId(null)} />
          </div>
        )}

        {error && <p className="banner error">{error}</p>}
        {message && <p className="banner success">{message}</p>}

        <input
          className="input"
          placeholder="Search ingredients..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />

        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Ingredient</th>
                <th>Category</th>
                <th>€/kg</th>
                <th>g/piece</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {visible.map((i) =>
                editingId === i.id ? (
                  <tr key={i.id}>
                    <td colSpan={5}>
                      <IngredientForm
                        ingredient={i}
                        categories={categories}
                        onSaved={handleSaved}
                        onCancel={() => setEditingId(null)}
                      />
                    </td>
                  </tr>
                ) : (
                  <tr key={i.id}>
                    <td>{i.name}</td>
                    <td>{i.category}</td>
                    <td>{formatMoney(i.price_per_kg)}</td>
                    <td>{i.grams_per_piece ?? "-"}</td>
                    <td className="actions">
                      <button type="button" className="btn-ghost" onClick={() => setEditingId(i.id)}>
                        Edit
                      </button>
                      <button type="button" className="btn-ghost danger" onClick={() => handleDelete(i)}>
                        Delete
                      </button>
                    </td>
                  </tr>
                )
              )}
              {visible.length === 0 && (
                <tr>
                  <td colSpan={5} className="muted">
                    No ingredients found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      <section className="card">
        <h1>Export waste data</h1>
        <p className="muted">Downloads a CSV file that opens directly in Excel.</p>
        <div className="row">
          <label className="field">
            <span className="label">Restaurant</span>
            <select className="input" value={exportRestaurant} onChange={(e) => setExportRestaurant(e.target.value)}>
              <option value="">All restaurants</option>
              {restaurants.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span className="label">From</span>
            <input className="input" type="date" value={exportFrom} max={exportTo} onChange={(e) => setExportFrom(e.target.value)} />
          </label>
          <label className="field">
            <span className="label">To</span>
            <input className="input" type="date" value={exportTo} min={exportFrom} onChange={(e) => setExportTo(e.target.value)} />
          </label>
        </div>
        <a
          className="btn-primary link-button"
          href={exportWasteUrl({ restaurant_id: exportRestaurant, date_from: exportFrom, date_to: exportTo })}
        >
          Download CSV
        </a>
      </section>
    </div>
  );
}