
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiRequest } from "../services/api";

function CollectionPointDashboard() {
  const navigate = useNavigate();

  const user = JSON.parse(localStorage.getItem("user") || "null");

  const [inventory, setInventory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [adding, setAdding] = useState(false);

  const [formData, setFormData] = useState({
    item_type: "blanket",
    quantity: "",
  });

  async function loadInventory() {
    setLoading(true);
    setError("");

    try {
      const data = await apiRequest("/inventory/");
      setInventory(data.inventory);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadInventory();
  }, []);

  function handleLogout() {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    navigate("/login");
  }

  function handleInputChange(e) {
    const { name, value } = e.target;

    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }));
  }

  async function handleAddDonation(e) {
    e.preventDefault();

    setError("");
    setSuccess("");

    const quantity = Number(formData.quantity);

    if (!Number.isInteger(quantity) || quantity <= 0) {
      setError("Please enter a valid positive whole number.");
      return;
    }

    setAdding(true);

    try {
      const data = await apiRequest("/inventory/", {
        method: "POST",
        body: JSON.stringify({
          item_type: formData.item_type,
          quantity,
        }),
      });

      setSuccess(data.message);

      setFormData({
        item_type: "blanket",
        quantity: "",
      });

      await loadInventory();
    } catch (err) {
      setError(err.message);
    } finally {
      setAdding(false);
    }
  }

  const totals = inventory.reduce(
    (acc, item) => ({
      donated: acc.donated + item.total_donated,
      available: acc.available + item.available_quantity,
      reserved: acc.reserved + item.reserved_quantity,
      delivered: acc.delivered + item.delivered_quantity,
    }),
    {
      donated: 0,
      available: 0,
      reserved: 0,
      delivered: 0,
    }
  );

  return (
    <div className="dashboard-container">
      <header className="dashboard-header">
        <div>
          <h1>Blanket Run</h1>
          <p>Collection Point Dashboard</p>
        </div>

        <button onClick={handleLogout}>Logout</button>
      </header>

      <main className="dashboard-content">
        <section className="welcome-section">
          <div>
            <h2>Welcome, {user?.name || "Collection Point"}!</h2>
            <p>Manage donated stock and monitor inventory.</p>
          </div>

          <button onClick={loadInventory}>Refresh</button>
        </section>

        {/* Add Donation Form */}
        <section className="dashboard-section">
          <h2>Record New Donation</h2>

          <form className="request-form" onSubmit={handleAddDonation}>
            <div className="form-group">
              <label htmlFor="item_type">Item Type</label>

              <select
                id="item_type"
                name="item_type"
                value={formData.item_type}
                onChange={handleInputChange}
              >
                <option value="blanket">Blanket</option>
                <option value="jacket">Jacket</option>
              </select>
            </div>

            <div className="form-group">
              <label htmlFor="quantity">Quantity Donated</label>

              <input
                id="quantity"
                type="number"
                name="quantity"
                min="1"
                step="1"
                placeholder="Enter quantity"
                value={formData.quantity}
                onChange={handleInputChange}
                required
              />
            </div>

            <button type="submit" disabled={adding}>
              {adding ? "Adding..." : "Add Donation"}
            </button>
          </form>
        </section>

        {success && <p className="success-message">{success}</p>}
        {error && <p className="error-message">{error}</p>}

        {loading && <p>Loading inventory...</p>}

        {!loading && (
          <>
            {/* Inventory Statistics */}
            <section className="stats-grid">
              <div className="stat-card">
                <h3>{totals.donated}</h3>
                <p>Total Donated</p>
              </div>

              <div className="stat-card">
                <h3>{totals.available}</h3>
                <p>Available Stock</p>
              </div>

              <div className="stat-card">
                <h3>{totals.reserved}</h3>
                <p>Reserved Stock</p>
              </div>

              <div className="stat-card">
                <h3>{totals.delivered}</h3>
                <p>Delivered Stock</p>
              </div>
            </section>

            {/* Inventory Cards */}
            <section className="dashboard-section">
              <h2>Current Inventory</h2>

              {inventory.length === 0 ? (
                <p>No inventory has been recorded yet.</p>
              ) : (
                <div className="card-grid">
                  {inventory.map((item) => (
                    <div className="data-card" key={item.item_type}>
                      <div className="card-heading">
                        <h3>{item.item_type}</h3>
                      </div>

                      <p>
                        <strong>Total Donated:</strong>{" "}
                        {item.total_donated}
                      </p>

                      <p>
                        <strong>Available:</strong>{" "}
                        {item.available_quantity}
                      </p>

                      <p>
                        <strong>Reserved:</strong>{" "}
                        {item.reserved_quantity}
                      </p>

                      <p>
                        <strong>Delivered:</strong>{" "}
                        {item.delivered_quantity}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </>
        )}
      </main>
    </div>
  );
}

export default CollectionPointDashboard;
