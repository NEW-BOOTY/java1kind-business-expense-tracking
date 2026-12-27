# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""Tests for Business Expense Tracking Platform (J1K-MS-BET-009)"""
import sys, os, pytest
from decimal import Decimal, ROUND_HALF_UP
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

@pytest.fixture
def app():
    import sys as _sys
    _sys.modules.pop('app', None)
    os.environ['DATABASE_URL'] = 'sqlite://'
    from app import create_app, db
    application = create_app(testing=True)
    with application.app_context(): db.create_all(); yield application; db.drop_all()

@pytest.fixture
def client(app): return app.test_client()

@pytest.fixture
def auth_client(app, client):
    from app import db, User
    with app.app_context(): u=User(username='admin',email='admin@test.com'); u.set_password('pass123'); db.session.add(u); db.session.commit()
    client.post('/login', data={'username':'admin','password':'pass123'}); return client

def test_app_creates(app): assert app is not None
def test_db_init(app):
    from app import User
    with app.app_context(): assert User.query.count() == 0
def test_login_200(client, app):
    from app import db, User
    with app.app_context(): u=User(username='a',email='a@a.com'); u.set_password('p'); db.session.add(u); db.session.commit()
    assert client.get('/login').status_code == 200
def test_setup_200(client): assert client.get('/setup').status_code == 200
def test_first_run_redirect(client):
    r=client.get('/', follow_redirects=False); assert r.status_code in (301,302) and b'setup' in r.headers.get('Location','').encode()
def test_create_admin(client, app):
    client.post('/setup', data={'username':'admin','email':'a@a.com','password':'pass1234'}, follow_redirects=True)
    from app import User
    with app.app_context(): assert User.query.count() == 1
def test_authenticate(client, app):
    from app import db, User
    with app.app_context(): u=User(username='admin',email='admin@test.com'); u.set_password('pass'); db.session.add(u); db.session.commit()
    assert client.post('/login', data={'username':'admin','password':'pass'}, follow_redirects=True).status_code == 200
def test_dashboard_requires_auth(client): assert client.get('/', follow_redirects=False).status_code in (301,302)
def test_log_expense(auth_client, app):
    auth_client.post('/expenses', data={'description':'Lunch','amount':'24.99','expense_date':'2026-01-15'}, follow_redirects=True)
    from app import Expense
    with app.app_context():
        exp=Expense.query.filter_by(description='Lunch').first()
        assert exp and Decimal(str(exp.amount)) == Decimal('24.99')
def test_decimal_precision(app):
    from app import db, User, Expense
    with app.app_context():
        u=User(username='u',email='u@u.com'); u.set_password('p'); db.session.add(u); db.session.commit()
        for a in [Decimal('10.10'),Decimal('20.20'),Decimal('30.30')]:
            db.session.add(Expense(user_id=u.id,description='t',amount=a))
        db.session.commit()
        total=sum(Decimal(str(e.amount)) for e in Expense.query.filter_by(user_id=u.id).all())
        assert total == Decimal('60.60')
def test_add_category(auth_client, app):
    auth_client.post('/categories', data={'name':'Travel'}, follow_redirects=True)
    from app import Category
    with app.app_context(): assert Category.query.filter_by(name='Travel').count() == 1
def test_add_project(auth_client, app):
    auth_client.post('/projects', data={'name':'Alpha','code':'ALPHA'}, follow_redirects=True)
    from app import Project
    with app.app_context(): assert Project.query.filter_by(code='ALPHA').count() == 1
def test_csv_export(auth_client, app):
    from app import db, Expense, User
    with app.app_context():
        u=User.query.first(); db.session.add(Expense(user_id=u.id,description='Office',amount=Decimal('45.00'))); db.session.commit()
    r=auth_client.get('/expenses/export'); assert r.status_code==200 and b'Date' in r.data
def test_data_persists(app):
    from app import db, Expense, User
    with app.app_context():
        u=User(username='p',email='p@p.com'); u.set_password('x'); db.session.add(u); db.session.commit()
        e=Expense(user_id=u.id,description='Persist',amount=Decimal('99.99')); db.session.add(e); db.session.commit(); eid=e.id
    with app.app_context(): assert db.session.get(Expense, eid).description == 'Persist'

def test_invalid_expense_rejected(auth_client, app):
    from app import Expense
    for data in [{'description':'X','amount':'abc'},{'description':'X','amount':'-5'},
                 {'description':'X','amount':'0'},{'description':'X','amount':'5','expense_date':'not-a-date'},
                 {'description':'X','amount':'5','category_id':'9999'}]:
        assert auth_client.post('/expenses', data=data).status_code == 200
    with app.app_context(): assert Expense.query.count() == 0

def test_csv_formula_injection_neutralized(auth_client, app):
    from app import db, Expense, User
    with app.app_context():
        u=User.query.first(); db.session.add(Expense(user_id=u.id,description='=SUM(A1:A9)',amount=Decimal('1.00'))); db.session.commit()
    r=auth_client.get('/expenses/export')
    assert b"'=SUM" in r.data and b"\n=SUM" not in r.data

def test_weak_setup_password_rejected(client, app):
    client.post('/setup', data={'username':'admin','email':'a@a.com','password':'p'})
    from app import User
    with app.app_context(): assert User.query.count() == 0

def test_csrf_enforced(app):
    app.config['WTF_CSRF_ENABLED']=True
    c=app.test_client()
    assert c.post('/setup', data={'username':'a','email':'a@a.com','password':'pass1234'}).status_code == 400
# Copyright © 2026 Devin B. Royal. All Rights Reserved.
