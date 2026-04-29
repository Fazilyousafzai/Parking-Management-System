import os
import sqlite3
import psycopg2
from psycopg2.extras import DictCursor
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.environ.get('DATABASE_URL')
IS_POSTGRES = DATABASE_URL is not None

# SQLite fallback path
if os.environ.get('VERCEL'):
    SQLITE_PATH = '/tmp/parking_management.db'
else:
    SQLITE_PATH = 'parking_management.db'

def get_db_connection():
    if IS_POSTGRES:
        conn = psycopg2.connect(DATABASE_URL)
        return conn
    else:
        conn = sqlite3.connect(SQLITE_PATH)
        conn.row_factory = sqlite3.Row
        return conn

def execute_query(query, params=(), fetchone=False, fetchall=False):
    conn = get_db_connection()
    try:
        if IS_POSTGRES:
            # Convert SQLite placeholder ? to Postgres %s
            query = query.replace('?', '%s')
            cur = conn.cursor(cursor_factory=DictCursor)
            cur.execute(query, params)
            if fetchone:
                result = cur.fetchone()
            elif fetchall:
                result = cur.fetchall()
            else:
                result = None
            conn.commit()
            return result
        else:
            cur = conn.execute(query, params)
            if fetchone:
                result = cur.fetchone()
            elif fetchall:
                result = cur.fetchall()
            else:
                result = None
            conn.commit()
            return result
    finally:
        conn.close()

def init_db():
    schema_file = 'postgres_schema.sql' if IS_POSTGRES else 'schema.sql'
    with open(schema_file, 'r') as f:
        schema_sql = f.read()
    
    conn = get_db_connection()
    try:
        if IS_POSTGRES:
            cur = conn.cursor()
            cur.execute(schema_sql)
            conn.commit()
        else:
            conn.executescript(schema_sql)
            conn.commit()
    finally:
        conn.close()

def get_available_slots(vehicle_type=None):
    if vehicle_type:
        return execute_query(
            'SELECT * FROM parking_slots WHERE is_occupied = FALSE AND vehicle_type = ?',
            (vehicle_type,), fetchall=True
        )
    else:
        return execute_query(
            'SELECT * FROM parking_slots WHERE is_occupied = FALSE',
            fetchall=True
        )

def register_vehicle(license_plate, vehicle_type, owner_name, owner_phone):
    # Check if vehicle already parked or reserved
    existing = execute_query(
        'SELECT * FROM vehicles WHERE license_plate = ? AND status IN ("Parked", "Reserved")',
        (license_plate,), fetchone=True
    )
    
    if existing:
        return {'success': False, 'message': 'Vehicle already parked or has an active reservation'}
    
    # Get available slot
    slot = execute_query(
        'SELECT * FROM parking_slots WHERE is_occupied = FALSE AND vehicle_type = ? LIMIT 1',
        (vehicle_type,), fetchone=True
    )
    
    if not slot:
        return {'success': False, 'message': f'No available slots for {vehicle_type}'}
    
    # Register vehicle
    execute_query(
        'INSERT INTO vehicles (license_plate, vehicle_type, owner_name, owner_phone, slot_id, status) VALUES (?, ?, ?, ?, ?, "Parked")',
        (license_plate, vehicle_type, owner_name, owner_phone, slot['slot_id'])
    )
    
    # Mark slot as occupied
    execute_query(
        'UPDATE parking_slots SET is_occupied = TRUE WHERE slot_id = ?',
        (slot['slot_id'],)
    )
    
    return {'success': True, 'message': f'Vehicle registered at slot {slot["slot_number"]}', 'slot': slot['slot_number']}

def reserve_vehicle(license_plate, vehicle_type, owner_name, owner_phone, owner_cnic):
    # Check if vehicle already parked or reserved
    existing = execute_query(
        'SELECT * FROM vehicles WHERE license_plate = ? AND status IN ("Parked", "Reserved")',
        (license_plate,), fetchone=True
    )
    
    if existing:
        return {'success': False, 'message': 'Vehicle already parked or has an active reservation'}
    
    # Get available slot
    slot = execute_query(
        'SELECT * FROM parking_slots WHERE is_occupied = FALSE AND vehicle_type = ? LIMIT 1',
        (vehicle_type,), fetchone=True
    )
    
    if not slot:
        return {'success': False, 'message': f'No available slots for {vehicle_type}'}
    
    # Reserve vehicle
    execute_query(
        'INSERT INTO vehicles (license_plate, vehicle_type, owner_name, owner_phone, owner_cnic, slot_id, status) VALUES (?, ?, ?, ?, ?, ?, "Reserved")',
        (license_plate, vehicle_type, owner_name, owner_phone, owner_cnic, slot['slot_id'])
    )
    
    # Mark slot as occupied
    execute_query(
        'UPDATE parking_slots SET is_occupied = TRUE WHERE slot_id = ?',
        (slot['slot_id'],)
    )
    
    return {'success': True, 'message': f'Slot {slot["slot_number"]} reserved! Charges apply from now.', 'slot': slot['slot_number']}

def exit_vehicle(license_plate):
    vehicle = execute_query(
        'SELECT * FROM vehicles WHERE license_plate = ? AND status IN ("Parked", "Reserved")',
        (license_plate,), fetchone=True
    )
    
    if not vehicle:
        return {'success': False, 'message': 'Vehicle not found or already exited'}
    
    # Handle datetime conversion if it's a string (SQLite) or object (Postgres)
    entry_time = vehicle['entry_time']
    if isinstance(entry_time, str):
        entry_time = datetime.strptime(entry_time, '%Y-%m-%d %H:%M:%S')
    
    exit_time = datetime.now()
    duration = (exit_time - entry_time).total_seconds() / 3600
    fee = round(duration * 300, 2)
    
    execute_query(
        'UPDATE vehicles SET exit_time = ?, parking_fee = ?, status = "Exited" WHERE vehicle_id = ?',
        (exit_time, fee, vehicle['vehicle_id'])
    )
    
    execute_query(
        'UPDATE parking_slots SET is_occupied = FALSE WHERE slot_id = ?',
        (vehicle['slot_id'],)
    )
    
    return {
        'success': True,
        'message': 'Vehicle exit processed',
        'duration': round(duration, 2),
        'fee': fee,
        'was_reserved': vehicle['status'] == 'Reserved'
    }

def get_all_vehicles():
    return execute_query(
        '''SELECT v.*, p.slot_number 
           FROM vehicles v 
           LEFT JOIN parking_slots p ON v.slot_id = p.slot_id 
           ORDER BY v.entry_time DESC''',
        fetchall=True
    )

def get_parked_vehicles():
    return execute_query(
        '''SELECT v.*, p.slot_number 
           FROM vehicles v 
           LEFT JOIN parking_slots p ON v.slot_id = p.slot_id 
           WHERE v.status IN ("Parked", "Reserved")
           ORDER BY v.entry_time DESC''',
        fetchall=True
    )

def get_reserved_vehicles():
    return execute_query(
        '''SELECT v.*, p.slot_number 
           FROM vehicles v 
           LEFT JOIN parking_slots p ON v.slot_id = p.slot_id 
           WHERE v.status = "Reserved"
           ORDER BY v.entry_time DESC''',
        fetchall=True
    )