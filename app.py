from flask import Flask, jsonify, render_template, request

from agents.orchestrator import plan_trip

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/plan", methods=["POST"])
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


@app.route("/health")
def health():
    return jsonify({"status": "ok", "app": "Angetic AI Travel Planner"})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
