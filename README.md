# FixMyCampus — Campus Fault Reporting & Department Routing Portal

A full-stack campus fault reporting web application built for **Introduction to Problem Solving (25ESCS01)** — 1st Year B.Tech CSE, **Faculty of Engineering and Technology (FET), JAIN (Deemed to be University)**.

- **Student:** Mithesh M P (`26BTRCF029`, Section A)
- **Faculty In-charge:** Dr. B. Narmada

## Architecture
- **Frontend:** Modern HTML5 + CSS3 + Vanilla JavaScript Single-Page Application (`static/index.html`, `static/styles.css`, `static/app.js`) communicating via REST JSON API with zero page reloads.
- **Backend:** Python 3 REST API + SQLite database (`app.py`) using only the Python standard library — **no `pip install` or `npm install` required**.

## Features
- **12 Connected University Departments** with automatic category & keyword routing and live target SLA preview.
- **Severity & Impact Checklist:** Visual radio cards (`Critical`, `High`, `Medium`, `Low`) + 12 campus impact checkboxes.
- **Drag-and-Drop Photo Evidence:** Supports PNG, JPG, WEBP, GIF (up to 5 MB) with instant preview and click-to-enlarge lightbox.
- **Live Tracking & 3-Step Progress Bar:** Search tickets by ID, location, or department (`Open` -> `In Progress` -> `Resolved`).
- **Department Action Dashboard:** Priority-sorted queue (`Open` & `Critical` first), inline status/remark updates, ticket deletion, and one-click CSV export.

## How to Run Locally
1. Ensure **Python 3.8+** is installed.
2. Extract `FixMyCampus.zip` and open a terminal inside the `FixMyCampus` folder.
3. Run:
   ```bash
   python app.py
   ```
   *(On macOS / Linux, run `python3 app.py`.)*
4. Open **`http://127.0.0.1:8000`** in your browser.
