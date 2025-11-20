# Author: Prof. MM Ghassemi <ghassem3@msu.edu>
from flask import current_app as app
from flask import (
    render_template,
    redirect,
    request,
    session,
    url_for,
    copy_current_request_context,
    send_from_directory,
    jsonify,
)
from flask_socketio import SocketIO, emit, join_room, leave_room, close_room, rooms, disconnect
from .utils.database.database import database
from werkzeug.datastructures import ImmutableMultiDict
from pprint import pprint
import json
import random
import functools
from . import socketio

db = database()

#######################################################################################
# AUTHENTICATION RELATED
#######################################################################################
def login_required(func):
    @functools.wraps(func)
    def secure_function(*args, **kwargs):
        if "email" not in session:
            return redirect(url_for("login", next=request.url))
        return func(*args, **kwargs)
    return secure_function


def getUser():
    return session["email"] if "email" in session else "Unknown"


@app.route("/login")
def login():
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("email", default=None)
    return redirect("/")


@app.route("/processlogin", methods=["POST"])
def processlogin():
    form_fields = dict((key, request.form.getlist(key)[0]) for key in list(request.form.keys()))
    email = form_fields.get("email", "")
    password = form_fields.get("password", "")

    auth_result = db.authenticate(email=email, password=password)

    if auth_result.get("success") == 1:
        session["email"] = auth_result["email"]
        return json.dumps({"success": 1, "role": auth_result["role"]})
    else:
        return json.dumps({"success": 0, "message": "Invalid email or password"})


#######################################################################################
# CHATROOM RELATED
#######################################################################################
@app.route("/chat")
@login_required
def chat():
    return render_template("chat.html", user=getUser())


@socketio.on("joined", namespace="/chat")
def joined(message):
    join_room("main")
    emit(
        "status",
        {
            "msg": getUser() + " has entered the room.",
            "style": "width: 100%;color:#60a5fa;text-align: right",
        },
        room="main",
    )


#######################################################################################
# RESUME + FEEDBACK ROUTES
#######################################################################################
@app.route("/resume")
def resume():
    try:
        resume_data = db.getResumeData()
    except Exception as e:
        print("⚠️ ERROR loading resume data:", e)
        # Fallback: empty data so the template still renders
        resume_data = {"institutions": []}

    return render_template("resume.html", user=getUser(), data=resume_data)


@app.route("/feedback")
def feedback():
    return render_template("feedback.html", user=getUser())


@app.route("/processfeedback", methods=["POST"])
def processfeedback():
    form_fields = dict((key, request.form.getlist(key)[0]) for key in list(request.form.keys()))
    name = form_fields.get("name", "").strip()
    email = form_fields.get("email", "").strip()
    comment = form_fields.get("comment", "").strip()

    if name and email and comment:
        db.insertRows(
            table="feedback",
            columns=["name", "email", "comment"],
            parameters=[[name, email, comment]],
        )

    return render_template("processfeedback.html", user=getUser(), name=name)


#######################################################################################
# OTHER
#######################################################################################
@app.route("/")
def root():
    return redirect("/home")


@app.route("/home")
def home():
    x = random.choice(
        [
            "I'm an International student!",
            "I love painting.",
            "I’m the middle child in a family of three sisters",
        ]
    )
    return render_template("home.html", user=getUser(), fun_fact=x)


@app.route("/static/<path:path>")
def static_dir(path):
    return send_from_directory("static", path)


@app.after_request
def add_header(r):
    r.headers["Cache-Control"] = "no-cache, no-store, must-revalidate, public, max-age=0"
    r.headers["Pragma"] = "no-cache"
    r.headers["Expires"] = "0"
    return r
