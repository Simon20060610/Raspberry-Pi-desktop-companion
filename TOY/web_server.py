from flask import Flask, redirect, request, render_template_string, url_for

if __package__:
    from .config import SCHEDULE_FILE, WEB_PORT
    from .exam_manager import add_exam, delete_exam, get_exam_countdown_items
    from .memory_service import add_memory, get_recent_memories
else:
    from config import SCHEDULE_FILE, WEB_PORT
    from exam_manager import add_exam, delete_exam, get_exam_countdown_items
    from memory_service import add_memory, get_recent_memories


app = Flask(__name__)

BASE_STYLE = """
<style>
    body { font-family: 'Georgia', serif; background-color: #1a1a1a; color: #e0d8c3; text-align: center; padding: 28px; }
    .container { border: 1px solid #c7b28a; padding: 24px; max-width: 720px; margin: 0 auto 20px auto; background-color: #2b2b2b; }
    h2, h3 { font-weight: normal; letter-spacing: 2px; }
    a { color: #c7b28a; text-decoration: none; margin: 0 8px; }
    input, textarea { margin: 8px 0; padding: 9px; width: 90%; max-width: 420px; background: #1a1a1a; color: #e0d8c3; border: 1px solid #7d6d4f; font-family: 'Georgia', serif; }
    input[type="file"] { border: none; }
    input[type="submit"], button { background-color: #c7b28a; color: #1a1a1a; border: none; padding: 10px 20px; cursor: pointer; font-family: 'Georgia', serif; width: auto; }
    table { width: 100%; border-collapse: collapse; margin-top: 16px; }
    th, td { border-bottom: 1px solid #5d513b; padding: 8px; text-align: left; }
    .muted { color: #a39678; }
</style>
"""

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>Vertin's Suitcase - Timeline Console</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    {{ style|safe }}
</head>
<body>
    <div class="container">
        <h2>Vertin's Suitcase</h2>
        <p class="muted">Local timeline console</p>
        <p><a href="/">Schedule</a> | <a href="/exams">Exam Archive</a> | <a href="/memories">Memory Fragments</a></p>
    </div>
    <div class="container">
        <h3>Update Foundation Schedule</h3>
        <p>Please upload the latest .ics file.</p>
        <form method="POST" enctype="multipart/form-data">
            <input type="file" name="file" accept=".ics">
            <br>
            <input type="submit" value="Upload to Timekeeper">
        </form>
    </div>
</body>
</html>
"""

EXAMS_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>Vertin's Suitcase - Exam Archive</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    {{ style|safe }}
</head>
<body>
    <div class="container">
        <h2>Exam Countdown Archive</h2>
        <p><a href="/">Schedule</a> | <a href="/exams">Exam Archive</a> | <a href="/memories">Memory Fragments</a></p>
    </div>
    <div class="container">
        <h3>Add Exam</h3>
        <form method="POST">
            <input name="name" placeholder="Course / Exam name" required><br>
            <input name="date" type="date" required><br>
            <input name="time" type="time" value="09:00"><br>
            <input name="location" placeholder="Location, optional"><br>
            <textarea name="note" placeholder="Note, optional"></textarea><br>
            <input type="submit" value="Archive Exam">
        </form>
    </div>
    <div class="container">
        <h3>Upcoming Exams</h3>
        {% if exams %}
        <table>
            <tr><th>D-Day</th><th>Name</th><th>Time</th><th>Location</th><th></th></tr>
            {% for exam in exams %}
            <tr>
                <td>{% if exam.days_left == 0 %}D-Day{% else %}D-{{ exam.days_left }}{% endif %}</td>
                <td>{{ exam.name }}</td>
                <td>{{ exam.date }} {{ exam.time }}</td>
                <td>{{ exam.location }}</td>
                <td><a href="/exams/delete/{{ exam.index }}">Delete</a></td>
            </tr>
            {% endfor %}
        </table>
        {% else %}
        <p class="muted">No exams archived. The suitcase is empty for now.</p>
        {% endif %}
    </div>
</body>
</html>
"""

MEMORY_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>Vertin's Suitcase - Memory Fragments</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    {{ style|safe }}
</head>
<body>
    <div class="container">
        <h2>Memory Fragments</h2>
        <p><a href="/">Schedule</a> | <a href="/exams">Exam Archive</a> | <a href="/memories">Memory Fragments</a></p>
    </div>
    <div class="container">
        {% if memories %}
        <table>
            <tr><th>Time</th><th>Type</th><th>Fragment</th></tr>
            {% for m in memories %}
            <tr><td>{{ m.time }}</td><td>{{ m.type }}</td><td>{{ m.content }}</td></tr>
            {% endfor %}
        </table>
        {% else %}
        <p class="muted">No fragments yet.</p>
        {% endif %}
    </div>
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
def upload_file():
    if request.method == "POST":
        if "file" not in request.files:
            return "No file uploaded.", 400
        file = request.files["file"]
        if file.filename == "":
            return "No file selected.", 400
        if file and file.filename.endswith(".ics"):
            file.save(SCHEDULE_FILE)
            add_memory("schedule_update", "The class schedule was updated from the LAN console.", mood="orderly")
            return (
                "<h3>Schedule successfully updated! Vertin has received the new timeline.</h3>"
                "<a href='/' style='color:#c7b28a;'>Go Back</a>"
            )
    return render_template_string(HTML_PAGE, style=BASE_STYLE)


@app.route("/exams", methods=["GET", "POST"])
def exams_page():
    if request.method == "POST":
        try:
            add_exam(
                request.form.get("name", ""),
                request.form.get("date", ""),
                request.form.get("time", "09:00"),
                request.form.get("location", ""),
                request.form.get("note", ""),
            )
            add_memory("exam_update", f"An exam was archived: {request.form.get('name', '')}.", mood="focused")
        except Exception as e:
            return f"Failed to add exam: {e}", 400
        return redirect(url_for("exams_page"))
    return render_template_string(EXAMS_PAGE, style=BASE_STYLE, exams=get_exam_countdown_items())


@app.route("/exams/delete/<int:index>")
def delete_exam_route(index):
    if delete_exam(index):
        add_memory("exam_update", "An exam entry was removed from the archive.", mood="orderly")
    return redirect(url_for("exams_page"))


@app.route("/memories")
def memories_page():
    return render_template_string(MEMORY_PAGE, style=BASE_STYLE, memories=list(reversed(get_recent_memories(40))))


def start_lan_server():
    print(f"[LAN service] Open a browser on this device's IP address, port {WEB_PORT}.")
    app.run(host="0.0.0.0", port=WEB_PORT, debug=False, use_reloader=False)


if __name__ == "__main__":
    start_lan_server()
