import os, re, secrets
from pathlib import Path
from datetime import date
from functools import wraps
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort, g
from werkzeug.security import generate_password_hash, check_password_hash
from pymysql.err import IntegrityError, OperationalError
from backend.db import query, execute, close_db

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')
app = Flask(__name__, template_folder=str(ROOT/'frontend/templates'), static_folder=str(ROOT/'frontend/static'))
app.config.update(SECRET_KEY=os.getenv('SECRET_KEY'), SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax', MAX_CONTENT_LENGTH=128*1024)
if not app.secret_key or app.secret_key == 'replace_with_random_secret':
    raise RuntimeError('Set SECRET_KEY in .env before starting Flask.')
app.teardown_appcontext(close_db)

@app.before_request
def protect():
    if 'csrf' not in session:
        session['csrf'] = secrets.token_hex(32)
    if request.method == 'POST' and not secrets.compare_digest(session['csrf'], request.form.get('csrf','')):
        abort(400, 'Invalid form token. Reload the page and try again.')



@app.errorhandler(OperationalError)
def database_error(error):
    app.logger.exception('Database connection or operation failed')
    return 'Database unavailable. Check MySQL, schema and .env settings.', 503



def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get('user_id'):
            return redirect(url_for('sign_in'))
        g.user = query('SELECT * FROM users WHERE user_id=%s', (session['user_id'],), one=True)
        if not g.user:
            session.clear()
            return redirect(url_for('sign_in'))
        return fn(*args, **kwargs)
    return wrapped



def field(name):
    return request.form.get(name, '').strip()



def account_fields():
    name, email = field('name'), field('email').lower()
    if not name or len(name)>150 or len(email)>254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
        raise ValueError('Enter a valid name and email address.')
    return name, email



def password_fields(name='password'):
    password = request.form.get(name,'')
    if not 8 <= len(password) <= 128 or password != request.form.get('confirm_password'):
        raise ValueError('Passwords must match and contain 8–128 characters.')
    return password



@app.get('/')
def home():
    return render_template('index.html')



@app.route('/sign-up', methods=['GET','POST'])
def sign_up():
    if request.method == 'POST':
        try:
            name,email = account_fields()
            password = password_fields()
            execute('INSERT INTO users (name,email,password_hash) VALUES (%s,%s,%s)',(name,email,generate_password_hash(password)))
            flash('Account created. Please sign in.','success')
            return redirect(url_for('sign_in'))
        except ValueError as e: flash(str(e),'danger')
        except IntegrityError: flash('Email already registered.','danger')
    return render_template('sign-up.html')



@app.route('/sign-in', methods=['GET','POST'])
def sign_in():
    if request.method == 'POST':
        user = query('SELECT * FROM users WHERE email=%s',(field('email').lower(),),one=True)
        if user and check_password_hash(user['password_hash'],request.form.get('password','')):
            session.clear()
            session['user_id'] = user['user_id']
            return redirect(url_for('dashboard'))
        flash('Invalid email or password.','danger')
    return render_template('sign-in.html')



@app.post('/sign-out')
def sign_out():
    session.clear()
    return redirect(url_for('home'))



@app.get('/dashboard')
@login_required
def dashboard():
    tasks = query('SELECT * FROM assignments WHERE user_id=%s AND date_due >= %s ORDER BY date_due, assignment_id LIMIT 10',(g.user['user_id'],date.today()))
    return render_template('dashboard.html',tasks=tasks)



@app.get('/tasks')
@login_required
def task_list():
    uid=g.user['user_id']
    search=request.args.get('search','').strip()[:150]
    course=request.args.get('course','')[:100]
    sorts={'Due date (soonest)':'date_due ASC','Due date (latest)':'date_due DESC','Course':'course ASC','Assignment name':'assignment_name ASC'}
    sort=request.args.get('sort','Due date (soonest)')
    if sort not in sorts: sort='Due date (soonest)'
    sql='SELECT * FROM assignments WHERE user_id=%s'
    params=[uid]
    if search:
        sql+=' AND LOCATE(%s, assignment_name)>0'; params.append(search)
    if course:
        sql+=' AND course=%s'; params.append(course)
    tasks=query(sql+' ORDER BY '+sorts[sort]+', assignment_id',params)
    courses=query('SELECT DISTINCT course FROM assignments WHERE user_id=%s ORDER BY course',(uid,))
    return render_template('task-list.html',tasks=tasks,courses=courses,search=search,course=course,sort=sort,sorts=sorts, today=date.today())



FIELDS=('assignment_name','course','point_total','date_added','date_assigned','date_due','description')
def task_values():
    name,course,description=field('assignment_name'),field('course'),field('description')
    if not name or len(name)>150 or not course or len(course)>100 or len(description)>5000:
        raise ValueError('Enter a valid assignment name, course and description.')
    try:
        points=int(field('point_total'))
        if not 0<=points<=2147483647: raise ValueError()
        added=date.fromisoformat(field('date_added'))
        assigned=date.fromisoformat(field('date_assigned')) if field('date_assigned') else None
        due=date.fromisoformat(field('date_due'))
    except ValueError: raise ValueError('Enter valid dates and a nonnegative whole-number point total.')
    if assigned and assigned>due: raise ValueError('Date assigned cannot be after the due date.')
    return name,course,points,added,assigned,due,description



def owned_task(task_id):
    task=query('SELECT * FROM assignments WHERE assignment_id=%s AND user_id=%s',(task_id,g.user['user_id']),one=True)
    if not task: abort(404)
    return task



@app.route('/tasks/add', methods=['GET','POST'])
@login_required
def add_task():
    return task_form()



@app.route('/tasks/<int:task_id>/edit', methods=['GET','POST'])
@login_required
def edit_task(task_id):
    return task_form(owned_task(task_id))



def task_form(task=None):
    editing=task is not None
    task_id=task['assignment_id'] if editing else None
    if request.method=='POST':
        try:
            values=task_values()
            if editing:
                execute('UPDATE assignments SET '+', '.join(f'{f}=%s' for f in FIELDS)+' WHERE assignment_id=%s AND user_id=%s',(*values,task_id,g.user['user_id']))
            else:
                execute('INSERT INTO assignments (user_id,'+','.join(FIELDS)+') VALUES (%s,%s,%s,%s,%s,%s,%s,%s)',(g.user['user_id'],*values))
            flash('Assignment saved.','success')
            return redirect(url_for('task_list'))
        except ValueError as e: flash(str(e),'danger')
        task=request.form
    return render_template('add-task.html',task=task or {'date_added':date.today()},editing=editing,task_id=task_id)



@app.post('/tasks/<int:task_id>/delete')
@login_required
def delete_task(task_id):
    owned_task(task_id)
    execute('DELETE FROM assignments WHERE assignment_id=%s AND user_id=%s',(task_id,g.user['user_id']))
    flash('Assignment deleted.','success')
    return redirect(url_for('task_list'))



@app.route('/profile', methods=['GET','POST'])
@login_required
def profile():
    if request.method=='POST':
        try:
            name,email=account_fields()
            execute('UPDATE users SET name=%s,email=%s WHERE user_id=%s',(name,email,g.user['user_id']))
            flash('Profile updated.','success')
            return redirect(url_for('profile'))
        except ValueError as e: flash(str(e),'danger')
        except IntegrityError: flash('Email already in use.','danger')
    return render_template('profile.html',user=g.user)



@app.post('/profile/password')
@login_required
def change_password():
    try:
        if not check_password_hash(g.user['password_hash'],request.form.get('current_password','')):
            raise ValueError('Current password is incorrect.')
        password=password_fields('new_password')
        execute('UPDATE users SET password_hash=%s WHERE user_id=%s',(generate_password_hash(password),g.user['user_id']))
        flash('Password updated.','success')
    except ValueError as e: flash(str(e),'danger')
    return redirect(url_for('profile'))

if __name__=='__main__':
    app.run()
