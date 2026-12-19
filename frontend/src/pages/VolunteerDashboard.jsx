
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiRequest } from "../services/api";



function VolunteerDashboard() {
  const navigate = useNavigate();

  const user = JSON.parse(localStorage.getItem("user") || "null");

  const [matches, setMatches] = useState([]);
  const [deliveries, setDeliveries] = useState([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [claimingMatch, setClaimingMatch] = useState(null);
  const [actionMessage, setActionMessage] = useState("");

  const [processingDelivery, setProcessingDelivery] = useState(null);

  async function loadDashboard() {
    setLoading(true);
    setError("");

    try {
      const [matchData, deliveryData] = await Promise.all([
        apiRequest("/matches/"),
        apiRequest("/deliveries/mine"),
      ]);

      setMatches(matchData.matches);
      setDeliveries(deliveryData.deliveries);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDashboard();
  }, []);



  async function handleClaim(match) {
    const matchKey = `${match.request_id}-${match.collection_point_id}`;

    setClaimingMatch(matchKey);
    setActionMessage("");
    setError("");

    try {
        const data = await apiRequest("/deliveries/claim", {
        method: "POST",
        body: JSON.stringify({
            request_id: match.request_id,
            collection_point_id: match.collection_point_id,
            quantity: match.suggested_quantity,
        }),
        });

        setActionMessage(data.message);
        await loadDashboard();

    } catch (err) {
        setError(err.message);
    } finally {
        setClaimingMatch(null);
    }
    }
  async function handlePickup(deliveryId) {
    setProcessingDelivery(deliveryId);
    setActionMessage("");
    setError("");

    try {
        const data = await apiRequest(
        `/deliveries/${deliveryId}/pickup`,
        {
            method: "PATCH",
        }
        );

        setActionMessage(data.message);
        await loadDashboard();

    } catch (err) {
        setError(err.message);
    } finally {
        setProcessingDelivery(null);
    }
    }
  async function handleComplete(deliveryId) {
    setProcessingDelivery(deliveryId);
    setActionMessage("");
    setError("");

    try {
        const data = await apiRequest(
        `/deliveries/${deliveryId}/complete`,
        {
            method: "PATCH",
        }
        );

        setActionMessage(data.message);
        await loadDashboard();

    } catch (err) {
        setError(err.message);
    } finally {
        setProcessingDelivery(null);
    }
    }

  async function handleCancel(deliveryId) {
    const confirmed = window.confirm(
        "Are you sure you want to cancel this delivery?"
    );

    if (!confirmed) return;

    setProcessingDelivery(deliveryId);
    setActionMessage("");
    setError("");

    try {
        const data = await apiRequest(
        `/deliveries/${deliveryId}/cancel`,
        {
            method: "PATCH",
        }
        );

        setActionMessage(data.message);
        await loadDashboard();

    } catch (err) {
        setError(err.message);
    } finally {
        setProcessingDelivery(null);
    }
    }
  function handleLogout() {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    navigate("/login");
  }

  const activeDeliveries = deliveries.filter(
    (delivery) =>
      delivery.status === "claimed" ||
      delivery.status === "picked_up"
  );

  function formatDate(date) {
    if (!date) return "—";

    return new Date(date).toLocaleString();
  }

  return (
    <div className="dashboard-container">

      <header className="dashboard-header">
        <div>
          <h1>Blanket Run</h1>
          <p>Volunteer Dashboard</p>
        </div>

        <button onClick={handleLogout}>Logout</button>
      </header>

      <main className="dashboard-content">

        <section className="welcome-section">
          <div>
            <h2>Welcome, {user?.name || "Volunteer"}!</h2>
            <p>Help connect donations with people who need them.</p>
          </div>

          <button onClick={loadDashboard}>Refresh</button>
        </section>
        {actionMessage && (
        <p className="success-message">{actionMessage}</p>
        )}

        {loading && <p>Loading dashboard...</p>}

        {error && <p className="error-message">{error}</p>}

        {!loading && !error && (
          <>
            <section className="stats-grid">

              <div className="stat-card">
                <h3>{matches.length}</h3>
                <p>Available Matches</p>
              </div>

              <div className="stat-card">
                <h3>{activeDeliveries.length}</h3>
                <p>Active Deliveries</p>
              </div>

              <div className="stat-card">
                <h3>
                  {deliveries.filter(
                    (d) => d.status === "delivered"
                  ).length}
                </h3>
                <p>Completed Deliveries</p>
              </div>

            </section>

            <section className="dashboard-section">
              <h2>Available Matches</h2>

              {matches.length === 0 ? (
                <p>No available matches at the moment.</p>
              ) : (
                <div className="card-grid">
                  {matches.map((match) => (
                    <div className="data-card" key={match.request_id + match.collection_point_id + match.item_type}>

                      <div className="card-heading">
                        <h3>{match.item_type}</h3>
                        <span className={`priority ${match.priority}`}>
                          {match.priority} priority
                        </span>
                      </div>

                      <p>
                        <strong>Collection Point:</strong>{" "}
                        {match.collection_point_name}
                      </p>

                      <p>
                        <strong>Address:</strong>{" "}
                        {match.collection_point_address}
                      </p>

                      <p>
                        <strong>Shelter:</strong>{" "}
                        {match.shelter_name}
                      </p>

                      <p>
                        <strong>Address:</strong>{" "}
                        {match.shelter_address}
                      </p>

                      <p>
                        <strong>Suggested Quantity:</strong>{" "}
                        {match.suggested_quantity}
                      </p>

                      <button
                        onClick={() => handleClaim(match)}
                        disabled={
                            claimingMatch === `${match.request_id}-${match.collection_point_id}`
                        }
                        >
                        {claimingMatch === `${match.request_id}-${match.collection_point_id}`
                            ? "Claiming..."
                            : `Claim ${match.suggested_quantity} ${match.item_type}(s)`}
                        </button>

                    </div>
                  ))}
                </div>
              )}
            </section>

            <section className="dashboard-section">
              <h2>My Deliveries</h2>

              {deliveries.length === 0 ? (
                <p>You haven't claimed any deliveries yet.</p>
              ) : (
                <div className="card-grid">
                  {deliveries.map((delivery) => (
                    <div className="data-card" key={delivery.delivery_id}>

                      <div className="card-heading">
                        <h3>{delivery.item_type}</h3>

                        <span className={`status ${delivery.status}`}>
                          {delivery.status.replace("_", " ")}
                        </span>
                      </div>

                      <p>
                        <strong>Quantity:</strong> {delivery.quantity}
                      </p>

                      <p>
                        <strong>Request ID:</strong>{" "}
                        {delivery.request_id}
                      </p>

                      <p>
                        <strong>Claimed on:</strong>{" "}
                        {formatDate(delivery.created_at)}
                      </p>

                      {delivery.picked_up_at && (
                        <p>
                          <strong>Picked up:</strong>{" "}
                          {formatDate(delivery.picked_up_at)}
                        </p>
                      )}

                      {delivery.delivered_at && (
                        <p>
                          <strong>Delivered:</strong>{" "}
                          {formatDate(delivery.delivered_at)}
                        </p>
                      )}

                      {delivery.cancelled_at && (
                        <p>
                          <strong>Cancelled:</strong>{" "}
                          {formatDate(delivery.cancelled_at)}
                        </p>
                      )}
                      {delivery.status === "claimed" && (
                        <button
                          onClick={() => handlePickup(delivery.delivery_id)}
                          disabled={processingDelivery === delivery.delivery_id}
                        >
                          {processingDelivery === delivery.delivery_id
                            ? "Processing..."
                            : "Mark as Picked Up"}
                        </button>
                      )}

                      {delivery.status === "picked_up" && (
                        <button
                          onClick={() => handleComplete(delivery.delivery_id)}
                          disabled={processingDelivery === delivery.delivery_id}
                        >
                          {processingDelivery === delivery.delivery_id
                            ? "Processing..."
                            : "Mark as Delivered"}
                        </button>
                      )}
                      {delivery.status === "claimed" && (
                        <button
                            onClick={() => handleCancel(delivery.delivery_id)}
                            disabled={processingDelivery === delivery.delivery_id}
                        >
                            {processingDelivery === delivery.delivery_id
                            ? "Processing..."
                            : "Cancel Delivery"}
                        </button>
                        )}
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

export default VolunteerDashboard;
