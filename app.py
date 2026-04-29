from flask import Flask, render_template, request, redirect, url_for, flash
import database as db
import os

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

# Initialize database
def initialize_database():
    try:
        if db.IS_POSTGRES:
            print("Connecting to Supabase (PostgreSQL)...")
            db.init_db()
            print("Database initialized successfully!")
        else:
            if not os.path.exists(db.SQLITE_PATH):
                print(f"Creating new SQLite database at {db.SQLITE_PATH}...")
                db.init_db()
                print("Database created successfully!")
            else:
                print(f"SQLite database already exists at {db.SQLITE_PATH}.")
    except Exception as e:
        print(f"Error initializing database: {e}")

with app.app_context():
    initialize_database()

@app.route('/')
def index():
    try:
        active_vehicles = db.get_parked_vehicles()
        parked_count = len([v for v in active_vehicles if v['status'] == 'Parked'])
        reserved_count = len([v for v in active_vehicles if v['status'] == 'Reserved'])
        available_slots = db.get_available_slots()
        available_count = len(available_slots)
        total_slots = parked_count + reserved_count + available_count
        return render_template('index.html',
                             parked_count=parked_count,
                             reserved_count=reserved_count,
                             available_count=available_count,
                             total_slots=total_slots)
    except Exception as e:
        print(f"Error in index route: {e}")
        return f"<h1>Error: {e}</h1><p>Check your terminal for details.</p>"

@app.route('/register', methods=['GET', 'POST'])
def register_vehicle():
    if request.method == 'POST':
        license_plate = request.form['license_plate'].upper()
        vehicle_type = request.form['vehicle_type']
        owner_name = request.form['owner_name']
        owner_phone = request.form['owner_phone']
        
        result = db.register_vehicle(license_plate, vehicle_type, owner_name, owner_phone)
        
        if result['success']:
            flash(f"Success! {result['message']}", 'success')
        else:
            flash(result['message'], 'error')
        
        return redirect(url_for('register_vehicle'))
    
    vehicle_types = ['Car', 'Bike', 'Truck', 'SUV']
    available_slots = {vt: len(db.get_available_slots(vt)) for vt in vehicle_types}
    return render_template('register_vehicle.html',
                         vehicle_types=vehicle_types,
                         available_slots=available_slots)

@app.route('/reserve', methods=['GET', 'POST'])
def reserve_vehicle():
    if request.method == 'POST':
        license_plate = request.form['license_plate'].upper()
        vehicle_type = request.form['vehicle_type']
        owner_name = request.form['owner_name']
        owner_phone = request.form['owner_phone']
        owner_cnic = request.form['owner_cnic'].replace('-', '').replace(' ', '')
        
        result = db.reserve_vehicle(license_plate, vehicle_type, owner_name, owner_phone, owner_cnic)
        
        if result['success']:
            flash(f"Success! {result['message']}", 'success')
        else:
            flash(result['message'], 'error')
        
        return redirect(url_for('reserve_vehicle'))
    
    vehicle_types = ['Car', 'Bike', 'Truck', 'SUV']
    available_slots = {vt: len(db.get_available_slots(vt)) for vt in vehicle_types}
    return render_template('reserve_vehicle.html',
                         vehicle_types=vehicle_types,
                         available_slots=available_slots)

@app.route('/exit', methods=['GET', 'POST'])
def exit_vehicle():
    if request.method == 'POST':
        license_plate = request.form['license_plate'].upper()
        
        result = db.exit_vehicle(license_plate)
        
        if result['success']:
            flash(
                f"Vehicle exited successfully! Duration: {result['duration']} hours. "
                f"Fee: Rs. {result['fee']:.2f}",
                'success'
            )
        else:
            flash(result['message'], 'error')
        
        return redirect(url_for('exit_vehicle'))
    
    parked_vehicles = db.get_parked_vehicles()
    return render_template('exit_vehicle.html', vehicles=parked_vehicles)

@app.route('/records')
def view_records():
    vehicles = db.get_all_vehicles()
    return render_template('view_records.html', vehicles=vehicles)

@app.route('/slots')
def available_slots():
    slots = db.get_available_slots()
    vehicle_types = ['Car', 'Bike', 'Truck', 'SUV']
    slots_by_type = {vt: [s for s in slots if s['vehicle_type'] == vt] for vt in vehicle_types}
    return render_template('available_slots.html', slots_by_type=slots_by_type)

if __name__ == '__main__':
    app.run(debug=True)