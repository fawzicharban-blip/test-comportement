from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import sqlite3
import json
from collections import Counter

app = Flask(__name__)
app.secret_key = 'cle_secrete_presentation_pro_2026'

# معلومات الدخول ديالك (بدلهم باللي بغيتي)
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = '1234'

# 3 اختيارات فقط في التيست الأول
TEST1_LABELS = {
    "A": "العمل عن بُعد (Télétravail)",
    "B": "العمل في المكتب (بوحدو)",
    "C": "العمل في جماعة / مكان عام"
}

# التواصل والإقناع هي الأولى
SKILLS_LIST = [
    "التواصل والإقناع (Communication)",
    "القيادة والتأطير (Leadership)",
    "العمل الجماعي (Travail d'équipe)",
    "التنظيم وإدارة الوقت (Gestion du temps)",
    "حل المشاكل (Résolution de problèmes)",
    "التكيف والذكاء العاطفي (Adaptabilité)"
]

# أقصى عدد ممكن من النقاط لكل كفاءة في الـ 10 وضعيات ديال التيست 2
MAX_SKILL_POINTS = {
    "التواصل والإقناع (Communication)": 8,
    "القيادة والتأطير (Leadership)": 7,
    "العمل الجماعي (Travail d'équipe)": 8,
    "التنظيم وإدارة الوقت (Gestion du temps)": 7,
    "حل المشاكل (Résolution de problèmes)": 8,
    "التكيف والذكاء العاطفي (Adaptabilité)": 9
}

def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS responses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL,
            prenom TEXT NOT NULL,
            email TEXT NOT NULL,
            genre TEXT NOT NULL,
            test1_profile TEXT NOT NULL,
            top_skill TEXT NOT NULL,
            weak_skill TEXT NOT NULL,
            skill_percentages TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/submit', methods=['POST'])
def submit():
    data = request.json
    nom = data.get('nom', '').strip()
    prenom = data.get('prenom', '').strip()
    email = data.get('email', '').strip().lower()
    genre = data.get('genre')
    test1_answers = data.get('test1', [])
    skill_scores = data.get('skill_scores', {})

    t1_code = Counter(test1_answers).most_common(1)[0][0] if test1_answers else "A"
    t1_profile = TEST1_LABELS.get(t1_code, "العمل عن بُعد (Télétravail)")

    skill_percentages = {}
    for skill in SKILLS_LIST:
        score = skill_scores.get(skill, 0)
        max_pts = MAX_SKILL_POINTS.get(skill, 8)
        pct = round(min((score / max_pts) * 100, 100), 1)
        skill_percentages[skill] = pct

    top_skill = max(skill_percentages, key=skill_percentages.get)
    weak_skill = min(skill_percentages, key=skill_percentages.get)

    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('''
        INSERT INTO responses (nom, prenom, email, genre, test1_profile, top_skill, weak_skill, skill_percentages)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (nom, prenom, email, genre, t1_profile, top_skill, weak_skill, json.dumps(skill_percentages, ensure_ascii=False)))
    conn.commit()
    conn.close()

    return jsonify({
        "status": "success",
        "test1_result": t1_profile,
        "top_skill": top_skill,
        "weak_skill": weak_skill,
        "skill_percentages": skill_percentages
    })

@app.route('/result', methods=['GET', 'POST'])
def lookup_result():
    result = None
    percentages = None
    error = None
    if request.method == 'POST':
        nom = request.form.get('nom', '').strip()
        prenom = request.form.get('prenom', '').strip()
        email = request.form.get('email', '').strip().lower()

        conn = sqlite3.connect('database.db')
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('''
            SELECT * FROM responses
            WHERE LOWER(TRIM(nom)) = LOWER(?)
              AND LOWER(TRIM(prenom)) = LOWER(?)
              AND LOWER(TRIM(email)) = LOWER(?)
            ORDER BY created_at DESC LIMIT 1
        ''', (nom, prenom, email))
        result = c.fetchone()
        conn.close()

        if result:
            percentages = json.loads(result['skill_percentages'])
        else:
            error = "لم يتم العثور على أي نتيجة مطابقة لهذه المعلومات. تأكد من الاسم والبريد الإلكتروني."

    return render_template('result.html', result=result, percentages=percentages, error=error)

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            return redirect(url_for('admin'))
        else:
            error = "اسم المستخدم أو كلمة المرور غير صحيحة!"
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('index'))

@app.route('/admin')
def admin():
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))

    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT * FROM responses ORDER BY created_at DESC')
    rows = c.fetchall()
    conn.close()

    total = len(rows)
    hommes = sum(1 for r in rows if r['genre'] == 'ذكر')
    femmes = sum(1 for r in rows if r['genre'] == 'أنثى')

    t1_stats = {label: {"ذكر": 0, "أنثى": 0} for label in TEST1_LABELS.values()}
    t1_totals = {label: 0 for label in TEST1_LABELS.values()}

    sum_all = {s: 0.0 for s in SKILLS_LIST}
    sum_h = {s: 0.0 for s in SKILLS_LIST}
    sum_f = {s: 0.0 for s in SKILLS_LIST}

    for r in rows:
        g = r['genre']
        if r['test1_profile'] in t1_stats:
            t1_totals[r['test1_profile']] += 1
            if g in t1_stats[r['test1_profile']]:
                t1_stats[r['test1_profile']][g] += 1

        pcts = json.loads(r['skill_percentages'])
        for s in SKILLS_LIST:
            val = pcts.get(s, 0)
            sum_all[s] += val
            if g == 'ذكر':
                sum_h[s] += val
            elif g == 'أنثى':
                sum_f[s] += val

    avg_skills = {
        s: {
            "total": round(sum_all[s] / total, 1) if total > 0 else 0,
            "ذكر": round(sum_h[s] / hommes, 1) if hommes > 0 else 0,
            "أنثى": round(sum_f[s] / femmes, 1) if femmes > 0 else 0
        } for s in SKILLS_LIST
    }

    return render_template('admin.html',
                           rows=rows,
                           total=total,
                           hommes=hommes,
                           femmes=femmes,
                           t1_stats=t1_stats,
                           t1_totals=t1_totals,
                           avg_skills=avg_skills)


init_db()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)
