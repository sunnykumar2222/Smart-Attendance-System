import streamlit as st
import cv2
import numpy as np
import face_recognition
import os
import pickle
import requests # For communicating with Flask API
import datetime
import pytz # For timezone handling

# --- Configuration (matching Flask's config) ---
# Ensure these paths correctly point to your project structure
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
FACE_ENCODINGS_FILE = os.path.join(BASE_DIR, 'face_encodings.pkl')
DATASET_DIR = os.path.join(BASE_DIR, 'dataset')
FLASK_API_URL = "http://127.0.0.1:5000/api/" # Ensure this matches your Flask app's address

# --- Utility Functions ---
def load_face_encodings():
    if os.path.exists(FACE_ENCODINGS_FILE):
        with open(FACE_ENCODINGS_FILE, 'rb') as f:
            return pickle.load(f)
    return {"known_face_encodings": [], "known_student_ids": []}

def save_face_encodings(encodings_data):
    with open(FACE_ENCODINGS_FILE, 'wb') as f:
        pickle.dump(encodings_data, f)

def mark_attendance(student_id):
    # Send data to Flask API
    payload = {
        'student_id': student_id,
        'timestamp': datetime.datetime.now(pytz.timezone('Asia/Kolkata')).isoformat()
    }
    try:
        response = requests.post(FLASK_API_URL + "mark_attendance", json=payload)
        if response.status_code == 200:
            return response.json().get("message", "Attendance marked successfully!")
        else:
            return response.json().get("error", f"Error marking attendance: {response.status_code}")
    except requests.exceptions.ConnectionError:
        return "Error: Could not connect to Flask API. Is it running?"
    except Exception as e:
        return f"An unexpected error occurred: {e}"

def register_face_encoding(student_id, image_path):
    image = face_recognition.load_image_file(image_path)
    face_locations = face_recognition.face_locations(image)
    if not face_locations:
        return "No faces found in the provided image."

    face_encoding = face_recognition.face_encodings(image, face_locations)[0]

    encodings_data = load_face_encodings()
    encodings_data["known_face_encodings"].append(face_encoding)
    encodings_data["known_student_ids"].append(student_id)
    save_face_encodings(encodings_data)
    return "Face encoding registered successfully!"

def get_student_details(student_id):
    try:
        response = requests.get(FLASK_API_URL + f"student/{student_id}")
        if response.status_code == 200:
            return response.json().get("student")
        elif response.status_code == 404:
            return None # Student not found
        else:
            st.error(f"Error fetching student details: {response.json().get('error', 'Unknown error')}")
            return None
    except requests.exceptions.ConnectionError:
        st.error("Could not connect to Flask API to get student details. Is it running?")
        return None
    except Exception as e:
        st.error(f"An unexpected error occurred while fetching student details: {e}")
        return None

# --- Streamlit UI ---
st.set_page_config(page_title="College Attendance System - Face Recognition", layout="wide")

st.title("👨‍🎓 College Attendance System")
st.markdown("---")

# Sidebar for navigation
st.sidebar.title("Navigation")
app_mode = st.sidebar.radio("Go to", ["Home", "Register New Student's Face", "Mark Attendance"])

if app_mode == "Home":
    st.header("Welcome!")
    st.write("Use the sidebar to navigate to 'Register New Student's Face' or 'Mark Attendance'.")
    st.info("Ensure your Flask API is running in the background for this application to function correctly.")
    st.markdown("---")
    st.subheader("Current Status")
    col1, col2 = st.columns(2)
    with col1:
        try:
            response = requests.get(FLASK_API_URL + "status")
            if response.status_code == 200:
                status_data = response.json()
                st.success("Flask API Connected! ✅")
                st.write(f"**Total Students (Flask DB):** {status_data.get('total_students', 'N/A')}")
                st.write(f"**Students Marked Present Today (Flask DB):** {status_data.get('present_today', 'N/A')}")
            else:
                st.warning(f"Flask API Response Status: {response.status_code} - {response.json().get('error', 'Unknown')}")
                st.error("Flask API Not Connected or Error! ❌")
        except requests.exceptions.ConnectionError:
            st.error("Flask API Not Connected! ❌ (Is it running on http://127.0.0.1:5000/?)")
        except Exception as e:
            st.error(f"An error occurred checking Flask API status: {e}")
    with col2:
        encodings_data = load_face_encodings()
        st.info(f"**Known Faces (Local Encodings):** {len(encodings_data['known_face_encodings'])}")
        if not os.path.exists(DATASET_DIR):
            st.warning(f"Dataset directory '{DATASET_DIR}' does not exist. Please create it and store student images inside.")
        else:
            st.success(f"Dataset directory '{DATASET_DIR}' exists.")


elif app_mode == "Register New Student's Face":
    st.header("Register New Student's Face")
    st.info("First, register the student in the Flask Web Dashboard (http://127.0.0.1:5000/register_student). Then, upload a clear picture of their face here.")

    student_id_input = st.text_input("Enter Student ID (e.g., Roll No. - MUST match Flask DB):")
    uploaded_file = st.file_uploader("Upload Student's Face Image (.jpg, .png)", type=["jpg", "png"])

    if student_id_input and uploaded_file:
        # Check if student exists in Flask DB first
        student_details = get_student_details(student_id_input)
        if not student_details:
            st.warning(f"Student ID '{student_id_input}' not found in Flask database. Please register the student first via the Flask web interface.")
        else:
            st.write(f"Student found: {student_details.get('name')} ({student_details.get('s_class')})")

            # Save uploaded file temporarily
            file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
            img_path = os.path.join(DATASET_DIR, f"{student_id_input}.jpg") # Save as JPG for consistency

            # Ensure DATASET_DIR exists
            os.makedirs(DATASET_DIR, exist_ok=True)

            # Convert to RGB and save if not already JPG
            temp_image = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
            temp_image_rgb = cv2.cvtColor(temp_image, cv2.COLOR_BGR2RGB)
            cv2.imwrite(img_path, cv2.cvtColor(temp_image_rgb, cv2.COLOR_RGB2BGR)) # Save as BGR for OpenCV

            st.image(temp_image_rgb, caption='Uploaded Image', use_container_width=True)

            if st.button("Process & Register Face"):
                with st.spinner("Processing face..."):
                    result = register_face_encoding(student_id_input, img_path)
                    st.success(result)
                    if "successfully!" in result:
                        st.balloons()
                    # Clean up temp file
                    # os.remove(img_path) # Optionally remove after processing


elif app_mode == "Mark Attendance":
    st.header("Mark Attendance by Face Recognition")
    st.warning("Ensure the environment is well-lit and faces are clearly visible.")

    # Load known encodings at the start of attendance marking
    encodings_data = load_face_encodings()
    known_face_encodings = encodings_data["known_face_encodings"]
    known_student_ids = encodings_data["known_student_ids"]

    if not known_face_encodings:
        st.warning("No faces registered yet. Please go to 'Register New Student's Face' to add students.")
    else:
        st.success(f"Loaded {len(known_face_encodings)} known faces. Ready for attendance.")

        run_camera = st.checkbox("Start Camera")

        FRAME_WINDOW = st.image([]) # Placeholder for video feed

        if 'attendance_log' not in st.session_state:
            st.session_state.attendance_log = {} # {student_id: (timestamp, status_message)}

        cap = None # Initialize cap outside the loop

        if run_camera:
            cap = cv2.VideoCapture(0) # 0 for default webcam
            if not cap.isOpened():
                st.error("Error: Could not open webcam. Please ensure it's not in use by another application.")
                run_camera = False # Stop trying to run camera

            if run_camera:
                st.warning("Camera active. Looking for faces...")
                # Get the current date in Kolkata timezone for daily check
                kolkata_tz = pytz.timezone('Asia/Kolkata')
                today_date = datetime.datetime.now(kolkata_tz).date()

                while run_camera:
                    ret, frame = cap.read()
                    if not ret:
                        st.error("Failed to grab frame from webcam. Exiting.")
                        break

                    small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
                    rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

                    face_locations = face_recognition.face_locations(rgb_small_frame)
                    face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

                    for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
                        # Scale back up face locations to original frame size
                        top *= 4
                        right *= 4
                        bottom *= 4
                        left *= 4

                        matches = face_recognition.compare_faces(known_face_encodings, face_encoding, tolerance=0.55) # Adjust tolerance as needed
                        name = "Unknown"
                        color = (0, 0, 255) # Red for unknown

                        face_distances = face_recognition.face_distance(known_face_encodings, face_encoding)
                        best_match_index = np.argmin(face_distances)

                        if matches[best_match_index]:
                            student_id = known_student_ids[best_match_index]
                            name = student_id # Display student ID initially

                            # Check if already marked for today
                            if student_id in st.session_state.attendance_log:
                                log_timestamp, log_status = st.session_state.attendance_log[student_id]
                                log_date = log_timestamp.date()
                                if log_date == today_date and log_status == "Present":
                                    color = (255, 255, 0) # Yellow for already present
                                    name = f"{student_id} (Present)"
                                else: # Marked today but somehow not present, or old log
                                    color = (0, 165, 255) # Orange for marking now
                                    mark_res = mark_attendance(student_id)
                                    if "successfully" in mark_res:
                                        color = (0, 255, 0) # Green for newly marked
                                        name = f"{student_id} (MARKED!)"
                                        st.session_state.attendance_log[student_id] = (datetime.datetime.now(kolkata_tz), "Present")
                                        st.sidebar.success(f"Attendance marked for {student_id}!")
                                    else:
                                        color = (0, 165, 255) # Orange if API error
                                        st.sidebar.error(f"Failed to mark {student_id}: {mark_res}")
                                        name = f"{student_id} (API Err)"
                            else: # Not in log, or log is old, mark attendance
                                color = (0, 165, 255) # Orange for marking now
                                mark_res = mark_attendance(student_id)
                                if "successfully" in mark_res:
                                    color = (0, 255, 0) # Green for newly marked
                                    name = f"{student_id} (MARKED!)"
                                    st.session_state.attendance_log[student_id] = (datetime.datetime.now(kolkata_tz), "Present")
                                    st.sidebar.success(f"Attendance marked for {student_id}!")
                                else:
                                    color = (0, 165, 255) # Orange if API error
                                    st.sidebar.error(f"Failed to mark {student_id}: {mark_res}")
                                    name = f"{student_id} (API Err)"

                        # Draw a box around the face
                        cv2.rectangle(frame, (left, top), (right, bottom), color, 2)

                        # Draw a label with the name below the face
                        cv2.rectangle(frame, (left, bottom - 35), (right, bottom), color, cv2.FILLED)
                        font = cv2.FONT_HERSHEY_DUPLEX
                        cv2.putText(frame, name, (left + 6, bottom - 6), font, 1.0, (255, 255, 255), 1)

                    FRAME_WINDOW.image(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                    run_camera = st.checkbox("Stop Camera", value=True) # Update checkbox state

                if cap:
                    cap.release()
                st.warning("Camera stopped.")
        else:
            if cap:
                cap.release()
            st.warning("Camera is off. Click 'Start Camera' to begin.")