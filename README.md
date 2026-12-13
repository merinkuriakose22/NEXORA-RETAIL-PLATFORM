# NEXORA – Agentic AI-Based Smart Retail Management System

NEXORA is an Agentic AI-powered smart retail management platform designed to improve retail operations through intelligent automation, specialized AI agents, inventory management, order processing, curbside pickup, product exchanges, package verification and shipment management.

The platform includes a Customer Application, Worker Application and a Supervisor Agent that coordinates four specialized agents to manage retail workflows.

## 1. Project Overview

NEXORA aims to reduce manual retail operations, improve inventory visibility, streamline order fulfilment and provide a better customer experience.

### Main Features

- Customer registration and username/password login.
- Worker and Supervisor authentication.
- Product catalogue and inventory management.
- Order creation and tracking.
- Automated inventory reservation workflows.
- Curbside pickup management.
- Product exchange management.
- Package-photo upload and customer approval/rejection.
- Shipment and supplier management.
- Multi-agent task coordination.
- Human-in-the-loop approval for sensitive operations.
- Retail analytics and reporting.

## 2. System Architecture

NEXORA uses a modular architecture consisting of:

- **Frontend:** React Native and Expo.
- **Backend:** Python and FastAPI.
- **AI Orchestration:** LangGraph.
- **Primary Transaction Database:** SQLite with SQLAlchemy.
- **Document Database Integration:** MongoDB.
- **Session Management:** Redis.
- **Communication:** REST APIs.

### Database Responsibilities

- **SQLite:** Stores core retail transaction data, including customers, orders, inventory, pickups and exchanges.
- **MongoDB:** Provides optional document-oriented data storage integration for suitable non-relational data and future extensions.
- **Redis:** Stores temporary authentication sessions and supports session management.

The SQL database remains the primary source of truth for retail transactions.

## 3. Multi-Agent System

NEXORA consists of one Supervisor Agent and four specialized agents.

### Supervisor Agent

- Receives and analyses user requests.
- Identifies the appropriate retail workflow.
- Assigns tasks to specialized agents.
- Coordinates agent execution.
- Evaluates results and handles workflow exceptions.

### Inventory Agent

- Checks product availability.
- Manages stock reservation workflows.
- Monitors inventory levels.
- Supports inventory updates.

### Pickup Agent

- Manages customer pickup requests.
- Registers customer arrival.
- Supports worker verification.
- Updates pickup status and handover records.

### Exchange Agent

- Processes product exchange requests.
- Checks replacement product availability.
- Supports product inspection.
- Manages exchange approval and completion.

### Shipment Agent

- Coordinates order packing.
- Supports shipment verification.
- Manages dispatch and delivery status.
- Tracks shipment progress.

## 4. Customer Application

The Customer Application provides:

- Customer registration and login.
- Product browsing.
- Order placement.
- Order status tracking.
- Curbside pickup requests.
- Product exchange requests.
- Package photograph review.
- Package approval or rejection.

## 5. Worker Application

The Worker Application supports:

- Worker login.
- Inventory operations.
- Customer pickup management.
- Barcode and order verification.
- Exchange inspection.
- Package photograph upload.
- Shipment preparation and verification.
- Fulfilment status updates.

## 6. Package Photo Verification

NEXORA supports a package-photo verification workflow:

1. The worker selects the relevant customer order.
2. The worker captures or uploads a package photograph.
3. The photograph is associated with the correct order.
4. The customer receives the photograph for review.
5. The customer approves or rejects the package.
6. The decision is stored against the order.
7. The workflow proceeds according to the approval result.

Customer approval must be recorded by the customer account, not by the worker.

## 7. Authentication and Security

NEXORA uses username and password authentication.

- Customers can register their own accounts.
- Workers and Supervisors use authorized staff account creation.
- Passwords are securely hashed.
- Authenticated API requests use session tokens.
- Backend role-based access control protects restricted operations.
- Redis supports temporary session storage.

**Authentication does not use OTP.** Customer, Worker and Supervisor access is based on username and password.

## 8. Human-in-the-Loop Approval

NEXORA supports human approval for sensitive retail operations.

Examples include:

- Final inventory adjustments.
- Customer package approval or rejection.
- Exchange approval.
- Shipment dispatch approval.
- Final fulfilment confirmation.

This approach combines automated agent workflows with human oversight.

## 9. Technology Stack

| Technology | Purpose |
|---|---|
| React Native | Mobile application development |
| Expo | Frontend development and web execution |
| Python | Backend programming |
| FastAPI | REST API framework |
| LangGraph | Agent orchestration |
| SQLite | Core retail transaction database |
| SQLAlchemy | Database ORM |
| MongoDB | Optional document database integration |
| Redis | Session management |
| REST API | Frontend/backend communication |

## 10. Installation and Setup

### Requirements

- Python 3.11 or compatible version.
- Node.js and npm.
- Git.
- VS Code.
- Redis for session management.
- MongoDB if the optional MongoDB integration is enabled.

### Clone the Repository

```powershell
git clone https://github.com/merinkuriakose22/NEXORA-RETAIL-PLATFORM.git
cd NEXORA-RETAIL-PLATFORM
```

### Backend Setup

Create and activate a virtual environment:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Configure your environment variables using the supplied environment template, if available.

Start Redis and configure the Redis connection.

Configure MongoDB connection settings if you intend to use the optional MongoDB integration.

Start the backend from the project root:

```powershell
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Backend URL:

http://127.0.0.1:8000

API documentation:

http://127.0.0.1:8000/docs

Health check:

http://127.0.0.1:8000/health

### Frontend Setup

Open a second terminal:

```powershell
cd frontend
npm.cmd install
npm.cmd run web
```

Frontend URL:

http://localhost:8081

Keep both frontend and backend terminals running.

## 11. Main API Workflows

The backend provides API workflows for:

- Customer authentication and registration.
- Staff account creation and login.
- Product and inventory management.
- Order processing.
- Stock reservations.
- Curbside pickup.
- Customer pickup confirmation.
- Exchange processing.
- Supplier management.
- Shipment processing.
- Agent communication.

Authentication endpoints include:

- `POST /api/auth/register`
- `POST /api/auth/staff/create-account`
- `POST /api/auth/login`
- `GET /api/auth/me`
- `POST /api/auth/logout`

Refer to the FastAPI Swagger documentation at `/docs` for the available API endpoints and request formats.

## 12. Testing

Run backend tests from the project root:

```powershell
python -m pytest -q
```

Check Python syntax:

```powershell
python -m compileall backend
```

Check frontend TypeScript:

```powershell
cd frontend
npm.cmd exec -- tsc --noEmit
```

## 13. Advantages

- Reduces repetitive manual retail operations.
- Improves inventory visibility.
- Coordinates multiple retail workflows.
- Improves customer experience.
- Supports automated task execution.
- Provides human oversight for sensitive operations.
- Uses modular architecture for future expansion.

## 14. Future Enhancements

- AI-powered product recognition.
- Predictive inventory management.
- Advanced demand forecasting.
- Intelligent supplier recommendations.
- Automated shipment planning.
- Advanced retail analytics.
- Expanded document storage and analytics using MongoDB.

## 15. Project Status

NEXORA is a development-stage Agentic AI retail management platform.

Production deployment requires appropriate testing, security hardening, database configuration, monitoring, backups and validation of all external integrations.

---

**NEXORA – Intelligent Retail Operations Through Agentic AI.**
