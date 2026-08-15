import functools

from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for

from agents.orchestrator import plan_trip
from database import (
    ADMIN_EMAIL,
    STATUS_APPROVED,
    STATUS_PENDING,
    STATUS_REJECTED,
    create_user,
    get_user_by_id,
    init_db,
    list_users,
    pending_count,
    set_status,
    verify_credentials,
)

app = Flask(__name__)
app.secret_key = "angetic-ai-pavankumar-secret-key-7780191514"

init_db()


# ---------------------------------------------------------------------------
# auth guards
# ---------------------------------------------------------------------------
def login_required(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        uid = session.get("user_id")
        if not uid:
            flash("Please log in to continue.", "info")
            return redirect(url_for("login_page"))
        user = get_user_by_id(uid)
        if not user:
            session.clear()
            return redirect(url_for("login_page"))
        if user["status"] != STATUS_APPROVED:
            return redirect(url_for("pending_page"))
        return fn(*args, **kwargs)
    return wrapper


def admin_required(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Admin access only.", "error")
            return redirect(url_for("login_page"))
        return fn(*args, **kwargs)
    return wrapper


# ---------------------------------------------------------------------------
# public / auth pages
# ---------------------------------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login_page():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        is_admin, user = verify_credentials(email, password)

        if is_admin:
            session.clear()
            session["is_admin"] = True
            return redirect(url_for("admin_portal"))

        if not user:
            flash("Invalid email or password.", "error")
            return redirect(url_for("login_page"))

        if user["status"] == STATUS_REJECTED:
            flash("Your account was rejected by the admin.", "error")
            return redirect(url_for("login_page"))
        if user["status"] != STATUS_APPROVED:
            session["pending_email"] = user["email"]
            return redirect(url_for("pending_page"))

        session.clear()
        session["user_id"] = user["id"]
        session["user_email"] = user["email"]
        session["user_name"] = user["name"]
        return redirect(url_for("index"))

    # already logged in
    if session.get("user_id"):
        return redirect(url_for("index"))
    if session.get("is_admin"):
        return redirect(url_for("admin_portal"))
    return render_template("login.html", admin_email=ADMIN_EMAIL)


@app.route("/register", methods=["POST"])
def register():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirm = request.form.get("confirm", "")

    if not name or not email or "@" not in email:
        flash("Please enter your full name and a valid Gmail address.", "error")
        return redirect(url_for("login_page"))
    if len(password) < 6:
        flash("Password must be at least 6 characters.", "error")
        return redirect(url_for("login_page"))
    if password != confirm:
        flash("Passwords do not match.", "error")
        return redirect(url_for("login_page"))

    ok, err = create_user(name, email, password)
    if not ok:
        flash(err, "error")
        return redirect(url_for("login_page"))

    flash("Account created! Awaiting admin approval before you can log in.", "success")
    return redirect(url_for("login_page"))


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login_page"))


@app.route("/pending")
def pending_page():
    if session.get("user_id"):
        return redirect(url_for("index"))
    email = session.get("pending_email", "")
    return render_template("pending.html", email=email)


# ---------------------------------------------------------------------------
# main site (login required + approved)
# ---------------------------------------------------------------------------
@app.route("/")
@login_required
def index():
    return render_template(
        "index.html",
        user_name=session.get("user_name", ""),
        user_email=session.get("user_email", ""),
    )


@app.route("/plan", methods=["POST"])
@login_required
def plan():
    data = request.get_json(silent=True) or request.form
    from_city = data.get("from", "").strip()
    to_city = data.get("to", "").strip()
    date = data.get("date", "").strip()
    use_browser = data.get("live") in (True, "true", "on", "1", 1)

    if not from_city or not to_city or not date:
        return jsonify({"success": False, "error": "Please fill in all fields"}), 400

    result = plan_trip(from_city, to_city, date, use_browser)
    return jsonify(result)


# ---------------------------------------------------------------------------
# admin portal
# ---------------------------------------------------------------------------
@app.route("/admin")
@admin_required
def admin_portal():
    return render_template("admin.html", admin_email=session.get("admin_email") or ADMIN_EMAIL)


@app.route("/admin/api/pending")
@admin_required
def api_pending():
    return jsonify({"count": pending_count(), "users": list_users(STATUS_PENDING)})


@app.route("/admin/api/users")
@admin_required
def api_users():
    return jsonify({"users": list_users()})


@app.route("/admin/api/approve/<int:uid>", methods=["POST"])
@admin_required
def api_approve(uid):
    set_status(uid, STATUS_APPROVED)
    return jsonify({"success": True, "count": pending_count()})


@app.route("/admin/api/reject/<int:uid>", methods=["POST"])
@admin_required
def api_reject(uid):
    set_status(uid, STATUS_REJECTED)
    return jsonify({"success": True, "count": pending_count()})


@app.route("/health")
def health():
    return jsonify({"status": "ok", "app": "Angetic AI Travel Planner"})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
