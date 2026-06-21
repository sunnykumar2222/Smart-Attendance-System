from flask import Flask, flash, current_app
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_apscheduler import APScheduler
from twilio.rest import Client
from sqlalchemy import func
import os
import pytz
from datetime import datetime, timedelta

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'main.login'
login_manager.login_message_category = 'info'
scheduler = APScheduler()
twilio_client = None
sms_sent_for_today = False

def create_app():
    app = Flask(__name__)
    app.config.from_object('flask_app.config.Config')

    db.init_app(app)
    login_manager.init_app(app)
    scheduler.init_app(app)
    scheduler.start()

    global twilio_client
    try:
        account_sid = app.config['TWILIO_ACCOUNT_SID']
        auth_token = app.config['TWILIO_AUTH_TOKEN']
        twilio_client = Client(account_sid, auth_token)
        print("Twilio client initialized successfully.")
    except Exception as e:
        print(f"Failed to initialize Twilio client: {e}")
        twilio_client = None

    from .models import User, Student, Attendance

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from .routes import main
    app.register_blueprint(main)

    @scheduler.task('cron', id='check_and_send_daily_sms_job', hour=17, minute=0, timezone='Asia/Kolkata')
    def daily_sms_check_job():
        with app.app_context():
            print("Running daily SMS check job...")
            check_and_send_daily_sms()
            global sms_sent_for_today
            sms_sent_for_today = True

    @scheduler.task('cron', id='reset_sms_flag_daily', hour=0, minute=0, timezone='Asia/Kolkata')
    def reset_sms_flag():
        with app.app_context():
            global sms_sent_for_today
            sms_sent_for_today = False
            print("SMS sent flag reset for the new day.")

    with app.app_context():
        db.create_all()
        if User.query.count() == 0:
            print("No admin users found. Please create one using 'flask create-admin' command.")

    return app


def check_and_send_daily_sms():
    # Import models here to avoid issues with app context
    from .models import Student, Attendance

    global sms_sent_for_today
    if sms_sent_for_today:
        print("SMS already sent for today, skipping.")
        return

    kolkata_tz = pytz.timezone(current_app.config['TIMEZONE'])
    today = datetime.now(kolkata_tz).date()
    print(f"Checking attendance for {today}...")

    all_students = Student.query.all()

    present_student_ids = db.session.query(Attendance.student_id).filter(
        func.date(Attendance.timestamp) == today,
        Attendance.status == 'Present'
    ).distinct().all()
    present_student_ids = [s.student_id for s in present_student_ids]

    absent_students = [s for s in all_students if s.id not in present_student_ids]

    print(f"Total: {len(all_students)}, Present: {len(present_student_ids)}, Absent: {len(absent_students)}")

    if twilio_client:
        for student in absent_students:
            send_absence_notification_wrapper(student.name, student.parent_phone, student.s_class, today)
        sms_sent_for_today = True
    else:
        print("Twilio client not initialized, skipping SMS sending.")


def send_absence_notification_wrapper(student_name, parent_phone, student_class, absence_date):
    if twilio_client and parent_phone:
        try:
            message_body = (
                f"Attendance Alert: Your child, {student_name} ({student_class}), "
                f"was marked absent on {absence_date.strftime('%Y-%m-%d')}. "
                "Please contact the college for details."
            )
            message = twilio_client.messages.create(
                to=parent_phone,
                from_=current_app.config['TWILIO_PHONE_NUMBER'],
                body=message_body
            )
            print(f"SMS sent to {parent_phone} for {student_name}: {message.sid}")
        except Exception as e:
            print(f"Failed to send SMS to {parent_phone} for {student_name}: {e}")
    else:
        print(f"Skipping SMS for {student_name} (no phone or Twilio not ready).")