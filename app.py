# ==========================================================
# FINAL NO PLAYWRIGHT app.py
# Flask Resume Builder + PDFKit + Email
# Full Working Safe Version
# ==========================================================
from dotenv import load_dotenv
load_dotenv()
from flask import Flask, render_template, request, send_file
from flask_mail import Mail, Message
import pdfkit
import os
import threading
import re
from datetime import datetime
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from flask import session, redirect, url_for

# ==========================================================
# APP
# ==========================================================
app = Flask(__name__, template_folder='.')

app.secret_key = os.getenv("SECRET_KEY")
# ==========================================================
# FOLDERS
# ==========================================================
PDF_FOLDER = "generated_pdfs"
os.makedirs(PDF_FOLDER, exist_ok=True)

# ==========================================================
# MAIL CONFIG
# ==========================================================
app.config["MAIL_SERVER"] = "smtp.gmail.com"
app.config["MAIL_PORT"] = 587
app.config["MAIL_USE_TLS"] = True
app.config["MAIL_USE_SSL"] = False

# CHANGE THESE
app.config["MAIL_USERNAME"] = os.getenv("MAIL_USERNAME")
app.config["MAIL_PASSWORD"] = os.getenv("MAIL_PASSWORD")
app.config["MAIL_DEFAULT_SENDER"] = os.getenv("MAIL_DEFAULT_SENDER")

mail = Mail(app)

# ==========================================================
# WKHTMLTOPDF PATH
# ==========================================================

WKHTML_PATH = os.getenv("WKHTML_PATH", "/usr/bin/wkhtmltopdf")

try:
    config = pdfkit.configuration(wkhtmltopdf=WKHTML_PATH)
except:
    config = None


PDF_OPTIONS = {
    "page-size": "A4",
    "margin-top": "0mm",
    "margin-right": "0mm",
    "margin-bottom": "0mm",
    "margin-left": "0mm",
    "encoding": "UTF-8",
    "enable-local-file-access": None,
    "print-media-type": None,
    "background": None
}

# ==========================================================
# HOME
# ==========================================================

def init_db():
    conn = sqlite3.connect("users.db")
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()

@app.route('/register', methods=['GET','POST'])
def register():

    if request.method == 'POST':

        name = request.form['name']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])

        conn = sqlite3.connect("users.db")
        c = conn.cursor()

        try:
            c.execute("INSERT INTO users (name,email,password) VALUES (?,?,?)",
                      (name,email,password))
            conn.commit()
            return redirect('/login')
        except:
            return "Email already exists"

    return render_template("register.html")

@app.route('/login', methods=['GET','POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        conn = sqlite3.connect("users.db")
        c = conn.cursor()

        c.execute("SELECT * FROM users WHERE email=?", (email,))
        user = c.fetchone()

        if user and check_password_hash(user[3], password):
            session['user'] = user[1]
            return redirect('/dashboard')
        else:
            return "Invalid credentials"

    return render_template("login.html")

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect('/login')

@app.route('/')
def home():
    return redirect('/login')

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/login')
    return render_template("dashboard.html")

@app.route('/builder')
def builder():
    if 'user' not in session:
        return redirect('/login')
    return render_template("index.html")   # ye aapka resume builder file hai

@app.route('/interview')
def interview():
    if 'user' not in session:
        return redirect('/login')
    return render_template("interview.html")
    
# TEMPLATE MAP
# ==========================================================
def get_template_file(template):

    templates = {
        "simple": "simple_resume.html",
        "professional": "professional_resume.html",
        "premium": "premium_resume.html",
        "ats": "ats_resume.html",
        "minimal": "minimal_resume.html",
        "creative": "creative_resume.html",
        "developer": "developer_resume.html",
        "executive": "executive_resume.html",
        "dark": "Dark_Theme_resume.html",
        "dual_dark": "dual_dark_resume.html"
    }

    return templates.get(template, "professional_resume.html")

# ==========================================================
# SAFE FILE NAME
# ==========================================================
def safe_filename(name):

    name = name.strip()
    name = name.replace(" ", "_")
    name = re.sub(r'[^a-zA-Z0-9_]', '', name)

    if not name:
        name = "Resume"

    return name

# ==========================================================
# SEND EMAIL
# ==========================================================
def send_resume_email(user_email, user_name, pdf_path):

    try:

        with app.app_context():

            msg = Message(
                subject="Your Resume is Ready 🚀",
                recipients=[user_email]
            )

            msg.body = f"""
Hello {user_name},

Your Resume has been generated successfully.

Please find attached your Resume PDF.

Best Regards,
Resume Builder Team
"""

            with open(pdf_path, "rb") as f:

                msg.attach(
                    "Resume.pdf",
                    "application/pdf",
                    f.read()
                )

            mail.send(msg)
            print("✅ Email Sent Successfully")

    except Exception as e:

        print("❌ Email Error:", e)

# ==========================================================
# GENERATE
# ==========================================================


@app.route('/preview', methods=['POST'])
def preview():

    # -----------------------------
    # BASIC DATA
    # -----------------------------
    data = {
        "name": request.form.get("name", ""),
        "email": request.form.get("email", ""),
        "phone": request.form.get("phone", ""),
        "linkedin": request.form.get("linkedin", ""),
        "github": request.form.get("github", ""),
        "degree": request.form.get("degree", ""),
        "college": request.form.get("college", ""),
        "year": request.form.get("year", ""),
        "cgpa": request.form.get("cgpa", ""),
        "college12_name": request.form.get("college12_name", ""),
        "college12_year": request.form.get("college12_year", ""),
        "college12_percent": request.form.get("college12_percent", ""),
        "school_name": request.form.get("school_name", ""),
        "school_year": request.form.get("school_year", ""),
        "school_percent": request.form.get("school_percent", ""),
        "projects": request.form.get("projects", "")
    }

    # -----------------------------
    # SKILLS
    # -----------------------------
    skill_names = request.form.getlist("skills_name[]")
    skills = [{"name": s} for s in skill_names if s.strip()]

    # -----------------------------
    # ✅ IMPORTANT FIX (ADD THIS)
    # -----------------------------
    tools = request.form.get("tools", "")
    frameworks = request.form.get("frameworks", "")
    languages = request.form.get("languages", "")
    certifications = request.form.get("certifications", "")

    # -----------------------------
    # TEMPLATE
    # -----------------------------
    template = request.form.get("template", "professional")
    template_file = get_template_file(template)

    # -----------------------------
    # RENDER PREVIEW
    # -----------------------------
    return render_template(
        template_file,
        data=data,
        skills=skills,
        tools=tools,
        frameworks=frameworks,
        languages=languages,
        certifications=certifications,
        experiences=[]   # optional: 
    )

@app.route('/generate', methods=['POST'])
def generate_resume():

    try:

        # --------------------------------------------------
        # FORM DATA
        # --------------------------------------------------
        data = {
            "name": request.form.get("name", "").strip(),
            "email": request.form.get("email", "").strip(),
            "phone": request.form.get("phone", "").strip(),
            "linkedin": request.form.get("linkedin", "").strip(),
            "github": request.form.get("github", "").strip(),

            "degree": request.form.get("degree", "").strip(),
            "college": request.form.get("college", "").strip(),
            "year": request.form.get("year", "").strip(),
            "cgpa": request.form.get("cgpa", "").strip(),

            "school_name": request.form.get("school_name", "").strip(),
            "school_year": request.form.get("school_year", "").strip(),
            "school_percent": request.form.get("school_percent", "").strip(),

            "college12_name": request.form.get("college12_name", "").strip(),
            "college12_year": request.form.get("college12_year", "").strip(),
            "college12_percent": request.form.get("college12_percent", "").strip(),

            "projects": request.form.get("projects", "").strip()
        }

        # --------------------------------------------------
        # SKILLS
        # --------------------------------------------------
        skill_names = request.form.getlist("skills_name[]")
        skill_levels = request.form.getlist("skills_level[]")

        skills = []

        for i in range(len(skill_names)):

            if skill_names[i].strip():

                level = "90"

                if i < len(skill_levels):
                    level = skill_levels[i]

                skills.append({
                    "name": skill_names[i].strip(),
                    "level": level
                })

        # --------------------------------------------------
        # EXTRA
        # --------------------------------------------------
        tools = request.form.get("tools", "").strip()
        frameworks = request.form.get("frameworks", "").strip()
        languages = request.form.get("languages", "").strip()
        certifications = request.form.get("certifications", "").strip()

        # --------------------------------------------------
        # EXPERIENCE
        # --------------------------------------------------
        roles = request.form.getlist("job_role[]")
        companies = request.form.getlist("company[]")
        durations = request.form.getlist("duration[]")
        responsibilities = request.form.getlist("responsibilities[]")
        achievements = request.form.getlist("achievements[]")

        experiences = []

        for i in range(len(roles)):

            if roles[i].strip():

                experiences.append({
                    "role": roles[i].strip(),
                    "company": companies[i].strip() if i < len(companies) else "",
                    "duration": durations[i].strip() if i < len(durations) else "",
                    "responsibilities": responsibilities[i].strip() if i < len(responsibilities) else "",
                    "achievements": achievements[i].strip() if i < len(achievements) else ""
                })

        # --------------------------------------------------
        # TEMPLATE
        # --------------------------------------------------
        template = request.form.get("template", "professional")
        template_file = get_template_file(template)

        # --------------------------------------------------
        # RENDER HTML
        # --------------------------------------------------
        html = render_template(
            template_file,
            data=data,
            skills=skills,
            tools=tools,
            frameworks=frameworks,
            languages=languages,
            certifications=certifications,
            experiences=experiences
        )

        # --------------------------------------------------
        # FILE NAME
        # --------------------------------------------------
        safe_name = safe_filename(data["name"])
        stamp = datetime.now().strftime("%Y%m%d%H%M%S")

        pdf_name = f"{safe_name}_{stamp}.pdf"
        pdf_path = os.path.join(PDF_FOLDER, pdf_name)

        # --------------------------------------------------
        # CREATE PDF
        # --------------------------------------------------
        pdfkit.from_string(
           html,
           pdf_path,
           configuration=config if config else None,
           options=PDF_OPTIONS
           )
        # --------------------------------------------------
        # SEND EMAIL
        # --------------------------------------------------
        if data["email"]:

            threading.Thread(
                target=send_resume_email,
                args=(data["email"], data["name"], pdf_path),
                daemon=True
            ).start()

        # --------------------------------------------------
        # DOWNLOAD BUTTON
        # --------------------------------------------------
        button = f"""
<div style="text-align:center;margin:25px;">
<a href="/download/{pdf_name}"
style="
padding:14px 24px;
background:#111;
color:#fff;
text-decoration:none;
border-radius:8px;
font-weight:700;">
⬇ Download Resume PDF
</a>
</div>
"""

        popup = f"""
<script>
setTimeout(function(){{
alert("✅ Resume Generated Successfully! PDF Sent To {data['email']}");
}},500);
</script>
"""

        return html.replace("</body>", button + popup + "</body>")

    except Exception as e:

        return f"""
<h1 style='color:red;text-align:center;margin-top:100px;'>
❌ Error: {str(e)}
</h1>
"""

# ==========================================================
# DOWNLOAD
# ==========================================================
@app.route('/download/<filename>')
def download_file(filename):

    path = os.path.join(PDF_FOLDER, filename)

    return send_file(path, as_attachment=True)

# ==========================================================
# RUN
# ==========================================================
if __name__ == "__main__":
    app.run(debug=False)