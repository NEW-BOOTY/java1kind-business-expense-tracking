# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""JAVA1KIND™ Business Expense Tracking Platform | J1K-MS-BET-009 | v1.0.0"""
import os, secrets
from pathlib import Path
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date, timezone, timedelta
from flask_wtf.csrf import CSRFProtect
from sqlalchemy.exc import IntegrityError

def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)

DATA_DIR = Path(os.environ.get('DATA_DIR', Path.home() / '.java1kind' / 'J1K-MS-BET-009'))
DATA_DIR.mkdir(parents=True, exist_ok=True)
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', secrets.token_hex(32))
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', f'sqlite:///{DATA_DIR}/app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['BRAND_NAME'] = os.environ.get('BRAND_NAME', 'Expense Tracker')
app.config['WTF_CSRF_TIME_LIMIT'] = None
db = SQLAlchemy(app); login_manager = LoginManager(app); login_manager.login_view = 'login'
csrf = CSRFProtect(app)

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default='user')
    created_at = db.Column(db.DateTime, default=_utcnow)
    def set_password(self, p): self.password_hash = generate_password_hash(p)
    def check_password(self, p): return check_password_hash(self.password_hash, p)


import csv, io
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from flask import Response

class Category(db.Model):
    __tablename__ = 'categories'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)

class Project(db.Model):
    __tablename__ = 'projects'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    code = db.Column(db.String(50), unique=True)
    is_active = db.Column(db.Boolean, default=True)

class Expense(db.Model):
    __tablename__ = 'expenses'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    amount = db.Column(db.Numeric(12,2), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'))
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'))
    expense_date = db.Column(db.Date, default=date.today)
    receipt_note = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=_utcnow)

class Receipt(db.Model):
    __tablename__ = 'receipts'
    id = db.Column(db.Integer, primary_key=True)
    expense_id = db.Column(db.Integer, db.ForeignKey('expenses.id'))
    filename = db.Column(db.String(200))
    notes = db.Column(db.Text)
    uploaded_at = db.Column(db.DateTime, default=_utcnow)


@login_manager.user_loader
def load_user(uid): return db.session.get(User, int(uid))
def first_run(): return User.query.count() == 0

@app.before_request
def check_setup():
    if request.endpoint in ('setup','static'): return
    if first_run(): return redirect(url_for('setup'))

@app.route('/setup', methods=['GET','POST'])
def setup():
    if not first_run(): return redirect(url_for('dashboard'))
    if request.method == 'POST':
        u,e,p = request.form.get('username','').strip(), request.form.get('email','').strip(), request.form.get('password','')
        if not (u and '@' in e and len(p) >= 8): flash('Username, a valid email, and a password of at least 8 characters are required.','error'); return render_template('setup.html', brand=app.config['BRAND_NAME'])
        user=User(username=u,email=e,role='admin'); user.set_password(p); db.session.add(user); db.session.commit()
        flash('Admin created.','success'); return redirect(url_for('login'))
    return render_template('setup.html', brand=app.config['BRAND_NAME'])

@app.route('/login', methods=['GET','POST'])
def login():
    if current_user.is_authenticated: return redirect(url_for('dashboard'))
    if request.method == 'POST':
        user=User.query.filter_by(username=request.form.get('username','').strip()).first()
        if user and user.check_password(request.form.get('password','')): login_user(user); return redirect(url_for('dashboard'))
        flash('Invalid credentials.','error')
    return render_template('login.html', brand=app.config['BRAND_NAME'])

@app.route('/logout')
@login_required
def logout(): logout_user(); return redirect(url_for('login'))


@app.route('/')
@login_required
def dashboard():
    total_exp = Expense.query.filter_by(user_id=current_user.id).count()
    raw = db.session.query(db.func.sum(Expense.amount)).filter_by(user_id=current_user.id).scalar() or 0
    total_amt = Decimal(str(raw)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    today = date.today()
    m_raw = db.session.query(db.func.sum(Expense.amount)).filter(
        Expense.user_id==current_user.id,
        db.func.strftime('%Y-%m', Expense.expense_date)==today.strftime('%Y-%m')
    ).scalar() or 0
    this_month = Decimal(str(m_raw)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    stats = dict(total=total_exp, total_amt=total_amt, this_month=this_month,
                 categories=Category.query.count(), projects=Project.query.filter_by(is_active=True).count())
    recent = Expense.query.filter_by(user_id=current_user.id).order_by(Expense.created_at.desc()).limit(5).all()
    return render_template('dashboard.html', brand=app.config['BRAND_NAME'], stats=stats, recent=recent)

@app.route('/expenses', methods=['GET','POST'])
@login_required
def expenses():
    if request.method == 'POST':
        amt, desc = request.form.get('amount','').strip(), request.form.get('description','').strip()
        try:
            amount = Decimal(amt).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            if not desc or amount <= 0: raise InvalidOperation
            cat_id = int(request.form['category_id']) if request.form.get('category_id') else None
            proj_id = int(request.form['project_id']) if request.form.get('project_id') else None
            if cat_id is not None and db.session.get(Category, cat_id) is None: raise ValueError('category')
            if proj_id is not None and db.session.get(Project, proj_id) is None: raise ValueError('project')
            d = request.form.get('expense_date','')
            exp_date = datetime.strptime(d,'%Y-%m-%d').date() if d else date.today()
        except (InvalidOperation, ValueError):
            flash('Enter a description, a positive amount, a valid date, and an existing category/project.','error')
        else:
            db.session.add(Expense(user_id=current_user.id, amount=amount, description=desc,
                                   category_id=cat_id, project_id=proj_id, expense_date=exp_date,
                                   receipt_note=request.form.get('receipt_note','').strip()))
            db.session.commit(); flash('Expense logged.','success')
    return render_template('expenses.html', brand=app.config['BRAND_NAME'],
                           expenses=Expense.query.filter_by(user_id=current_user.id).order_by(Expense.expense_date.desc()).all(),
                           categories=Category.query.all(), projects=Project.query.filter_by(is_active=True).all())

@app.route('/expenses/export')
@login_required
def export_expenses():
    out = io.StringIO(); w = csv.writer(out)
    w.writerow(['Date','Description','Amount','Receipt Note'])
    def safe(v):
        s = '' if v is None else str(v)
        return "'" + s if s[:1] in ('=', '+', '-', '@', '\t', '\r') else s
    for e in Expense.query.filter_by(user_id=current_user.id).order_by(Expense.expense_date.desc()).all():
        w.writerow([e.expense_date, safe(e.description), e.amount, safe(e.receipt_note or '')])
    out.seek(0)
    return Response(out.getvalue(), mimetype='text/csv', headers={'Content-Disposition': 'attachment; filename=expenses.csv'})

@app.route('/categories', methods=['GET','POST'])
@login_required
def categories():
    if request.method == 'POST':
        n = request.form.get('name','').strip()
        if n:
            db.session.add(Category(name=n))
            try: db.session.commit(); flash('Added.','success')
            except IntegrityError: db.session.rollback(); flash('Already exists.','error')
    return render_template('categories.html', brand=app.config['BRAND_NAME'], categories=Category.query.all())

@app.route('/projects', methods=['GET','POST'])
@login_required
def projects():
    if request.method == 'POST':
        n = request.form.get('name','').strip()
        if n:
            code = request.form.get('code','').strip() or None
            db.session.add(Project(name=n, code=code))
            try: db.session.commit(); flash('Added.','success')
            except IntegrityError: db.session.rollback(); flash('Code exists.','error')
    return render_template('projects.html', brand=app.config['BRAND_NAME'], projects=Project.query.all())


def create_app(testing=False):
    if testing: app.config.update(TESTING=True, SQLALCHEMY_DATABASE_URI='sqlite:///:memory:', WTF_CSRF_ENABLED=False)
    with app.app_context(): db.create_all()
    return app

if __name__ == '__main__':
    with app.app_context(): db.create_all()
    app.run(host=os.environ.get('HOST','127.0.0.1'), port=int(os.environ.get('PORT',5109)), debug=False)
# Copyright © 2026 Devin B. Royal. All Rights Reserved.
