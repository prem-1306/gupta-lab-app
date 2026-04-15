# Gupta Diagnostic Lab Management Application

A complete MVP Diagnostic Lab Management Web Application built with Python Flask, SQLite, and Bootstrap 5.

## Features
- **Admin Authentication:** Simple secure login.
- **Dashboard:** At-a-glance metrics focusing on patients, orders, and revenue with an activity feed.
- **Patient Management:** CRUD operations for lab patients.
- **Order Tracking:** Create test orders, assign to patients, change tracking statuses (Pending -> In Progress -> Completed).
- **Billing System:** Auto-calculating test costs, toggle paid/unpaid status easily.
- **Reporting:** Daily revenue tracking and test status summaries utilizing Chart.js.

## Local Setup Instructions

1. Ensure you have Python 3.8+ installed on your computer.
2. Open a terminal/command prompt and navigate to this folder.
3. (Optional but recommended) Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. Run the application:
   ```bash
   python app.py
   ```
6. The app will generate `lab.db` and insert initial mock data.
7. Open a web browser and go to `http://127.0.0.1:5000`
8. **Login Credentials:**
   - **Username:** admin
   - **Password:** admin123

## Render Deployment Instructions

This project is configured out-of-the-box for deployment on Render.

1. Push this folder to a GitHub repository.
2. Log in to Render.com and create a new **Web Service**.
3. Connect your GitHub repository.
4. Render will automatically detect it's a Python app. Use the following settings:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
5. Click **Create Web Service**. Wait for the deployment to finish!

*Note: Since SQLite stores data in a file (`lab.db`), on a free-tier ephemeral ephemeral host like Render, the database will be reset when the server restarts or deploys. For production persistence on Render, upgrade to Render Disks or configure an external Postgres Database.*
