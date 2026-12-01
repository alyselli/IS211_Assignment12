from flask import Flask, render_template, request, redirect, url_for
import sqlite3

app = Flask(__name__)


# Connect to the database
def get_db_connection():
    conn = sqlite3.connect('students.db')
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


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
    if request.method == 'POST':
        first_name = request.form['first_name']
        last_name = request.form['last_name']

        conn = get_db_connection()
        conn.execute(
            'INSERT INTO students (first_name, last_name) VALUES (?, ?)',
            (first_name, last_name)
        )
        conn.commit()
        conn.close()

        return redirect(url_for('dashboard'))

    return render_template('add_student.html')


# Add a quiz
@app.route('/quiz/add', methods=['GET', 'POST'])
def add_quiz():
    if request.method == 'POST':
        subject = request.form['subject']
        num_questions = request.form['num_questions']
        quiz_date = request.form['quiz_date']

        conn = get_db_connection()
        conn.execute(
            'INSERT INTO quizzes (subject, num_questions, quiz_date) VALUES (?, ?, ?)',
            (subject, num_questions, quiz_date)
        )
        conn.commit()
        conn.close()

        return redirect(url_for('dashboard'))

    return render_template('add_quiz.html')


# Add a quiz result
@app.route('/results/add', methods=['GET', 'POST'])
def add_result():
    conn = get_db_connection()

    if request.method == 'POST':
        student_id = request.form['student_id']
        quiz_id = request.form['quiz_id']
        score = request.form['score']

        conn.execute(
            'INSERT INTO results (student_id, quiz_id, score) VALUES (?, ?, ?)',
            (student_id, quiz_id, score)
        )
        conn.commit()
        conn.close()

        return redirect(url_for('dashboard'))

    students = conn.execute('SELECT * FROM students').fetchall()
    quizzes = conn.execute('SELECT * FROM quizzes').fetchall()
    conn.close()

    return render_template('add_result.html',
                           students=students,
                           quizzes=quizzes)


# View a student's quiz results
@app.route('/student/<int:student_id>')
def student_results(student_id):
    conn = get_db_connection()

    student = conn.execute(
        'SELECT * FROM students WHERE id = ?',
        (student_id,)
    ).fetchone()

    results = conn.execute('''
        SELECT quizzes.subject, quizzes.quiz_date,
               quizzes.num_questions, results.score
        FROM results
        JOIN quizzes ON results.quiz_id = quizzes.id
        WHERE results.student_id = ?
    ''', (student_id,)).fetchall()

    conn.close()

    return render_template('student_results.html',
                           student=student,
                           results=results)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
    