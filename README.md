# 🤝 NSS Volunteer Hours Logger

A clean, beginner-friendly Python & Streamlit web application built to help **National Service Scheme (NSS)** students track their volunteer activities, monitor progress toward the mandatory **120-hour** requirement, analyze activity distribution, export CSV reports, and generate an official PDF certificate upon eligibility.

---

## ✨ Key Features

- **🏠 Dashboard**: Displays completed hours, remaining hours (never negative), total activities, completion percentage progress bar, certificate eligibility status, and recent activities.
- **➕ Add Activity**: Validated form supporting all 8 NSS categories (*Community Service, Cleanliness Drive, Tree Plantation, Blood Donation Camp, Awareness Campaign, Health Camp, Disaster Relief, Other*) with automatic SQLite storage.
- **📋 Activity History**: Search by keyword, filter by date range and activity type, edit existing entries, and safely delete records with confirmation.
- **📊 Analytics**: Interactive Plotly pie and bar charts plus a breakdown table showing total hours by activity type—automatically updated on every add/edit/delete.
- **📥 Export Reports**: Preview and download all recorded activities as a CSV file (`Activity name`, `Date`, `Activity type`, `Volunteer hours`, `Description`) via Pandas.
- **🎓 Certificate PDF Generation**: Checks the 120-hour threshold ("Not Eligible" vs "Eligible for Certificate") and generates a styled landscape A4 PDF certificate via ReportLab with Student Name, College Name, Completed Hours, Eligibility Statement, Date of Issue, and signature lines for the **NSS Programme Officer** and **Principal**.
- **🧪 Optional Demo Data**: Load 8 realistic sample activities (95.0 hours total) from the sidebar whenever you want to demonstrate the app. Nothing is inserted automatically on startup.

---

## 🛠️ Tech Stack

- **Language:** Python 3.10+
- **Frontend:** Streamlit
- **Data Processing & CSV Export:** Pandas
- **Database:** SQLite (`sqlite3`)
- **Charts:** Plotly
- **PDF Generation:** ReportLab

---

## 📁 Project Structure

```text
NSS VOLUNTER HOURS LOGGER/
├── .streamlit/
│   └── config.toml          # Blue, white, and green Streamlit theme
├── tests/
│   └── test_core.py         # Unit tests for DB, validation, CSV, and PDF
├── app.py                   # Main Streamlit web application (6 pages)
├── activities.py            # Validation, tracking math, analytics, CSV, sample data
├── certificate.py           # ReportLab PDF certificate generator
├── database.py              # SQLite schema initialization and CRUD operations
├── requirements.txt         # Python package dependencies
└── README.md                # Setup and usage instructions
```

---

## 🚀 Installation & Running (Windows / VS Code / Antigravity)

### 1. Open the Project Folder
Open the project folder in VS Code or Antigravity, then open a new terminal (`PowerShell` or `Command Prompt`).

### 2. Install Required Packages
```powershell
python -m pip install -r requirements.txt
```

*(Optional: If you prefer a virtual environment, create and activate it first:)*
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 3. Run the Web Application
```powershell
streamlit run app.py
```

If `streamlit` is not recognized on your PATH or is blocked by a Windows policy, run:
```powershell
python -m streamlit run app.py
```

### 4. Open in Your Web Browser
Streamlit automatically opens the app in your default browser. If it does not open automatically, copy and open this URL in Chrome/Edge:
- **Local URL:** `http://localhost:8501`

---

## 🧪 Running Unit Tests

Verify database operations, validation, tracking calculations, CSV export, and PDF generation:

```powershell
python -m unittest discover -s tests -v
```

---

## 💡 Quick Hackathon Demo Walkthrough

1. Start the app with `streamlit run app.py`.
2. Open the sidebar expander **🧪 Demo / Sample Data** and click **Load Sample Activities** to load 8 activities totaling **95.0 hours** (`79.2%` progress).
3. Explore **🏠 Dashboard**, **📊 Analytics**, and **📋 Activity History** (try searching, filtering, or editing an activity).
4. Visit **➕ Add Activity** and log a **25.0-hour** event (e.g., *7-Day NSS Special Camp*) to cross **120.0 hours**.
5. Open **🎓 Certificate**, enter your **Student Full Name** and **College Name**, click **Generate NSS Certificate PDF**, and download your certificate!
6. Open **📥 Export Reports** to download your complete activity log as a `.csv` file.
