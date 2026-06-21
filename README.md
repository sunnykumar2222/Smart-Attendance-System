# 🎓 Smart College Attendance System

A face-recognition based attendance system built for colleges. The system automatically marks student attendance using live webcam face detection, stores records in a database, and sends SMS alerts to parents if a student is absent.

> Built by **Sunny Kumar** as a personal/academic project.

---

## ✨ Features

- 🧑‍💼 **Admin Dashboard** (Flask) — Login system for faculty/admin
- 📝 **Student Registration** — Add new students with name, roll number, class, and parent's phone number
- 📷 **Face Recognition Attendance** (Streamlit + OpenCV) — Detects student face via webcam and marks attendance automatically
- 📊 **Live Attendance Stats** — See total students and how many are present today
- 📱 **SMS Alerts via Twilio** — Automatically notifies parents if their child is marked absent
- 🗄️ **SQLite Database** — Stores all student and attendance records

---

## 🏗️ Tech Stack

| Layer | Technology |
|---|---|
| Backend (Web Dashboard) | Flask, Flask-SQLAlchemy, Flask-Login |
| Face Recognition App | Streamlit, OpenCV, face_recognition (dlib) |
| Database | SQLite |
| SMS Notifications | Twilio API |
| Frontend | HTML, CSS (Jinja2 templates) |

---

## 📁 Project Structure
```

CollegeAttendanceSystem/

├── app.py                  # Streamlit app - face recognition & attendance marking

├── run.py                  # Flask app entry point

├── requirements_flask.txt  # Python dependencies

├── flask_app/

│   ├── __init__.py         # App factory, Twilio + scheduler setup

│   ├── config.py            # Configuration settings

│   ├── models.py             # Database models (User, Student, Attendance)

│   ├── routes.py              # Web routes & API endpoints

│   ├── templates/              # HTML pages (login, dashboard, register)

│   └── static/css/              # Stylesheet

└── dataset/                       # Student face images (not included - see Privacy note)
```

---

## ⚙️ How It Works

1. Admin logs into the Flask dashboard and registers a new student (name, roll number, phone, class).
2. The student's photo is uploaded via the Streamlit app and a face encoding is generated using the `face_recognition` library.
3. When attendance is taken, the webcam captures faces in real-time, compares them against stored encodings, and automatically marks attendance through a Flask API.
4. A background scheduler checks daily attendance and sends an SMS (via Twilio) to parents of absent students.

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10 or 3.11
- A webcam
- Visual Studio Build Tools (Windows only, required for `face_recognition`/`dlib`)

### Installation

```bash
# Clone the repo
git clone https://github.com/sunnykumar2222/smart-attendance-system.git
cd smart-attendance-system

# Install dependencies
pip install -r requirements_flask.txt
```

### Setup

1. Create a `.env` file in the root folder (use `.env.example` as a template) and add your own Twilio credentials.
2. Initialize the database:

```bash
$env:FLASK_APP="run.py"
flask create-db
flask create-admin admin yourpassword
```

### Running the App (Needs 2 Terminals)

**Terminal 1 — Flask Dashboard:**

```powershell
$env:FLASK_APP="run.py"
flask run
```
Visit: `http://127.0.0.1:5000`

**Terminal 2 — Streamlit Face Recognition App:**

```bash
streamlit run app.py
```
Visit: `http://localhost:8501`

---

## 🔒 Note on Privacy

This repository does **not** include the `.env` file, the SQLite database, or any student photos/face data, to protect the privacy of real students and to keep credentials secure. Use your own test data to try the project.

---

## 📌 Future Improvements

- [ ] Move to a cloud database (PostgreSQL) for production use
- [ ] Add face anti-spoofing (to prevent photo-based attendance fraud)
- [ ] Mobile-friendly dashboard
- [ ] Export attendance as Excel/PDF reports

---

## 👤 Author

**Sunny Kumar**
- GitHub: [@sunnykumar2222](https://github.com/sunnykumar2222)
- LinkedIn: [Sunny Kumar](https://www.linkedin.com/in/sunnykumarai)
- E-mail: aisunnykumar1@gmail.com

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.