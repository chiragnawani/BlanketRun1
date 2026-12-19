# Blanket Run

**A volunteer coordination platform connecting donation collection points, shelters, and volunteers to distribute essential supplies to people in need.**

## About the Project

During cold weather, shelters often require essential supplies such as blankets and jackets. At the same time, collection points may have donated items available, but coordinating these resources and their delivery can be challenging.

**Blanket Run** is a full-stack web application designed to simplify this coordination process.

It connects collection points that manage donated inventory, shelters that submit supply requests, and volunteers who collect and deliver available items.

The system tracks inventory, matches available supplies with shelter requirements, and manages deliveries while maintaining accurate stock records.

## Features

### Authentication and Authorization
- Volunteer registration and login.
- JWT-based authentication.
- Role-based access control.
- Separate dashboards for volunteers, shelters, and collection points.

### Collection Point Management
- Add donated blankets and jackets.
- View available inventory.
- Track total donated, available, reserved, and delivered quantities.

### Shelter Management
- Create supply requests.
- Specify item type, quantity, and priority.
- Edit and cancel eligible requests.
- Track request fulfillment progress.

### Volunteer Management
- View available matches between shelter requests and collection point inventory.
- Claim available supplies for delivery.
- Track personal delivery history.
- Update delivery status to picked up or delivered.
- Cancel eligible claims before pickup.

### Inventory and Delivery Tracking
- Automatically reserve inventory when a volunteer claims supplies.
- Release reserved inventory when an eligible delivery is cancelled.
- Update inventory after successful delivery.
- Support partial and complete request fulfillment.
- Use MongoDB transactions to maintain consistency across related operations.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React.js |
| Build Tool | Vite |
| Routing | React Router |
| Styling | CSS |
| Backend | Python, Flask |
| Database | MongoDB Atlas |
| Database Driver | PyMongo |
| Authentication | Flask-JWT-Extended |
| Password Hashing | Werkzeug |
| API Communication | REST API |

## User Roles

### 1. Volunteer
- Register and log in.
- Browse available donation matches.
- Claim supplies from collection points.
- Collect and deliver supplies.
- Track delivery progress.

### 2. Collection Point
- Log in using an approved account.
- Add donated items.
- Monitor inventory levels.
- Track reserved and delivered quantities.

### 3. Shelter
- Log in using an approved account.
- Create and manage supply requests.
- Specify request priority.
- Monitor fulfillment progress.

Volunteer accounts support public self-registration. Shelter and collection point accounts are provisioned separately.

## How It Works

1. A collection point adds donated items to its inventory.
2. A shelter creates a request specifying the item type, required quantity, and priority.
3. The matching system identifies available inventory that can help fulfill the shelter's request.
4. A volunteer views the available matches and claims a suitable quantity.
5. The claimed quantity is reserved in the collection point's inventory.
6. The volunteer collects the supplies and updates the delivery status to picked up.
7. After delivering the supplies, the volunteer marks the delivery as completed.
8. The system updates the inventory and shelter request fulfillment records.

If a volunteer cancels an eligible claim before pickup, the reserved quantity is released back into available inventory.

The system also supports partial fulfillment, allowing a shelter request to be completed through multiple deliveries.

## Project Structure

```text
blanket-run/
│
├── backend/
│   ├── app.py
│   ├── auth.py
│   ├── profiles.py
│   ├── inventory.py
│   ├── shelter_requests.py
│   ├── matching.py
│   ├── deliveries.py
│   ├── requirements.txt
│   └── .env
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   │   └── ProtectedRoute.jsx
│   │   ├── pages/
│   │   │   ├── Login.jsx
│   │   │   ├── Register.jsx
│   │   │   ├── VolunteerDashboard.jsx
│   │   │   ├── ShelterDashboard.jsx
│   │   │   └── CollectionPointDashboard.jsx
│   │   ├── services/
│   │   │   └── api.js
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   └── package.json
│
└── README.md
```

## Getting Started

### Prerequisites

Make sure you have installed:

- Python 3
- Node.js and npm
- MongoDB Atlas account
- Git

### 1. Clone the Repository

```bash
git clone <repository-url>
cd blanket-run
```

### 2. Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate the environment.

**Windows:**

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file inside the backend directory:

```env
MONGODB_URI=your_mongodb_atlas_connection_string
DATABASE_NAME=blanket_run
JWT_SECRET_KEY=your_secret_key
```

Replace the placeholder values with your actual configuration.

Start the Flask server:

```bash
python app.py
```

The backend runs at:

`http://127.0.0.1:5000`

### 3. Frontend Setup

Open a new terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

The frontend runs at:

`http://localhost:5173`

### 4. Access the Application

Open `http://localhost:5173` in your browser.

Volunteers can register through the application. Shelter and collection point accounts must be created separately and associated with their respective organization profiles.

## Environment and Security Notes

- Never commit `.env` files or database credentials to GitHub.
- Keep JWT secrets private.
- Do not commit Python virtual environments or frontend `node_modules`.
- MongoDB Atlas must be accessible to the backend.
- The frontend and backend must both be running during local development.

## Future Enhancements

Potential improvements include:

- Location-based matching between shelters and collection points.
- Map integration and delivery route planning.
- Notifications for new requests and delivery updates.
- Cloud deployment.
- Further improvements to the user interface.

## Project Objective

Blanket Run is a practical full-stack development project focused on solving a real-world resource coordination problem while exploring frontend development, backend APIs, authentication, database management, and transaction-based operations.