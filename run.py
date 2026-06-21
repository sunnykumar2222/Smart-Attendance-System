import os
import click
from dotenv import load_dotenv # Add this line

load_dotenv() # Add this line - ensure it's called early!

from flask_app import create_app, db
from flask_app.models import User, Student, Attendance
import pytz # Import pytz here as well

app = create_app()

# CLI commands for Flask
@app.cli.command("create-db")
def create_db_command():
    """Creates the database tables."""
    with app.app_context():
        db.create_all()
        print("Database tables created.")

@app.cli.command("create-admin")
@click.argument('username')
@click.argument('password')
def create_admin_command(username, password):
    """Creates an admin user."""
    with app.app_context():
        if User.query.filter_by(username=username).first():
            print(f"User '{username}' already exists.")
            return

        new_admin = User(username=username, role='admin')
        new_admin.set_password(password)
        db.session.add(new_admin)
        db.session.commit()
        print(f"Admin user '{username}' created successfully.")

@app.cli.command("run-scheduler")
def run_scheduler_command():
    """Runs the daily SMS scheduler in a separate thread."""
    from threading import Thread
    import time
    from flask_app import check_and_send_daily_sms
    from flask_app.config import Config

    print("Starting daily SMS scheduler...")

    def scheduler_job():
        with app.app_context():
            ist = pytz.timezone(Config.TIMEZONE)
            while True:
                current_time_ist = datetime.now(ist).time()
                # Run check only if it's past the SMS sending time
                if current_time_ist.hour >= Config.SMS_SEND_HOUR and current_time_ist.minute >= Config.SMS_SEND_MINUTE:
                    print("Triggering daily SMS check...")
                    check_and_send_daily_sms()

                # Sleep until the next minute or next day's check
                # To avoid busy-waiting and reduce CPU usage
                time.sleep(60) # Check every minute

    scheduler_thread = Thread(target=scheduler_job)
    scheduler_thread.daemon = True # Allow the main program to exit even if thread is running
    scheduler_thread.start()
    print("Scheduler thread started. Keep this window open.")

    # Keep the main thread alive for the scheduler
    # For development, you can just run this command separately or integrate into a more robust runner
    input("Press Enter to stop scheduler (this will stop the entire Flask app if run directly without 'flask run')...\n")


if __name__ == '__main__':
    # This block is for running the app directly for development
    # For production, use 'flask run'
    app.run(debug=True)