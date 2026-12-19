
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiRequest } from "../services/api";

function ShelterDashboard() {
  const navigate = useNavigate();
  const user = JSON.parse(localStorage.getItem("user") || "null");

  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [creating, setCreating] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [saving, setSaving] = useState(false);
  const [cancellingId, setCancellingId] = useState(null);

  const [formData, setFormData] = useState({
    item_type: "blanket",
    quantity_requested: "",
    priority: "medium",
  });

  const [editData, setEditData] = useState({
    quantity_requested: "",
    priority: "medium",
  });

  async function loadRequests() {
    setLoading(true);
    setError("");

    try {
      const data = await apiRequest("/requests/");
      setRequests(data.requests);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadRequests();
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

  async function handleCreateRequest(e) {
    e.preventDefault();
    setError("");
    setSuccess("");

    const quantity = Number(formData.quantity_requested);

    if (!Number.isInteger(quantity) || quantity <= 0) {
      setError("Please enter a valid positive whole number.");
      return;
    }

    setCreating(true);

    try {
      const data = await apiRequest("/requests/", {
        method: "POST",
        body: JSON.stringify({
          item_type: formData.item_type,
          quantity_requested: quantity,
          priority: formData.priority,
        }),
      });

      setSuccess(data.message);

      setFormData({
        item_type: "blanket",
        quantity_requested: "",
        priority: "medium",
      });

      await loadRequests();
    } catch (err) {
      setError(err.message);
    } finally {
      setCreating(false);
    }
  }

  function startEditing(request) {
    setError("");
    setSuccess("");
    setEditingId(request.request_id);

    setEditData({
      quantity_requested: String(request.quantity_requested),
      priority: request.priority,
    });
  }

  function cancelEditing() {
    setEditingId(null);
    setEditData({
      quantity_requested: "",
      priority: "medium",
    });
  }

  async function handleSaveEdit(requestId) {
    setError("");
    setSuccess("");

    const quantity = Number(editData.quantity_requested);

    if (!Number.isInteger(quantity) || quantity <= 0) {
      setError("Please enter a valid positive whole number.");
      return;
    }

    setSaving(true);

    try {
      const data = await apiRequest(`/requests/${requestId}`, {
        method: "PATCH",
        body: JSON.stringify({
          quantity_requested: quantity,
          priority: editData.priority,
        }),
      });

      setSuccess(data.message);
      setEditingId(null);
      await loadRequests();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function handleCancelRequest(requestId) {
    const confirmed = window.confirm(
      "Are you sure you want to cancel this request?"
    );

    if (!confirmed) return;

    setError("");
    setSuccess("");
    setCancellingId(requestId);

    try {
      const data = await apiRequest(`/requests/${requestId}`, {
        method: "DELETE",
      });

      setSuccess(data.message);
      await loadRequests();
    } catch (err) {
      setError(err.message);
    } finally {
      setCancellingId(null);
    }
  }

  function getProgress(request) {
    if (request.quantity_requested <= 0) return 0;

    return Math.min(
      100,
      Math.round(
        (request.quantity_fulfilled / request.quantity_requested) * 100
      )
    );
  }

  return (
    <div className="dashboard-container">
      <header className="dashboard-header">
        <div>
          <h1>Blanket Run</h1>
          <p>Shelter Dashboard</p>
        </div>

        <button onClick={handleLogout}>Logout</button>
      </header>

      <main className="dashboard-content">
        <section className="welcome-section">
          <div>
            <h2>Welcome, {user?.name || "Shelter"}!</h2>
            <p>Manage your donation requests and track fulfillment.</p>
          </div>

          <button onClick={loadRequests}>Refresh</button>
        </section>

        <section className="dashboard-section">
          <h2>Create Donation Request</h2>

          <form className="request-form" onSubmit={handleCreateRequest}>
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
              <label htmlFor="quantity_requested">Quantity Required</label>
              <input
                id="quantity_requested"
                type="number"
                name="quantity_requested"
                min="1"
                step="1"
                placeholder="Enter quantity"
                value={formData.quantity_requested}
                onChange={handleInputChange}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="priority">Priority</label>
              <select
                id="priority"
                name="priority"
                value={formData.priority}
                onChange={handleInputChange}
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
              </select>
            </div>

            <button type="submit" disabled={creating}>
              {creating ? "Creating..." : "Create Request"}
            </button>
          </form>
        </section>

        {success && <p className="success-message">{success}</p>}
        {error && <p className="error-message">{error}</p>}

        {loading && <p>Loading requests...</p>}

        {!loading && (
          <>
            <section className="stats-grid">
              <div className="stat-card">
                <h3>{requests.length}</h3>
                <p>Total Requests</p>
              </div>

              <div className="stat-card">
                <h3>
                  {requests.filter(
                    (r) =>
                      r.status === "open" ||
                      r.status === "partially_fulfilled"
                  ).length}
                </h3>
                <p>Active Requests</p>
              </div>

              <div className="stat-card">
                <h3>
                  {requests.filter((r) => r.status === "fulfilled").length}
                </h3>
                <p>Fulfilled Requests</p>
              </div>
            </section>

            <section className="dashboard-section">
              <h2>My Donation Requests</h2>

              {requests.length === 0 ? (
                <p>You haven't created any requests yet.</p>
              ) : (
                <div className="card-grid">
                  {requests.map((request) => {
                    const progress = getProgress(request);
                    const isEditing = editingId === request.request_id;

                    return (
                      <div className="data-card" key={request.request_id}>
                        <div className="card-heading">
                          <h3>{request.item_type}</h3>

                          <span className={`status ${request.status}`}>
                            {request.status.replace("_", " ")}
                          </span>
                        </div>

                        {isEditing ? (
                          <div className="edit-request-form">
                            <div className="form-group">
                              <label>Quantity Required</label>
                              <input
                                type="number"
                                min="1"
                                step="1"
                                value={editData.quantity_requested}
                                onChange={(e) =>
                                  setEditData((prev) => ({
                                    ...prev,
                                    quantity_requested: e.target.value,
                                  }))
                                }
                              />
                            </div>

                            <div className="form-group">
                              <label>Priority</label>
                              <select
                                value={editData.priority}
                                onChange={(e) =>
                                  setEditData((prev) => ({
                                    ...prev,
                                    priority: e.target.value,
                                  }))
                                }
                              >
                                <option value="low">Low</option>
                                <option value="medium">Medium</option>
                                <option value="high">High</option>
                              </select>
                            </div>

                            <div className="request-actions">
                              <button
                                onClick={() =>
                                  handleSaveEdit(request.request_id)
                                }
                                disabled={saving}
                              >
                                {saving ? "Saving..." : "Save Changes"}
                              </button>

                              <button
                                className="secondary-button"
                                onClick={cancelEditing}
                                disabled={saving}
                              >
                                Cancel Edit
                              </button>
                            </div>
                          </div>
                        ) : (
                          <>
                            <p>
                              <strong>Priority:</strong> {request.priority}
                            </p>

                            <p>
                              <strong>Requested:</strong>{" "}
                              {request.quantity_requested}
                            </p>

                            <p>
                              <strong>Fulfilled:</strong>{" "}
                              {request.quantity_fulfilled}
                            </p>

                            <div className="progress-info">
                              <span>Fulfillment progress</span>
                              <strong>{progress}%</strong>
                            </div>

                            <div className="progress-track">
                              <div
                                className="progress-fill"
                                style={{ width: `${progress}%` }}
                              />
                            </div>

                            <p className="remaining-quantity">
                              {Math.max(
                                0,
                                request.quantity_requested -
                                  request.quantity_fulfilled
                              )}{" "}
                              items remaining
                            </p>

                            {request.status === "open" && (
                              <div className="request-actions">
                                <button
                                  onClick={() => startEditing(request)}
                                  disabled={cancellingId !== null}
                                >
                                  Edit
                                </button>

                                <button
                                  className="danger-button"
                                  onClick={() =>
                                    handleCancelRequest(request.request_id)
                                  }
                                  disabled={cancellingId === request.request_id}
                                >
                                  {cancellingId === request.request_id
                                    ? "Cancelling..."
                                    : "Cancel Request"}
                                </button>
                              </div>
                            )}
                          </>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </section>
          </>
        )}
      </main>
    </div>
  );
}

export default ShelterDashboard;
