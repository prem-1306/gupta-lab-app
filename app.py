import sqlite3
import os
from datetime import datetime, date
from flask import Flask, render_template, request, redirect, url_for, session, flash, g

app = Flask(__name__)
app.secret_key = 'super_secret_lab_key'
DATABASE = 'lab.db'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        cursor = db.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                age INTEGER,
                gender TEXT,
                address TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER,
                test_name TEXT NOT NULL,
                doctor_name TEXT,
                date TEXT,
                status TEXT,
                amount REAL,
                payment_status TEXT,
                payment_method TEXT,
                amount_paid REAL,
                balance_amount REAL,
                FOREIGN KEY (patient_id) REFERENCES patients (id)
            )
        ''')
        db.commit()

        cursor.execute("SELECT COUNT(*) FROM patients")
        if cursor.fetchone()[0] == 0:
            cursor.execute("INSERT INTO patients (name, phone, age, gender, address) VALUES (?, ?, ?, ?, ?)", ('Rahul Sharma', '9876543210', 35, 'Male', 'Delhi'))
            cursor.execute("INSERT INTO patients (name, phone, age, gender, address) VALUES (?, ?, ?, ?, ?)", ('Priya Gupta', '9123456780', 28, 'Female', 'Noida'))
            
            today = date.today().strftime('%Y-%m-%d')
            cursor.execute('''INSERT INTO orders (patient_id, test_name, doctor_name, date, status, amount, payment_status, payment_method, amount_paid, balance_amount) 
                              VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', (1, 'Complete Blood Count', 'Dr. Singh', today, 'Completed', 500.0, 'Paid', 'Online UPI', 500.0, 0.0))
            cursor.execute('''INSERT INTO orders (patient_id, test_name, doctor_name, date, status, amount, payment_status, payment_method, amount_paid, balance_amount) 
                              VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', (2, 'Lipid Profile', 'Dr. Verma', today, 'Pending', 800.0, 'Partial', 'Cash', 300.0, 500.0))
            db.commit()

# --- Auth ---
@app.before_request
def require_login():
    allowed_routes = ['login', 'static']
    if request.endpoint not in allowed_routes and 'admin_logged_in' not in session:
        return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form['username'] == 'admin' and request.form['password'] == 'admin123':
            session['admin_logged_in'] = True
            return redirect(url_for('dashboard'))
        flash('Invalid credentials!', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('login'))

# --- Dashboard ---
@app.route('/')
@app.route('/dashboard')
def dashboard():
    db = get_db()
    
    total_patients = db.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
    total_orders = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    pending_tests = db.execute("SELECT COUNT(*) FROM orders WHERE status != 'Completed'").fetchone()[0]
    
    received_row = db.execute("SELECT SUM(amount_paid) FROM orders").fetchone()
    total_received = received_row[0] if received_row[0] else 0
    
    balance_row = db.execute("SELECT SUM(balance_amount) FROM orders").fetchone()
    total_balance = balance_row[0] if balance_row[0] else 0

    todays_orders = db.execute('''
        SELECT orders.id, patients.name as patient_name, orders.test_name, orders.status, orders.amount, orders.balance_amount, orders.payment_status 
        FROM orders 
        JOIN patients ON orders.patient_id = patients.id 
        WHERE orders.date = ? 
        ORDER BY orders.id DESC
    ''', (date.today().strftime('%Y-%m-%d'),)).fetchall()
    
    return render_template('dashboard.html', 
                           total_patients=total_patients,
                           total_orders=total_orders,
                           pending_tests=pending_tests,
                           total_received=total_received,
                           total_balance=total_balance,
                           todays_orders=todays_orders)

# --- Patients --
@app.route('/patients', methods=['GET'])
def patients():
    db = get_db()
    search = request.args.get('search', '')
    if search:
        patients = db.execute("SELECT * FROM patients WHERE name LIKE ? OR phone LIKE ? ORDER BY id DESC", ('%'+search+'%', '%'+search+'%')).fetchall()
    else:
        patients = db.execute("SELECT * FROM patients ORDER BY id DESC").fetchall()
    return render_template('patients.html', patients=patients, search=search)

@app.route('/patients/add', methods=['POST'])
def add_patient():
    db = get_db()
    db.execute("INSERT INTO patients (name, phone, age, gender, address) VALUES (?, ?, ?, ?, ?)", 
               (request.form['name'], request.form['phone'], request.form['age'], request.form['gender'], request.form['address']))
    db.commit()
    flash('Patient added successfully!', 'success')
    return redirect(url_for('patients'))

@app.route('/patients/delete/<int:id>')
def delete_patient(id):
    db = get_db()
    db.execute("DELETE FROM patients WHERE id = ?", (id,))
    db.execute("DELETE FROM orders WHERE patient_id = ?", (id,))
    db.commit()
    flash('Patient deleted!', 'success')
    return redirect(url_for('patients'))

# --- Orders ---
@app.route('/orders', methods=['GET'])
def orders():
    db = get_db()
    status_filter = request.args.get('status', '')
    
    query = '''
        SELECT orders.id, patients.name as patient_name, orders.test_name, orders.doctor_name, 
               orders.date, orders.status, orders.amount, orders.amount_paid, orders.balance_amount, orders.payment_status, orders.payment_method 
        FROM orders JOIN patients ON orders.patient_id = patients.id
    '''
    params = ()
    if status_filter:
        query += " WHERE orders.status = ?"
        params = (status_filter,)
    
    orders = db.execute(query + " ORDER BY orders.id DESC", params).fetchall()
    patients_list = db.execute("SELECT id, name FROM patients ORDER BY name").fetchall()
    return render_template('orders.html', orders=orders, patients_list=patients_list, status_filter=status_filter)

@app.route('/orders/add', methods=['POST'])
def add_order():
    amount = float(request.form['amount'] or 0)
    amount_paid = float(request.form['amount_paid'] or 0)
    balance = amount - amount_paid
    if balance <= 0:
        payment_status = 'Paid'
        balance = 0
    elif amount_paid > 0:
        payment_status = 'Partial'
    else:
        payment_status = 'Unpaid'
        
    db = get_db()
    db.execute('''INSERT INTO orders (patient_id, test_name, doctor_name, date, status, amount, amount_paid, balance_amount, payment_status, payment_method) 
                  VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', 
               (request.form['patient_id'], request.form['test_name'], request.form['doctor_name'], request.form['date'], 
                request.form['status'], amount, amount_paid, balance, payment_status, request.form['payment_method']))
    db.commit()
    flash('Test order created!', 'success')
    return redirect(url_for('orders'))

@app.route('/orders/status/<int:id>', methods=['POST'])
def update_order_status(id):
    db = get_db()
    db.execute("UPDATE orders SET status = ? WHERE id = ?", (request.form['status'], id))
    db.commit()
    return redirect(request.referrer or url_for('orders'))

@app.route('/orders/delete/<int:id>')
def delete_order(id):
    db = get_db()
    db.execute("DELETE FROM orders WHERE id = ?", (id,))
    db.commit()
    flash('Order deleted!', 'success')
    return redirect(url_for('orders'))

# --- Billing & Finance ---
@app.route('/billing')
def billing():
    db = get_db()
    orders = db.execute('''
        SELECT orders.id, patients.name as patient_name, orders.test_name, orders.date, 
               orders.amount, orders.amount_paid, orders.balance_amount, orders.payment_status, orders.payment_method 
        FROM orders JOIN patients ON orders.patient_id = patients.id
        ORDER BY orders.id DESC
    ''').fetchall()
    return render_template('billing.html', orders=orders)

@app.route('/billing/pay/<int:id>', methods=['POST'])
def make_payment(id):
    payment_add = float(request.form['payment'] or 0)
    method = request.form['payment_method']
    db = get_db()
    order = db.execute("SELECT amount, amount_paid FROM orders WHERE id = ?", (id,)).fetchone()
    
    new_paid = order['amount_paid'] + payment_add
    new_balance = order['amount'] - new_paid
    if new_balance <= 0:
        status = 'Paid'
        new_balance = 0
    else:
        status = 'Partial'
        
    db.execute("UPDATE orders SET amount_paid = ?, balance_amount = ?, payment_status = ?, payment_method = ? WHERE id = ?", 
               (new_paid, new_balance, status, method, id))
    db.commit()
    flash('Payment updated successfully.', 'success')
    return redirect(url_for('billing'))

# --- Receipts ---
@app.route('/receipt/<int:id>')
def receipt(id):
    db = get_db()
    order = db.execute('''
        SELECT orders.*, patients.name, patients.age, patients.gender, patients.phone, patients.address 
        FROM orders JOIN patients ON orders.patient_id = patients.id
        WHERE orders.id = ?
    ''', (id,)).fetchone()
    return render_template('receipt.html', order=order)

# --- Reports ---
@app.route('/reports')
def reports():
    db = get_db()
    
    payment_methods = db.execute("SELECT payment_method, SUM(amount_paid) as total FROM orders GROUP BY payment_method").fetchall()
    
    daily_revenue = db.execute("SELECT date, SUM(amount_paid) as revenue FROM orders GROUP BY date ORDER BY date DESC LIMIT 30").fetchall()
    test_status_counts = db.execute("SELECT status, COUNT(*) as count FROM orders GROUP BY status").fetchall()
    
    return render_template('reports.html', daily_revenue=daily_revenue, test_status_counts=test_status_counts, payment_methods=payment_methods)

if __name__ == '__main__':
    if not os.path.exists(DATABASE):
        init_db()
    app.run(debug=True)
