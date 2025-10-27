# Author: Prof. MM Ghassemi <ghassem3@msu.edu>
# Updated by: Tishika Vashisth for CSE 477 HW2

from flask import current_app as app
from flask import render_template, redirect, request
from .database.database import Database
import random

# Initialize database connection
db = Database()

# --------------------------------------------------
# Root → redirect to /home
# --------------------------------------------------
@app.route('/')
def root():
    return redirect('/home')

# --------------------------------------------------
# Home page
# --------------------------------------------------
@app.route('/home')
def home():
    x = random.choice([
        "I once built a Flask app in under 48 hours.",
        "I love discovering patterns in data.",
        "I enjoy poetry, design, and automation."
    ])
    return render_template('home.html', fun_fact=x)

# --------------------------------------------------
# Resume page
# --------------------------------------------------
@app.route('/resume')
def resume():
    resume_data = db.getResumeData()
    return render_template('resume.html', resume_data=resume_data)

# --------------------------------------------------
# Feedback form (GET)
# --------------------------------------------------
@app.route('/feedback', methods=['GET'])
def feedback():
    """Render the feedback form page."""
    return render_template('feedback.html')

# --------------------------------------------------
# Feedback processor (POST)
# --------------------------------------------------
@app.route('/processfeedback', methods=['POST'])
def process_feedback():
    """Process submitted feedback and store it in the database."""
    name = request.form.get('name')
    email = request.form.get('email')
    message = request.form.get('message')

    # Insert feedback entry
    query = """
        INSERT INTO feedback (name, email, message, created_at)
        VALUES (%s, %s, %s, NOW())
    """
    db.query(query, [name, email, message])

    # Show thank-you confirmation
    return render_template('thanks.html', name=name)
