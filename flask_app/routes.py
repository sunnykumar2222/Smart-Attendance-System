import os
import cv2
import face_recognition
import pickle
import threading
from datetime import datetime
import pytz
from sqlalchemy import func
import numpy as np # Needed for converting numpy arrays from encodings

from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, current_app
from flask_login import login_user, logout_user, login_required, current_user

from . import db, login_manager, twilio_client, check_and_send_daily_sms, send_absence_notification_wrapper, sms_sent_for_today
from .models import User, Student, Attendance
from .config import Config # Import Config to access paths and other settings

# Define the Blueprint
main = Blueprint('main', __name__)

# --- Helper for Face Encoding (Part 2 logic) ---
def encode_faces_background_task():
    with current_app.app_context():
        try:
            dataset_path = Config.DATASET_DIR
            encoding_file = Config.FACE_ENCODINGS_FILE

            known_face_encodings = []
            known_student_ids = []

            if not os.path.exists(dataset_path):
                print(f"Dataset path not found: {dataset_path}")
                return False

            # FIX: Images are saved as files directly in dataset/ (e.g. dataset/101.jpg)
            # NOT inside subfolders. So we loop over files, not folders.
            for filename in os.listdir(dataset_path):
                if not filename.lower().endswith(('.jpg', '.jpeg', '.png')):
                    continue  # Skip non-image files

                # The filename (without extension) is the student ID
                student_id_str = os.path.splitext(filename)[0]

                # Check if student exists in DB
                student_db = Student.query.filter_by(student_id_str=student_id_str).first()
                if not student_db:
                    print(f"Warning: Student ID '{student_id_str}' not in database. Skipping.")
                    continue

                img_path = os.path.join(dataset_path, filename)

                try:
                    img = face_recognition.load_image_file(img_path)
                    encoding = face_recognition.face_encodings(img)

                    if encoding:
                        known_face_encodings.append(encoding[0])
                        known_student_ids.append(student_id_str)
                        print(f"Encoded face for student: {student_id_str}")
                    else:
                        print(f"No face found in image: {img_path}")
                except Exception as e:
                    print(f"Error processing image {img_path}: {e}")

            encodings_data = {
                "known_face_encodings": known_face_encodings,
                "known_student_ids": known_student_ids
            }

            with open(encoding_file, "wb") as f:
                pickle.dump(encodings_data, f)

            print(f"Encoding done! {len(known_face_encodings)} faces saved.")
            flash(f"Face encoding completed! {len(known_face_encodings)} faces encoded.", 'success')
            return True

        except Exception as e:
            print(f"Error during face encoding: {e}")
            flash(f"Error during face encoding: {e}", 'danger')
            return False

# --- Admin Routes (Web Pages) ---
@main.route('/')
@main.route('/dashboard')
@login_required
def index():
    total_students = Student.query.count()
    today_attendance_count = Attendance.query.filter(
        func.date(Attendance.timestamp) == datetime.now(pytz.timezone(current_app.config['TIMEZONE'])).date()
    ).count()
    return render_template('index.html', total_students=total_students, today_attendance_count=today_attendance_count)

@main.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            flash('Logged in successfully!', 'success')
            return redirect(url_for('main.index'))
        else:
            flash('Invalid username or password', 'danger')
    return render_template('login.html')

@main.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.login'))

@main.route('/register_student', methods=['GET', 'POST'])
@login_required
def register_student():
    if request.method == 'POST':
        name = request.form['name']
        student_id_str = request.form['student_id']
        parent_phone = request.form['parent_phone']
        s_class = request.form['s_class']
        email = request.form['email']

        if Student.query.filter_by(student_id_str=student_id_str).first():
            flash('Student with this ID already exists!', 'danger')
            return render_template('register_student.html')

        new_student = Student(name=name, student_id_str=student_id_str,
                              parent_phone=parent_phone, s_class=s_class, email=email)
        db.session.add(new_student)
        db.session.commit()
        flash('Student registered successfully! Now register their face in the Streamlit app.', 'success')

        # No longer creating subfolders here; Streamlit app saves images directly in dataset folder
        # for simplicity with face_encodings.pkl structure.
        
        return redirect(url_for('main.register_student'))
    return render_template('register_student.html')

# --- API Endpoints for Streamlit ---

# This endpoint is accessed by Streamlit for attendance marking
@main.route('/api/mark_attendance', methods=['POST'])
def api_mark_attendance():
    data = request.json
    student_id_str = data.get('student_id')
    timestamp_str = data.get('timestamp')

    if not student_id_str or not timestamp_str:
        return jsonify({'error': 'Missing student_id or timestamp'}), 400

    student = Student.query.filter_by(student_id_str=student_id_str).first()
    if not student:
        return jsonify({'error': 'Student not found in database.'}), 404

    try:
        # Convert timestamp string to datetime object with timezone info
        kolkata_tz = pytz.timezone(current_app.config['TIMEZONE'])
        attendance_time = datetime.fromisoformat(timestamp_str).astimezone(kolkata_tz)
        today = attendance_time.date() # Use the date from the provided timestamp
    except ValueError as e:
        return jsonify({'error': f'Invalid timestamp format: {e}'}), 400

    already_marked = Attendance.query.filter(
        Attendance.student_id == student.id,
        func.date(Attendance.timestamp) == today,
        Attendance.status == 'Present'
    ).first()

    if already_marked:
        return jsonify({'message': 'Attendance already marked for this student today.'}), 200

    attendance_record = Attendance(student_id=student.id, timestamp=attendance_time)
    db.session.add(attendance_record)
    db.session.commit()

    return jsonify({'message': 'Attendance marked successfully', 'student_id': student_id_str}), 200 # Changed to 200 for success


# This endpoint is accessed by Streamlit for getting student details by ID
@main.route('/api/student/<string:student_id>', methods=['GET'])
def api_get_student_details(student_id):
    student = Student.query.filter_by(student_id_str=student_id).first()
    if student:
        return jsonify({
            "student": {
                "id": student.id,
                "name": student.name,
                "student_id": student.student_id_str, # Renamed to match Streamlit's usage
                "parent_phone": student.parent_phone,
                "s_class": student.s_class,
                "email": student.email
            }
        }), 200
    return jsonify({"error": "Student not found"}), 404


@main.route("/api/status", methods=["GET"])
def api_status():
    total_students = Student.query.count()
    
    # Get today's date in the configured timezone
    kolkata_tz = pytz.timezone(current_app.config['TIMEZONE'])
    today = datetime.now(kolkata_tz).date()
    
    present_today = Attendance.query.filter(
        func.date(Attendance.timestamp) == today
    ).distinct(Attendance.student_id).count()

    return jsonify({
        "status": "Flask API is running",
        "total_students": total_students,
        "present_today": present_today
    })