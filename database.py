import sqlite3
import os
from datetime import datetime

# Use /tmp for SQLite on Vercel as the rest of the filesystem is read-only
if os.environ.get('VERCEL'):
    DATABASE = '/tmp/parking_management.db'
else:
    DATABASE = 'parking_management.db'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    with open('schema.sql', 'r') as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()

def get_available_slots(vehicle_type=None):
    conn = get_db_connection()
    if vehicle_type:
        slots = conn.execute(
            'SELECT * FROM parking_slots WHERE is_occupied = 0 AND vehicle_type = ?',
            (vehicle_type,)
        ).fetchall()
    else:
        slots = conn.execute(
            'SELECT * FROM parking_slots WHERE is_occupied = 0'
        ).fetchall()
    conn.close()
    return slots

def register_vehicle(license_plate, vehicle_type, owner_name, owner_phone):
    conn = get_db_connection()
    
    # Check if vehicle already parked or reserved
    existing = conn.execute(
        'SELECT * FROM vehicles WHERE license_plate = ? AND status IN ("Parked", "Reserved")',
        (license_plate,)
    ).fetchone()
    
    if existing:
        conn.close()
        return {'success': False, 'message': 'Vehicle already parked or has an active reservation'}
    
    # Get available slot
    slot = conn.execute(
        'SELECT * FROM parking_slots WHERE is_occupied = 0 AND vehicle_type = ? LIMIT 1',
        (vehicle_type,)
    ).fetchone()
    
    if not slot:
        conn.close()
        return {'success': False, 'message': f'No available slots for {vehicle_type}'}
    
    # Register vehicle
    conn.execute(
        'INSERT INTO vehicles (license_plate, vehicle_type, owner_name, owner_phone, slot_id, status) VALUES (?, ?, ?, ?, ?, "Parked")',
        (license_plate, vehicle_type, owner_name, owner_phone, slot['slot_id'])
    )
    
    # Mark slot as occupied
    conn.execute(
        'UPDATE parking_slots SET is_occupied = 1 WHERE slot_id = ?',
        (slot['slot_id'],)
    )
    
    conn.commit()
    conn.close()
    return {'success': True, 'message': f'Vehicle registered at slot {slot["slot_number"]}', 'slot': slot['slot_number']}

def reserve_vehicle(license_plate, vehicle_type, owner_name, owner_phone, owner_cnic):
    conn = get_db_connection()
    
    # Check if vehicle already parked or reserved
    existing = conn.execute(
        'SELECT * FROM vehicles WHERE license_plate = ? AND status IN ("Parked", "Reserved")',
        (license_plate,)
    ).fetchone()
    
    if existing:
        conn.close()
        return {'success': False, 'message': 'Vehicle already parked or has an active reservation'}
    
    # Get available slot
    slot = conn.execute(
        'SELECT * FROM parking_slots WHERE is_occupied = 0 AND vehicle_type = ? LIMIT 1',
        (vehicle_type,)
    ).fetchone()
    
    if not slot:
        conn.close()
        return {'success': False, 'message': f'No available slots for {vehicle_type}'}
    
    # Reserve vehicle — billing starts from reservation time (entry_time = NOW)
    conn.execute(
        'INSERT INTO vehicles (license_plate, vehicle_type, owner_name, owner_phone, owner_cnic, slot_id, status) VALUES (?, ?, ?, ?, ?, ?, "Reserved")',
        (license_plate, vehicle_type, owner_name, owner_phone, owner_cnic, slot['slot_id'])
    )
    
    # Mark slot as occupied so nobody else can take it
    conn.execute(
        'UPDATE parking_slots SET is_occupied = 1 WHERE slot_id = ?',
        (slot['slot_id'],)
    )
    
    conn.commit()
    conn.close()
    return {'success': True, 'message': f'Slot {slot["slot_number"]} reserved! Charges of Rs. 300/hr apply from now.', 'slot': slot['slot_number']}

def exit_vehicle(license_plate):
    conn = get_db_connection()
    
    # Get vehicle details — works for both Parked and Reserved
    vehicle = conn.execute(
        'SELECT * FROM vehicles WHERE license_plate = ? AND status IN ("Parked", "Reserved")',
        (license_plate,)
    ).fetchone()
    
    if not vehicle:
        conn.close()
        return {'success': False, 'message': 'Vehicle not found or already exited'}
    
    # Calculate parking duration and fee (Rs. 300 per hour)
    entry_time = datetime.strptime(vehicle['entry_time'], '%Y-%m-%d %H:%M:%S')
    exit_time = datetime.now()
    duration = (exit_time - entry_time).total_seconds() / 3600  # hours
    
    # Fee calculation: Rs. 300 per hour
    fee = round(duration * 300, 2)
    
    # Update vehicle record
    conn.execute(
        'UPDATE vehicles SET exit_time = ?, parking_fee = ?, status = "Exited" WHERE vehicle_id = ?',
        (exit_time, fee, vehicle['vehicle_id'])
    )
    
    # Free up the slot
    conn.execute(
        'UPDATE parking_slots SET is_occupied = 0 WHERE slot_id = ?',
        (vehicle['slot_id'],)
    )
    
    conn.commit()
    conn.close()
    
    return {
        'success': True,
        'message': 'Vehicle exit processed',
        'duration': round(duration, 2),
        'fee': fee,
        'was_reserved': vehicle['status'] == 'Reserved'
    }

def get_all_vehicles():
    conn = get_db_connection()
    vehicles = conn.execute(
        '''SELECT v.*, p.slot_number 
           FROM vehicles v 
           LEFT JOIN parking_slots p ON v.slot_id = p.slot_id 
           ORDER BY v.entry_time DESC'''
    ).fetchall()
    conn.close()
    return vehicles

def get_parked_vehicles():
    conn = get_db_connection()
    vehicles = conn.execute(
        '''SELECT v.*, p.slot_number 
           FROM vehicles v 
           LEFT JOIN parking_slots p ON v.slot_id = p.slot_id 
           WHERE v.status IN ("Parked", "Reserved")
           ORDER BY v.entry_time DESC'''
    ).fetchall()
    conn.close()
    return vehicles

def get_reserved_vehicles():
    conn = get_db_connection()
    vehicles = conn.execute(
        '''SELECT v.*, p.slot_number 
           FROM vehicles v 
           LEFT JOIN parking_slots p ON v.slot_id = p.slot_id 
           WHERE v.status = "Reserved"
           ORDER BY v.entry_time DESC'''
    ).fetchall()
    conn.close()
    return vehicles