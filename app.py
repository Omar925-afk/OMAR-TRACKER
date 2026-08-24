import calendar
import functools
import os
from datetime import date

from flask import (
    Flask, render_template, request, redirect, url_for, flash, jsonify, session, g
)
from werkzeug.security import generate_password_hash, check_password_hash

from db import get_db, init_db

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-key")

DEFAULT_HABITS = [
    ("الاستيقاظ الساعة 6:00", "⏰"),
    ("تأمل / هدوء", "🧘"),
    ("رياضة", "💪"),
    ("دوش بارد", "🚿"),
    ("عمل / دراسة", "💼"),
    ("قراءة 10 صفحات", "📖"),
    ("تعلم مهارة جديدة", "📈"),
    ("بدون سكر", "🍬"),
    ("بدون كحول/مشروبات ضارة", "🚫"),
    ("ساعة واحدة سوشيال ميديا فقط", "📱"),
    ("تخطيط اليوم", "📝"),
    ("نوم قبل 11:00", "🌙"),
]

MONTH_NAMES_AR = [
    "", "يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
    "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر",
]


def get_current_user():
    if "user_id" not in session:
        return None
    if "_user" not in g:
        db = get_db()
        g._user = db.execute(
            "SELECT * FROM user WHERE id = ?", (session["user_id"],)
        ).fetchone()
        db.close()
    return g._user


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if get_current_user() is None:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.context_processor
def inject_user():
    return {"current_user": get_current_user()}


@app.route("/register", methods=["GET", "POST"])
def register():
    if get_current_user():
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        db = get_db()
        existing = db.execute(
            "SELECT id FROM user WHERE username = ?", (username,)
        ).fetchone()
        if existing:
            flash("اسم المستخدم موجود بالفعل", "danger")
            db.close()
            return redirect(url_for("register"))

        cur = db.execute(
            "INSERT INTO user (username, password_hash) VALUES (?, ?)",
            (username, generate_password_hash(password)),
        )
        user_id = cur.lastrowid
        for i, (name, icon) in enumerate(DEFAULT_HABITS):
            db.execute(
                "INSERT INTO habit (user_id, name, icon, sort_order) VALUES (?,?,?,?)",
                (user_id, name, icon, i),
            )
        db.commit()
        db.close()

        session["user_id"] = user_id
        return redirect(url_for("dashboard"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if get_current_user():
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        db = get_db()
        user = db.execute(
            "SELECT * FROM user WHERE username = ?", (username,)
        ).fetchone()
        db.close()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            return redirect(url_for("dashboard"))
        flash("بيانات الدخول غير صحيحة", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def dashboard():
    user = get_current_user()
    year = request.args.get("year", default=date.today().year, type=int)
    month = request.args.get("month", default=date.today().month, type=int)

    days_in_month = calendar.monthrange(year, month)[1]
    month_days = [date(year, month, d) for d in range(1, days_in_month + 1)]
    weeks = [month_days[i:i + 7] for i in range(0, len(month_days), 7)]

    db = get_db()
    habits = db.execute(
        "SELECT * FROM habit WHERE user_id=? AND active=1 ORDER BY sort_order",
        (user["id"],),
    ).fetchall()

    start_s, end_s = month_days[0].isoformat(), month_days[-1].isoformat()
    checks = db.execute(
        """SELECT hc.* FROM habit_check hc
           JOIN habit h ON h.id = hc.habit_id
           WHERE h.user_id=? AND hc.log_date BETWEEN ? AND ?""",
        (user["id"], start_s, end_s),
    ).fetchall()
    db.close()

    check_map = {}
    for c in checks:
        d = date.fromisoformat(c["log_date"])
        check_map.setdefault(c["habit_id"], {})[d.day] = bool(c["done"])

    return render_template(
        "dashboard.html",
        habits=habits,
        weeks=weeks,
        check_map=check_map,
        year=year,
        month=month,
        month_name=MONTH_NAMES_AR[month],
        days_in_month=days_in_month,
        today=date.today(),
    )


@app.route("/api/toggle", methods=["POST"])
@login_required
def api_toggle():
    user = get_current_user()
    data = request.get_json()
    habit_id = int(data["habit_id"])
    log_date = data["date"]

    db = get_db()
    owner = db.execute(
        "SELECT id FROM habit WHERE id=? AND user_id=?", (habit_id, user["id"])
    ).fetchone()
    if not owner:
        db.close()
        return jsonify({"error": "not found"}), 404

    row = db.execute(
        "SELECT * FROM habit_check WHERE habit_id=? AND log_date=?",
        (habit_id, log_date),
    ).fetchone()
    if row is None:
        db.execute(
            "INSERT INTO habit_check (habit_id, log_date, done) VALUES (?,?,1)",
            (habit_id, log_date),
        )
        done = True
    else:
        done = not bool(row["done"])
        db.execute(
            "UPDATE habit_check SET done=? WHERE id=?", (int(done), row["id"])
        )
    db.commit()
    db.close()
    return jsonify({"done": done})


@app.route("/api/daylog", methods=["POST"])
@login_required
def api_daylog():
    user = get_current_user()
    data = request.get_json()
    log_date = data["date"]
    field = data["field"]
    value = int(data["value"])
    if field not in ("mood", "motivation"):
        return jsonify({"error": "invalid field"}), 400

    db = get_db()
    row = db.execute(
        "SELECT * FROM day_log WHERE user_id=? AND log_date=?",
        (user["id"], log_date),
    ).fetchone()
    if row is None:
        db.execute(
            f"INSERT INTO day_log (user_id, log_date, {field}) VALUES (?,?,?)",
            (user["id"], log_date, value),
        )
    else:
        db.execute(
            f"UPDATE day_log SET {field}=? WHERE id=?", (value, row["id"])
        )
    db.commit()
    db.close()
    return jsonify({"ok": True})


@app.route("/api/stats")
@login_required
def api_stats():
    user = get_current_user()
    year = request.args.get("year", type=int)
    month = request.args.get("month", type=int)
    days_in_month = calendar.monthrange(year, month)[1]
    month_days = [date(year, month, d) for d in range(1, days_in_month + 1)]
    weeks = [month_days[i:i + 7] for i in range(0, len(month_days), 7)]

    db = get_db()
    habits = db.execute(
        "SELECT * FROM habit WHERE user_id=? AND active=1", (user["id"],)
    ).fetchall()
    total_habits = len(habits) or 1

    start_s, end_s = month_days[0].isoformat(), month_days[-1].isoformat()
    checks = db.execute(
        """SELECT hc.* FROM habit_check hc
           JOIN habit h ON h.id = hc.habit_id
           WHERE h.user_id=? AND hc.log_date BETWEEN ? AND ? AND hc.done=1""",
        (user["id"], start_s, end_s),
    ).fetchall()
    db.close()

    daily = {d.day: 0 for d in month_days}
    per_habit_count = {}
    for c in checks:
        d = date.fromisoformat(c["log_date"])
        daily[d.day] = daily.get(d.day, 0) + 1
        per_habit_count[c["habit_id"]] = per_habit_count.get(c["habit_id"], 0) + 1

    daily_progress = [round(daily.get(d.day, 0) / total_habits * 100, 1) for d in month_days]

    weekly_progress = []
    for w in weeks:
        possible = len(w) * total_habits
        done = sum(daily.get(d.day, 0) for d in w)
        weekly_progress.append(round(done / possible * 100, 1) if possible else 0)

    goal = days_in_month * total_habits
    completed = len(checks)
    left = goal - completed

    per_habit = []
    for h in habits:
        actual = per_habit_count.get(h["id"], 0)
        per_habit.append({
            "name": f"{h['icon']} {h['name']}",
            "goal": days_in_month,
            "actual": actual,
            "left": days_in_month - actual,
            "progress": round(actual / days_in_month * 100, 1) if days_in_month else 0,
        })
    top10 = sorted(per_habit, key=lambda x: x["actual"], reverse=True)[:10]

    return jsonify({
        "daily_labels": [d.day for d in month_days],
        "daily_progress": daily_progress,
        "weekly_progress": weekly_progress,
        "goal": goal,
        "completed": completed,
        "left": left,
        "overall_pct": round(completed / goal * 100, 1) if goal else 0,
        "per_habit": per_habit,
        "top10": top10,
    })


@app.route("/habit/add", methods=["POST"])
@login_required
def add_habit():
    user = get_current_user()
    name = request.form["name"].strip()
    icon = request.form.get("icon", "✅").strip() or "✅"
    if name:
        db = get_db()
        max_order = db.execute(
            "SELECT MAX(sort_order) AS m FROM habit WHERE user_id=?", (user["id"],)
        ).fetchone()["m"] or 0
        db.execute(
            "INSERT INTO habit (user_id, name, icon, sort_order) VALUES (?,?,?,?)",
            (user["id"], name, icon, max_order + 1),
        )
        db.commit()
        db.close()
    return redirect(url_for("dashboard", year=request.form.get("year"), month=request.form.get("month")))


@app.route("/habit/<int:habit_id>/delete", methods=["POST"])
@login_required
def delete_habit(habit_id):
    user = get_current_user()
    db = get_db()
    db.execute(
        "UPDATE habit SET active=0 WHERE id=? AND user_id=?", (habit_id, user["id"])
    )
    db.commit()
    db.close()
    return redirect(url_for("dashboard", year=request.form.get("year"), month=request.form.get("month")))


# تهيئة قاعدة البيانات عند استيراد الملف (مهم لخوادم gunicorn في الاستضافة)
init_db()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
