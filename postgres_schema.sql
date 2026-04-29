-- Parking Slots Table
CREATE TABLE IF NOT EXISTS parking_slots (
    slot_id SERIAL PRIMARY KEY,
    slot_number VARCHAR(10) UNIQUE NOT NULL,
    is_occupied BOOLEAN DEFAULT FALSE,
    vehicle_type VARCHAR(20) CHECK(vehicle_type IN ('Car', 'Bike', 'Truck', 'SUV'))
);

-- Vehicles Table
CREATE TABLE IF NOT EXISTS vehicles (
    vehicle_id SERIAL PRIMARY KEY,
    license_plate VARCHAR(20) UNIQUE NOT NULL,
    vehicle_type VARCHAR(20) NOT NULL,
    owner_name VARCHAR(100) NOT NULL,
    owner_phone VARCHAR(15) NOT NULL,
    owner_cnic VARCHAR(20),
    entry_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    exit_time TIMESTAMP,
    slot_id INTEGER REFERENCES parking_slots(slot_id),
    parking_fee DECIMAL(10, 2),
    status VARCHAR(20) DEFAULT 'Parked' CHECK(status IN ('Parked', 'Exited', 'Reserved'))
);

-- Insert sample parking slots
INSERT INTO parking_slots (slot_number, vehicle_type) VALUES
('A1', 'Car'), ('A2', 'Car'), ('A3', 'Car'), ('A4', 'Car'), ('A5', 'Car'),
('B1', 'Bike'), ('B2', 'Bike'), ('B3', 'Bike'), ('B4', 'Bike'), ('B5', 'Bike'),
('C1', 'Truck'), ('C2', 'Truck'), ('C3', 'Truck'),
('D1', 'SUV'), ('D2', 'SUV'), ('D3', 'SUV'), ('D4', 'SUV')
ON CONFLICT (slot_number) DO NOTHING;
