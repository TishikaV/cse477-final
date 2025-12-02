# flask_app/routes.py

from functools import wraps

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    jsonify,
)

from flask_socketio import join_room, leave_room

from .models import (
    create_user,
    verify_user,
    get_user_by_id,
    get_event,
    get_events_for_email,
    user_can_access_event,
    get_event_days,
    get_event_slots,
    get_user_availability_map,
    get_event_heatmap_counts,
    set_availability,
    compute_best_time,
    create_event,
)

from . import socketio

main_bp = Blueprint("main", __name__)


# ---------- helpers ----------

def current_user_id():
    return session.get("user_id")


def current_user_email():
    return session.get("user_email")


def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("main.login"))
        return view_func(*args, **kwargs)

    return wrapped


def _event_access_required(event_id: int):
    """Return a response if the current user cannot access the event, else None."""
    user_id = current_user_id()
    user_email = current_user_email()

    if not user_id or not user_email:
        return render_template("access_denied.html"), 403

    # Always allow the creator to access their own event
    event = get_event(event_id)
    if not event:
        return render_template("access_denied.html"), 403

    if event["creator_id"] == user_id:
        return None

    # Otherwise, check if they are an invitee
    if not user_can_access_event(user_email, event_id):
        return render_template("access_denied.html"), 403

    return None



# ---------- auth routes ----------

@main_bp.route("/")
def index():
    if current_user_id():
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("main.login"))


@main_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not email or not password:
            flash("Email and password are required.", "danger")
            return redirect(url_for("main.signup"))

        if password != confirm:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("main.signup"))

        user_id = create_user(email, password)
        if user_id is None:
            flash("An account with that email already exists.", "danger")
            return redirect(url_for("main.signup"))

        session["user_id"] = user_id
        session["user_email"] = email.lower().strip()
        flash("Account created. You are now logged in.", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("signup.html")


@main_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        user = verify_user(email, password)
        if not user:
            flash("Invalid email or password.", "danger")
            return redirect(url_for("main.login"))

        session["user_id"] = user["id"]
        session["user_email"] = user["email"]
        flash("Logged in successfully.", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("login.html")


@main_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.login"))


# ---------- main UI routes ----------

@main_bp.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


@main_bp.route("/events/new", methods=["GET", "POST"])
@login_required
def new_event():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        start_date = request.form.get("start_date", "").strip()
        end_date = request.form.get("end_date", "").strip()
        start_time = request.form.get("start_time", "").strip()
        end_time = request.form.get("end_time", "").strip()
        invites_raw = request.form.get("invite_emails", "")

        if not all([name, start_date, end_date, start_time, end_time]):
            flash("Please fill in all required fields.", "danger")
            return redirect(url_for("main.new_event"))

        invite_emails = [e.strip() for e in invites_raw.split(",") if e.strip()]

        creator_id = current_user_id()
        event_id = create_event(
            name=name,
            start_date=start_date,
            end_date=end_date,
            start_time=start_time,
            end_time=end_time,
            creator_id=creator_id,
            invite_emails=invite_emails,
        )

        flash("Event created. You can now set your availability.", "success")
        return redirect(url_for("main.view_event", event_id=event_id))

    return render_template("new_event.html")


@main_bp.route("/events/join")
@login_required
def join_events():
    email = current_user_email()
    events = get_events_for_email(email)
    return render_template("join_events.html", events=events)


@main_bp.route("/events/<int:event_id>")
@login_required
def view_event(event_id):
    deny = _event_access_required(event_id)
    if deny:
        return deny

    event = get_event(event_id)
    if not event:
        flash("Event not found.", "danger")
        return redirect(url_for("main.dashboard"))

    days = get_event_days(event)
    slots = get_event_slots(event)

    user_id = current_user_id()
    user_availability = get_user_availability_map(event_id, user_id)
    heatmap = get_event_heatmap_counts(event_id)
    best_time = compute_best_time(event, event_id)

    return render_template(
        "event.html",
        event=event,
        days=days,
        slots=slots,
        user_availability=user_availability,
        heatmap=heatmap,
        best_time=best_time,
    )


# ---------- API for grid interactions ----------

@main_bp.route("/api/events/<int:event_id>/availability", methods=["POST"])
@login_required
def api_set_availability(event_id):
    deny = _event_access_required(event_id)
    if deny:
        return jsonify({"ok": False, "error": "Access denied"}), 403

    data = request.get_json() or {}
    day_index = data.get("day_index")
    slot_index = data.get("slot_index")
    status = data.get("status")

    if day_index is None or slot_index is None or status not in (
        "available",
        "maybe",
        "unavailable",
    ):
        return jsonify({"ok": False, "error": "Invalid payload"}), 400

    user_id = current_user_id()
    day_index = int(day_index)
    slot_index = int(slot_index)

    set_availability(
        event_id=event_id,
        user_id=user_id,
        day_index=day_index,
        slot_index=slot_index,
        status=status,
    )

    heatmap = get_event_heatmap_counts(event_id)
    key = f"{day_index}-{slot_index}"
    counts = heatmap.get(
        key, {"available": 0, "maybe": 0, "unavailable": 0}
    )

    event = get_event(event_id)
    best_time = compute_best_time(event, event_id)

    # Emit real-time update to everyone else in this event room
    socketio.emit(
        "availability_updated",
        {
            "event_id": event_id,
            "day_index": day_index,
            "slot_index": slot_index,
            "cell_counts": counts,
            "best_time": best_time,
        },
        room=f"event_{event_id}",
        include_self=False,
    )

    return jsonify(
        {
            "ok": True,
            "cell_counts": counts,
            "best_time": best_time,
        }
    )


# ---------- Access denied page ----------

@main_bp.route("/access-denied")
def access_denied():
    return render_template("access_denied.html"), 403


# ---------- Socket.IO event handlers ----------

@socketio.on("join_event")
def handle_join_event(data):
    event_id = data.get("event_id")
    if not event_id:
        return
    room = f"event_{event_id}"
    join_room(room)


@socketio.on("leave_event")
def handle_leave_event(data):
    event_id = data.get("event_id")
    if not event_id:
        return
    room = f"event_{event_id}"
    leave_room(room)
