import os
import io
from flask import Flask, render_template, request, redirect, url_for, send_file, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, UserMixin, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import pandas as pd

app = Flask(__name__)
# Use Render DATABASE_URL if provided, otherwise SQLite for local testing
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///dev.db')
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'devkey')

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

class Dealer(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False) # 'admin' or 'dealer'

    def set_password(self, pwd):
        self.password_hash = generate_password_hash(pwd)

    def check_password(self, pwd):
        return check_password_hash(self.password_hash, pwd)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(120))
    brand = db.Column(db.String(120))
    sku = db.Column(db.String(120), index=True)
    is_live = db.Column(db.Boolean, default=True, index=True)
    rrp = db.Column(db.Float)
    country_of_origin = db.Column(db.String(120))
    description = db.Column(db.String(255))

@login_manager.user_loader
def load_user(user_id):
    return Dealer.query.get(int(user_id))

@app.before_first_request
def init_db():
    # create tables
    db.create_all()

    # seed dealers if none exist
    if Dealer.query.first() is None:
        admin = Dealer(username='admin', role='admin')
        admin.set_password('admin123')
        dealer = Dealer(username='dealer_test', role='dealer')
        dealer.set_password('dealer123')
        db.session.add_all([admin, dealer])
        print('Seeded admin and dealer accounts')

    # seed products if none exist
    if Product.query.first() is None:
        sample_products = [
            {'category':'Chairs','brand':'HAG','sku':'HAG-001','is_live':True,'rrp':299.99,'country_of_origin':'UK','description':'HAG Futu - Black'},
            {'category':'Chairs','brand':'HAG','sku':'HAG-002','is_live':True,'rrp':349.00,'country_of_origin':'SE','description':'HAG Capisco - Grey'},
            {'category':'Desks','brand':'Dataflex','sku':'DFX-101','is_live':True,'rrp':199.00,'country_of_origin':'NL','description':'Dataflex Monitor Arm'},
            {'category':'Desks','brand':'Dataflex','sku':'DFX-102','is_live':False,'rrp':149.00,'country_of_origin':'NL','description':'Dataflex Keyboard Tray'},
            {'category':'Seating','brand':'OE Seating','sku':'OE-900','is_live':True,'rrp':429.00,'country_of_origin':'UK','description':'OE Seating Executive'},
            {'category':'Seating','brand':'OE Seating','sku':'OE-901','is_live':True,'rrp':259.50,'country_of_origin':'UK','description':'OE Seating Compact'},
            {'category':'Accessories','brand':'HAG','sku':'HAG-ACC1','is_live':True,'rrp':19.99,'country_of_origin':'CN','description':'HAG Replacement Glide'},
            {'category':'Accessories','brand':'Dataflex','sku':'DFX-ACC2','is_live':True,'rrp':24.99,'country_of_origin':'CN','description':'Cable Management Kit'},
            {'category':'Chairs','brand':'HAG','sku':'HAG-003','is_live':False,'rrp':499.00,'country_of_origin':'SE','description':'HAG Ambassador'},
            {'category':'Desks','brand':'OE Seating','sku':'OE-300','is_live':True,'rrp':599.00,'country_of_origin':'UK','description':'OE Sit-Stand Desk'},
            {'category':'Accessories','brand':'Dataflex','sku':'DFX-ACC3','is_live':True,'rrp':9.99,'country_of_origin':'CN','description':'Mousepad'},
            {'category':'Chairs','brand':'HAG','sku':'HAG-004','is_live':True,'rrp':329.00,'country_of_origin':'SE','description':'HAG Ergonomic Pro'},
            {'category':'Seating','brand':'OE Seating','sku':'OE-902','is_live':False,'rrp':179.00,'country_of_origin':'UK','description':'OE Task Stool'},
            {'category':'Desks','brand':'Dataflex','sku':'DFX-103','is_live':True,'rrp':299.00,'country_of_origin':'NL','description':'Dataflex Sit-Stand Converter'},
            {'category':'Accessories','brand':'OE Seating','sku':'OE-ACC5','is_live':True,'rrp':12.50,'country_of_origin':'UK','description':'OE Cable Clip'},
            {'category':'Chairs','brand':'Dataflex','sku':'DFX-CHA1','is_live':True,'rrp':219.99,'country_of_origin':'NL','description':'Dataflex Office Chair'},
        ]
        for p in sample_products:
            prod = Product(**p)
            db.session.add(prod)
        print('Seeded sample products')

    db.session.commit()

@app.route('/')
@login_required
def index():
    # basic filters
    category = request.args.get('category', type=str)
    brand = request.args.get('brand', type=str)
    sku = request.args.get('sku', type=str)
    is_live = request.args.get('is_live', type=str)

    q = Product.query
    if category:
        q = q.filter(Product.category.ilike(f'%{category}%'))
    if brand:
        q = q.filter(Product.brand.ilike(f'%{brand}%'))
    if sku:
        q = q.filter(Product.sku.ilike(f'%{sku}%'))
    if is_live is not None and is_live != '':
        q = q.filter(Product.is_live == (is_live.lower() == 'true'))

    products = q.all()
    brands = [b[0] for b in db.session.query(Product.brand).distinct().all()]
    categories = [c[0] for c in db.session.query(Product.category).distinct().all()]
    return render_template('index.html', products=products, brands=brands, categories=categories)

@app.route('/export')
@login_required
def export():
    if current_user.role != 'admin':
        flash('Not authorised')
        return redirect(url_for('index'))
    # export current filtered view if params present, otherwise all
    category = request.args.get('category', type=str)
    brand = request.args.get('brand', type=str)
    sku = request.args.get('sku', type=str)
    is_live = request.args.get('is_live', type=str)

    q = Product.query
    if category:
        q = q.filter(Product.category.ilike(f'%{category}%'))
    if brand:
        q = q.filter(Product.brand.ilike(f'%{brand}%'))
    if sku:
        q = q.filter(Product.sku.ilike(f'%{sku}%'))
    if is_live is not None and is_live != '':
        q = q.filter(Product.is_live == (is_live.lower() == 'true'))

    products = q.all()
    data = [{
        'Category': p.category,
        'Brand': p.brand,
        'SKU': p.sku,
        'Is Live': p.is_live,
        'RRP (GBP)': p.rrp,
        'Country of Origin': p.country_of_origin,
        'Description': p.description
    } for p in products]
    df = pd.DataFrame(data)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, index=False)
    output.seek(0)
    return send_file(output, as_attachment=True, download_name='products.xlsx')

@app.route('/import', methods=['POST'])
@login_required
def import_file():
    if current_user.role != 'admin':
        flash('Not authorised')
        return redirect(url_for('index'))
    file = request.files.get('file')
    if not file:
        flash('No file selected')
        return redirect(url_for('index'))
    df = pd.read_excel(file)
    added = 0
    for _, row in df.iterrows():
        prod = Product(
            category=row.get('Category'),
            brand=row.get('Brand'),
            sku=row.get('SKU'),
            is_live=bool(row.get('Is Live', True)),
            rrp=float(row.get('RRP (GBP)', 0.0) or 0.0),
            country_of_origin=row.get('Country of Origin', ''),
            description=row.get('Description', '')
        )
        db.session.add(prod)
        added += 1
    db.session.commit()
    flash(f'Imported {added} products')
    return redirect(url_for('index'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = Dealer.query.filter_by(username=request.form['username']).first()
        if user and user.check_password(request.form['password']):
            login_user(user)
            return redirect(url_for('index'))
        flash('Invalid credentials')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', 5000)))
