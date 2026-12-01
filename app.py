from flask import Flask, render_template, request, redirect, url_for, session, abort
import sqlite3
import secrets
from datetime import date

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)


# Connect to the SQLite database
def get_db_connection():
    conn = sqlite3.connect('hw13.db')
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


# Require login before accessing other pages
@app.before_request
def require_login():
    if request.endpoint not in ('login', 'static'):
        if not session.get('logged_in'):
            return redirect(url_for('login'))


# Teacher login
@app.route('/login', methods=['GET', 'POST'])
def login():
    error = session.pop('login_error', None)

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if username == 'admin' and password == 'password':
            session['logged_in'] = True
            return redirect(url_for('dashboard'))

        session['login_error'] = 'Invalid username or password.'
        return redirect(url_for('login'))

    return render_template('login.html', error=error)


# Teacher logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# Display students and quizzes
@app.route('/')
@app.route('/dashboard')
def dashboard():
    conn = get_db_connection()
    students = conn.execute('SELECT * FROM students').fetchall()
    quizzes = conn.execute('SELECT * FROM quizzes').fetchall()
    conn.close()

    return render_template('dashboard.html',
                           students=students,
                           quizzes=quizzes)


# Add a student
@app.route('/student/add', methods=['GET', 'POST'])
def add_student():
    error = None

    if request.method == 'POST':
        first_name = request.form['first_name'].strip()
        last_name = request.form['last_name'].strip()

        if not first_name or not last_name:
            error = 'Please enter both names.'
        else:
            conn = get_db_connection()

            try:
                conn.execute(
                    'INSERT INTO students (first_name, last_name) VALUES (?, ?)',
                    (first_name, last_name)
                )
                conn.commit()
                return redirect(url_for('dashboard'))

            except sqlite3.Error:
                error = 'Unable to add student.'

            finally:
                conn.close()

    return render_template('add_student.html', error=error)


# Add a quiz
@app.route('/quiz/add', methods=['GET', 'POST'])
def add_quiz():
    error = None

    if request.method == 'POST':
        subject = request.form['subject'].strip()
        quiz_date = request.form['quiz_date']

        try:
            num_questions = int(request.form['num_questions'])
            date.fromisoformat(quiz_date)

            if not subject or num_questions < 1:
                raise ValueError

            conn = get_db_connection()

            try:
                conn.execute(
                    'INSERT INTO quizzes (subject, num_questions, quiz_date) VALUES (?, ?, ?)',
                    (subject, num_questions, quiz_date)
                )
                conn.commit()
                return redirect(url_for('dashboard'))

            finally:
                conn.close()

        except ValueError:
            error = 'Please enter valid quiz information.'

        except sqlite3.Error:
            error = 'Unable to add quiz.'

    return render_template('add_quiz.html', error=error)


# Add a quiz result
@app.route('/results/add', methods=['GET', 'POST'])
def add_result():
    error = None
    conn = get_db_connection()

    try:
        if request.method == 'POST':
            try:
                student_id = int(request.form.get('student_id', ''))
                quiz_id = int(request.form.get('quiz_id', ''))
                score = int(request.form['score'])

                if score < 0 or score > 100:
                    raise ValueError

                conn.execute(
                    'INSERT INTO results (student_id, quiz_id, score) VALUES (?, ?, ?)',
                    (student_id, quiz_id, score)
                )
                conn.commit()

                return redirect(url_for('dashboard'))

            except ValueError:
                error = 'Select a student and quiz and enter a score between 0 and 100.'

            except sqlite3.Error:
                error = 'Unable to add quiz result.'

        students = conn.execute('SELECT * FROM students').fetchall()
        quizzes = conn.execute('SELECT * FROM quizzes').fetchall()

        return render_template('add_result.html',
                               students=students,
                               quizzes=quizzes,
                               error=error)

    finally:
        conn.close()


# View a student's quiz results
@app.route('/student/<int:student_id>')
def student_results(student_id):
    conn = get_db_connection()

    student = conn.execute(
        'SELECT * FROM students WHERE id = ?',
        (student_id,)
    ).fetchone()

    results = conn.execute('''
        SELECT quizzes.id AS quiz_id,
               quizzes.subject,
               quizzes.quiz_date,
               quizzes.num_questions,
               results.score
        FROM results
        JOIN quizzes ON results.quiz_id = quizzes.id
        WHERE results.student_id = ?
    ''', (student_id,)).fetchall()

    conn.close()

    if student is None:
        abort(404)

    return render_template('student_results.html',
                           student=student,
                           results=results)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
    