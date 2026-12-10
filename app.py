"""
FixMyCampus — Campus Fault Reporting & Department Routing Portal — Full-Stack Web Application
Backend: Python 3 REST API (http.server + sqlite3, zero external dependencies)
Frontend: Modern HTML5 + CSS3 + Vanilla JavaScript SPA (served from /static)

Course: Introduction to Problem Solving (25ESCS01) — B.Tech CSE (Sem I)
Student: Mithesh M P (26BTRCF029, Section A) — FET, JAIN (Deemed to be University)

Run:
    python app.py        (Windows)
    python3 app.py       (Mac / Linux)
Open:
    http://127.0.0.1:8000
"""

import csv
from datetime import datetime
from email.parser import BytesParser
from email.policy import default as email_policy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import mimetypes
import os
import sqlite3
from urllib.parse import parse_qs, urlparse
import uuid

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
DB_PATH = os.path.join(BASE_DIR, "campus_faults.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8000"))
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB

ALLOWED_EXTS = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
}

# Category -> (Department Name, Dispatch Email, Target Response SLA)
DEPARTMENT_ROUTING = {
    "Water Leak / Pipe Joint": (
        "Estate & Plumbing (Water Plant)",
        "estate.plumbing@campus.edu",
        "4 hours",
    ),
    "Slippery Path / Civil & Roads": (
        "Civil Maintenance & Pathways",
        "civil.maintenance@campus.edu",
        "6 hours",
    ),
    "Electrical / Lighting & AC": (
        "Electrical & HVAC Maintenance",
        "electrical.maint@campus.edu",
        "4 hours",
    ),
    "IT / Wi-Fi & Lab Equipment": (
        "IT & Computing Labs",
        "it.support@campus.edu",
        "4 hours",
    ),
    "Housekeeping / Puddles & Waste": (
        "Housekeeping & Grounds",
        "housekeeping@campus.edu",
        "6 hours",
    ),
    "Safety / Missing Warning Signs": (
        "Campus Safety & Security",
        "campus.security@campus.edu",
        "1 hour",
    ),
    "Hostel & Mess Facilities": (
        "Hostel & Mess Administration",
        "hostel.office@campus.edu",
        "6 hours",
    ),
    "Classroom / Furniture & AV": (
        "Academic Infrastructure & Facilities",
        "acad.infra@campus.edu",
        "8 hours",
    ),
    "Library & Study Spaces": (
        "Central Library Operations",
        "library.help@campus.edu",
        "12 hours",
    ),
    "Medical / First-Aid & Health": (
        "Campus Health & Medical Centre",
        "health.centre@campus.edu",
        "30 mins",
    ),
    "Transport / Campus Shuttle": (
        "Campus Transport & Parking",
        "transport@campus.edu",
        "4 hours",
    ),
    "Canteen / Food Quality & Hygiene": (
        "Food & Canteen Committee",
        "canteen.committee@campus.edu",
        "6 hours",
    ),
}

KEYWORD_RULES = [
    (["pipe", "leak", "water", "tap", "filtration", "valve", "plumb"], "Water Leak / Pipe Joint"),
    (["slip", "path", "crack", "pothole", "wall", "drain", "mud", "road"], "Slippery Path / Civil & Roads"),
    (["light", "fan", "wire", "power", "socket", "ac", "switch", "shock"], "Electrical / Lighting & AC"),
    (["pc", "printer", "wifi", "projector", "lab", "network", "computer"], "IT / Wi-Fi & Lab Equipment"),
    (["insect", "mosquito", "garbage", "clean", "puddle", "smell", "dustbin"], "Housekeeping / Puddles & Waste"),
    (["sign", "barricade", "danger", "gate", "security", "fire", "hazard"], "Safety / Missing Warning Signs"),
    (["hostel", "room", "mess", "warden", "laundry", "bed"], "Hostel & Mess Facilities"),
    (["bench", "desk", "chair", "board", "classroom", "mic", "speaker"], "Classroom / Furniture & AV"),
    (["library", "book", "reading", "study"], "Library & Study Spaces"),
    (["medical", "first aid", "doctor", "injury", "sick", "ambulance"], "Medical / First-Aid & Health"),
    (["bus", "shuttle", "parking", "bike", "car", "transport"], "Transport / Campus Shuttle"),
    (["canteen", "food", "hygiene", "cafeteria", "meal"], "Canteen / Food Quality & Hygiene"),
]


def route_to_department(category: str, description: str):
    if category in DEPARTMENT_ROUTING:
        dept, email, sla = DEPARTMENT_ROUTING[category]
        return category, dept, email, sla

    text = (description or "").lower()
    for keywords, matched_cat in KEYWORD_RULES:
        if any(k in text for k in keywords):
            dept, email, sla = DEPARTMENT_ROUTING[matched_cat]
            return matched_cat, dept, email, sla

    return (
        "General Maintenance",
        "Estate Office (General Desk)",
        "estate.office@campus.edu",
        "24 hours",
    )


def init_db():
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id TEXT UNIQUE NOT NULL,
            reporter_name TEXT NOT NULL,
            reporter_role TEXT NOT NULL,
            contact TEXT NOT NULL,
            location TEXT NOT NULL,
            category TEXT NOT NULL,
            department TEXT NOT NULL,
            dept_email TEXT NOT NULL,
            sla TEXT NOT NULL,
            severity TEXT NOT NULL,
            impact_tags TEXT DEFAULT '',
            description TEXT NOT NULL,
            image_file TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Open',
            dept_remarks TEXT DEFAULT 'Dispatched to department queue.',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )

    cur.execute("SELECT COUNT(*) FROM complaints")
    if cur.fetchone()[0] == 0:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        dept, email, sla = DEPARTMENT_ROUTING["Water Leak / Pipe Joint"]
        cur.execute(
            """
            INSERT INTO complaints (
                ticket_id, reporter_name, reporter_role, contact, location,
                category, department, dept_email, sla, severity, impact_tags,
                description, image_file, status, dept_remarks, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?, ?, ?)
            """,
            (
                "CMP-1001",
                "RAJ (26BTRCFXXX)",
                "Student",
                "26BTRCFXXX@campus.edu",
                "Path beside Filtration Bay (towards FET Block)",
                "Water Leak / Pipe Joint",
                dept,
                email,
                sla,
                "High",
                "Slip / injury hazard, Water wastage / flooding, Ongoing > 1 day",
                "Steady water stream leaking from pipe joint beside filtration bay across morning path (8:00-9:00 am). Wet shoes and slip hazard observed.",
                "Open",
                "Auto-pushed to Estate & Plumbing (Water Plant). Inspection pending.",
                now,
                now,
            ),
        )
    conn.commit()
    conn.close()


def row_to_dict(row):
    return {
        "ticket_id": row["ticket_id"],
        "reporter_name": row["reporter_name"],
        "reporter_role": row["reporter_role"],
        "contact": row["contact"],
        "location": row["location"],
        "category": row["category"],
        "department": row["department"],
        "dept_email": row["dept_email"],
        "sla": row["sla"],
        "severity": row["severity"],
        "impact_tags": [t.strip() for t in (row["impact_tags"] or "").split(",") if t.strip()],
        "description": row["description"],
        "image_url": f"/uploads/{row['image_file']}" if row["image_file"] else "",
        "status": row["status"],
        "dept_remarks": row["dept_remarks"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def fetch_complaints(department="", status="", severity="", q=""):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    query = "SELECT * FROM complaints WHERE 1=1"
    params = []
    if department and department != "All":
        query += " AND department = ?"
        params.append(department)
    if status and status != "All":
        query += " AND status = ?"
        params.append(status)
    if severity and severity != "All":
        query += " AND severity = ?"
        params.append(severity)
    if q:
        like = f"%{q.strip()}%"
        query += " AND (ticket_id LIKE ? OR location LIKE ? OR description LIKE ? OR department LIKE ?)"
        params.extend([like, like, like, like])

    query += """
        ORDER BY
            CASE status WHEN 'Open' THEN 1 WHEN 'In Progress' THEN 2 ELSE 3 END,
            CASE severity WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END,
            id DESC
    """
    cur.execute(query, params)
    rows = [row_to_dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_stats():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM complaints")
    total = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM complaints WHERE status = 'Open'")
    open_c = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM complaints WHERE severity = 'Critical' AND status != 'Resolved'")
    crit_c = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM complaints WHERE status = 'In Progress'")
    prog_c = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM complaints WHERE status = 'Resolved'")
    res_c = cur.fetchone()[0]
    conn.close()
    return {
        "total": total,
        "critical": crit_c,
        "open": open_c,
        "in_progress": prog_c,
        "resolved": res_c,
    }


def create_complaint(name, role, contact, location, category, severity, impact_tags, description, image_file):
    final_cat, dept, email, sla = route_to_department(category, description)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT COALESCE(MAX(id), 0) + 1001 FROM complaints")
    next_num = cur.fetchone()[0]
    ticket_id = f"CMP-{next_num}"
    remarks = f"Auto-pushed to {dept} ({email}). Target SLA: {sla}."

    cur.execute(
        """
        INSERT INTO complaints (
            ticket_id, reporter_name, reporter_role, contact, location,
            category, department, dept_email, sla, severity, impact_tags,
            description, image_file, status, dept_remarks, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Open', ?, ?, ?)
        """,
        (
            ticket_id,
            name.strip() or "Anonymous",
            role.strip() or "Student",
            contact.strip() or "Not provided",
            location.strip(),
            final_cat,
            dept,
            email,
            sla,
            severity,
            ", ".join(impact_tags),
            description.strip(),
            image_file,
            remarks,
            now,
            now,
        ),
    )
    conn.commit()
    cur.execute("SELECT * FROM complaints WHERE ticket_id = ?", (ticket_id,))
    created = row_to_dict(cur.fetchone())
    conn.close()
    return created


def update_complaint(ticket_id, new_status, remarks):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE complaints
        SET status = ?, dept_remarks = ?, updated_at = ?
        WHERE ticket_id = ?
        """,
        (new_status, remarks.strip() or f"Status updated to {new_status}.", now, ticket_id),
    )
    conn.commit()
    cur.execute("SELECT * FROM complaints WHERE ticket_id = ?", (ticket_id,))
    row = cur.fetchone()
    conn.close()
    return row_to_dict(row) if row else None


def delete_complaint(ticket_id):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT image_file FROM complaints WHERE ticket_id = ?", (ticket_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return False
    if row[0]:
        img_path = os.path.join(UPLOAD_DIR, os.path.basename(row[0]))
        if os.path.isfile(img_path):
            try:
                os.remove(img_path)
            except OSError:
                pass
    cur.execute("DELETE FROM complaints WHERE ticket_id = ?", (ticket_id,))
    conn.commit()
    conn.close()
    return True


def parse_multipart_form(content_type, raw_bytes):
    header = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("utf-8")
    msg = BytesParser(policy=email_policy).parsebytes(header + raw_bytes)
    fields, files = {}, {}
    if not msg.is_multipart():
        return fields, files
    for part in msg.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if not name:
            continue
        filename = part.get_filename()
        payload = part.get_payload(decode=True) or b""
        if filename is not None:
            files[name] = (filename, payload)
        else:
            fields.setdefault(name, []).append(payload.decode("utf-8", errors="replace"))
    return fields, files


def save_uploaded_image(filename, payload):
    if not filename or not payload:
        return ""
    if len(payload) > MAX_IMAGE_BYTES:
        raise ValueError("Image exceeds 5 MB limit.")
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTS:
        raise ValueError("Unsupported image format. Use PNG, JPG, WEBP, or GIF.")
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    safe_name = f"img_{uuid.uuid4().hex[:10]}{ext}"
    with open(os.path.join(UPLOAD_DIR, safe_name), "wb") as f:
        f.write(payload)
    return safe_name


class PortalHandler(BaseHTTPRequestHandler):
    def send_json(self, obj, code=200):
        data = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_file(self, filepath, content_type=None):
        if not os.path.isfile(filepath):
            self.send_json({"error": "Not found"}, 404)
            return
        ctype = content_type or mimetypes.guess_type(filepath)[0] or "application/octet-stream"
        with open(filepath, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/" or path == "/index.html":
            self.send_file(os.path.join(STATIC_DIR, "index.html"), "text/html; charset=utf-8")
        elif path.startswith("/static/"):
            rel = os.path.basename(path[len("/static/"):])
            self.send_file(os.path.join(STATIC_DIR, rel))
        elif path.startswith("/uploads/"):
            rel = os.path.basename(path[len("/uploads/"):])
            ext = os.path.splitext(rel)[1].lower()
            if ext not in ALLOWED_EXTS:
                self.send_json({"error": "Invalid file"}, 404)
                return
            self.send_file(os.path.join(UPLOAD_DIR, rel), ALLOWED_EXTS[ext])
        elif path == "/api/meta":
            self.send_json({
                "routing": DEPARTMENT_ROUTING,
                "keywords": KEYWORD_RULES,
                "stats": get_stats(),
            })
        elif path == "/api/complaints":
            dept = qs.get("dept", ["All"])[0]
            status = qs.get("status", ["All"])[0]
            sev = qs.get("severity", ["All"])[0]
            q = qs.get("q", [""])[0]
            self.send_json({
                "stats": get_stats(),
                "complaints": fetch_complaints(dept, status, sev, q),
            })
        elif path == "/api/export.csv":
            dept = qs.get("dept", ["All"])[0]
            status = qs.get("status", ["All"])[0]
            sev = qs.get("severity", ["All"])[0]
            rows = fetch_complaints(dept, status, sev)
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow([
                "Ticket ID", "Created At", "Reporter", "Role", "Contact", "Location",
                "Category", "Department", "Severity", "Impact Tags", "Description",
                "Status", "Department Remarks", "Updated At",
            ])
            for r in rows:
                w.writerow([
                    r["ticket_id"], r["created_at"], r["reporter_name"], r["reporter_role"],
                    r["contact"], r["location"], r["category"], r["department"],
                    r["severity"], "; ".join(r["impact_tags"]), r["description"],
                    r["status"], r["dept_remarks"], r["updated_at"],
                ])
            data = buf.getvalue().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="campus_complaints.csv"')
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_json({"error": "Not found"}, 404)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/complaints":
            self.send_json({"error": "Not found"}, 404)
            return

        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        ctype = self.headers.get("Content-Type", "")

        if "multipart/form-data" in ctype:
            fields, files = parse_multipart_form(ctype, raw)
        elif "application/json" in ctype:
            data = json.loads(raw.decode("utf-8"))
            fields = {k: (v if isinstance(v, list) else [str(v)]) for k, v in data.items()}
            files = {}
        else:
            fields = parse_qs(raw.decode("utf-8"))
            files = {}

        name = fields.get("reporter_name", [""])[0]
        role = fields.get("reporter_role", ["Student"])[0]
        contact = fields.get("contact", [""])[0]
        location = fields.get("location", [""])[0]
        category = fields.get("category", ["Other / Auto-Detect"])[0]
        severity = fields.get("severity", ["Medium"])[0]
        impact_tags = fields.get("impact_tags", [])
        description = fields.get("description", [""])[0]

        if not location.strip() or not description.strip():
            self.send_json({"error": "Location and description are required."}, 400)
            return

        image_file = ""
        if "photo" in files:
            fname, fbytes = files["photo"]
            if fname and fbytes:
                try:
                    image_file = save_uploaded_image(fname, fbytes)
                except ValueError as err:
                    self.send_json({"error": str(err)}, 400)
                    return

        created = create_complaint(
            name, role, contact, location, category, severity, impact_tags, description, image_file
        )
        self.send_json({"complaint": created, "stats": get_stats()}, 201)

    def do_PATCH(self):
        parsed = urlparse(self.path)
        if not parsed.path.startswith("/api/complaints/"):
            self.send_json({"error": "Not found"}, 404)
            return
        ticket_id = parsed.path[len("/api/complaints/"):].strip("/")
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
        updated = update_complaint(
            ticket_id,
            body.get("status", "Open"),
            body.get("dept_remarks", ""),
        )
        if not updated:
            self.send_json({"error": "Ticket not found"}, 404)
            return
        self.send_json({"complaint": updated, "stats": get_stats()})

    def do_DELETE(self):
        parsed = urlparse(self.path)
        if not parsed.path.startswith("/api/complaints/"):
            self.send_json({"error": "Not found"}, 404)
            return
        ticket_id = parsed.path[len("/api/complaints/"):].strip("/")
        if not delete_complaint(ticket_id):
            self.send_json({"error": "Ticket not found"}, 404)
            return
        self.send_json({"deleted": ticket_id, "stats": get_stats()})


def main():
    init_db()
    server = ThreadingHTTPServer((HOST, PORT), PortalHandler)
    print(f"FixMyCampus running at http://127.0.0.1:{PORT} (bound to {HOST}:{PORT})")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        server.server_close()


if __name__ == "__main__":
    main()
