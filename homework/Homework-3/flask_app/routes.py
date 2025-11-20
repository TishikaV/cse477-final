# Author: Prof. MM Ghassemi <ghassem3@msu.edu>

from flask import current_app as app
from flask import (
    render_template,
    redirect,
    request,
    session,
    url_for,
    send_from_directory,
)
from .utils.database.database import database
from . import socketio
from flask_socketio import emit, join_room
import functools
import random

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
    error = request.args.get("error", "")
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.pop("email", default=None)
    return redirect("/")


@app.route("/processlogin", methods=["POST"])
def processlogin():
    # Read form fields directly
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    next_url = request.form.get("next", "")

    auth_result = db.authenticate(email=email, password=password)

    if auth_result.get("success") == 1:
        # Successful login: set session and redirect
        session["email"] = auth_result["email"]
        # If we came from a protected page, go back there; else go to /chat
        if next_url:
            return redirect(next_url)
        else:
            return redirect(url_for("chat"))
    else:
        # Failed login: redirect back to /login with an error message
        return redirect(url_for("login", error="Invalid email or password"))


#######################################################################################
# CHATROOM RELATED
#######################################################################################
@app.route("/chat")
@login_required
def chat():
    return render_template("chat.html", user=getUser())


@socketio.on("joined", namespace="/chat")
def joined(message):
    """
    Called when a user enters the chat.
    Puts them in the 'main' room and broadcasts a status message.
    """
    join_room("main")
    emit(
        "status",
        {"msg": f"{getUser()} has entered the room."},
        room="main",
    )


@socketio.on("text", namespace="/chat")
def text(message):
    """
    Called when a user sends a chat message.
    Expects: { "msg": "some text" }
    Broadcasts a 'message' event with the formatted text.
    """
    msg_text = message.get("msg", "").strip()
    if not msg_text:
        return

    emit(
        "message",
        {"msg": f"{getUser()}: {msg_text}"},
        room="main",
    )


@socketio.on("left", namespace="/chat")
def left(message):
    """
    Called when a user leaves the chat.
    Broadcasts a status message.
    """
    emit(
        "status",
        {"msg": f"{getUser()} has left the room."},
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
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    comment = request.form.get("comment", "").strip()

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
            "I am an international student!",
            "I enjoy painting.",
            "I’m a middle child with two sisters.",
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
