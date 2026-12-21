
from abc import ABC, abstractmethod
from math import ceil

from database import connect_database


# ==========================================
# 1. ABSTRACTION AND ENCAPSULATION
# ==========================================

class Vehicle(ABC):

    def __init__(self, plate_number, owner_name):
        self.__plate_number = plate_number
        self.__owner_name = owner_name

    @property
    def plate_number(self):
        return self.__plate_number

    @property
    def owner_name(self):
        return self.__owner_name

    @abstractmethod
    def calculate_fee(self, hours):
        pass

    @property
    @abstractmethod
    def database_type(self):
        pass

    @property
    @abstractmethod
    def display_type(self):
        pass


# ==========================================
# 2. INHERITANCE AND POLYMORPHISM
# ==========================================

class Bike(Vehicle):

    @property
    def database_type(self):
        return "Motorcycle"

    @property
    def display_type(self):
        return "Bike"

    def calculate_fee(self, hours):
        return hours * 20


class Car(Vehicle):

    @property
    def database_type(self):
        return "Car"

    @property
    def display_type(self):
        return "Car"

    def calculate_fee(self, hours):
        return hours * 50


# Dictionary for vehicle class selection
VEHICLE_CLASSES = {
    "1": Bike,
    "2": Car,
    "Motorcycle": Bike,
    "Car": Car
}


# ==========================================
# 3. PARKING SLOT CLASS
# ==========================================

class ParkingSlot:

    def __init__(self, slot_id, slot_number, vehicle_type, status):
        self.__slot_id = slot_id
        self.__slot_number = slot_number
        self.__vehicle_type = vehicle_type
        self.__status = status

    @property
    def slot_id(self):
        return self.__slot_id

    @property
    def slot_number(self):
        return self.__slot_number

    @property
    def vehicle_type(self):
        return self.__vehicle_type

    @property
    def status(self):
        return self.__status


# ==========================================
# 4. PARKING MANAGER CLASS
# ==========================================

class ParkingManager:

    def __init__(self, connection):
        self.connection = connection

    # --------------------------------------
    # INITIALIZE PARKING SLOTS
    # --------------------------------------

    def initialize_slots(self):

        cursor = self.connection.cursor()

        # Dictionary containing parking slot categories
        slot_configuration = {
            "Motorcycle": ["B01", "B02", "B03", "B04", "B05"],
            "Car": ["C01", "C02", "C03", "C04", "C05"]
        }

        # Set prevents duplicate slot numbers
        existing_slots = set()

        try:
            for vehicle_type, slots in slot_configuration.items():

                for slot_number in slots:

                    if slot_number in existing_slots:
                        continue

                    existing_slots.add(slot_number)

                    cursor.execute("""
                        INSERT IGNORE INTO parking_slots
                        (slot_number, vehicle_type, status)
                        VALUES (%s, %s, 'Available')
                    """, (slot_number, vehicle_type))

            self.connection.commit()

        except Exception as error:
            self.connection.rollback()
            print("Slot initialization error:", error)

        finally:
            cursor.close()

    # --------------------------------------
    # GET ACTIVE VEHICLES
    # --------------------------------------

    def get_active_vehicles(self):

        cursor = self.connection.cursor()

        try:
            cursor.execute("""
                SELECT vehicles.plate_number
                FROM parking_sessions
                JOIN vehicles
                ON parking_sessions.vehicle_id = vehicles.vehicle_id
                WHERE parking_sessions.status = 'Active'
            """)

            # Set stores unique active vehicle numbers
            active_vehicles = {
                record[0] for record in cursor.fetchall()
            }

            return active_vehicles

        finally:
            cursor.close()

    # --------------------------------------
    # PARK A VEHICLE
    # --------------------------------------

    def park_vehicle(self):

        print("\n========== PARK A VEHICLE ==========")

        plate_number = input("Enter vehicle number: ").strip().upper()
        owner_name = input("Enter owner name: ").strip()

        if not plate_number or not owner_name:
            print("\nVehicle number and owner name cannot be empty.")
            return

        print("\nSelect Vehicle Type:")
        print("1. Bike")
        print("2. Car")

        choice = input("Enter your choice: ").strip()

        vehicle_class = VEHICLE_CLASSES.get(choice)

        if vehicle_class is None:
            print("\nInvalid vehicle type!")
            return

        vehicle = vehicle_class(plate_number, owner_name)

        cursor = self.connection.cursor()

        try:

            active_vehicles = self.get_active_vehicles()

            if vehicle.plate_number in active_vehicles:
                print("\nThis vehicle is already parked!")
                return

            cursor.execute("""
                SELECT vehicle_id, vehicle_type
                FROM vehicles
                WHERE plate_number = %s
            """, (vehicle.plate_number,))

            existing_vehicle = cursor.fetchone()

            if existing_vehicle:

                vehicle_id = existing_vehicle[0]

                if existing_vehicle[1] != vehicle.database_type:
                    print("\nVehicle number already exists with a different type!")
                    return

            else:

                cursor.execute("""
                    INSERT INTO vehicles
                    (plate_number, owner_name, vehicle_type)
                    VALUES (%s, %s, %s)
                """, (
                    vehicle.plate_number,
                    vehicle.owner_name,
                    vehicle.database_type
                ))

                vehicle_id = cursor.lastrowid

            # Find an available slot
            cursor.execute("""
                SELECT slot_id, slot_number, vehicle_type, status
                FROM parking_slots
                WHERE vehicle_type = %s
                AND status = 'Available'
                ORDER BY slot_number
                LIMIT 1
            """, (vehicle.database_type,))

            record = cursor.fetchone()

            if record is None:
                self.connection.rollback()
                print("\nSorry! No parking slots available.")
                return

            slot = ParkingSlot(*record)

            # Create parking session
            cursor.execute("""
                INSERT INTO parking_sessions
                (vehicle_id, slot_id, entry_time, status)
                VALUES (%s, %s, NOW(), 'Active')
            """, (vehicle_id, slot.slot_id))

            # Update parking slot
            cursor.execute("""
                UPDATE parking_slots
                SET status = 'Occupied'
                WHERE slot_id = %s
            """, (slot.slot_id,))

            self.connection.commit()

            print("\nVehicle parked successfully!")
            print("--------------------------------")
            print("Vehicle Number :", vehicle.plate_number)
            print("Owner Name     :", vehicle.owner_name)
            print("Vehicle Type   :", vehicle.display_type)
            print("Parking Slot   :", slot.slot_number)
            print("--------------------------------")

        except Exception as error:
            self.connection.rollback()
            print("\nError parking vehicle:", error)

        finally:
            cursor.close()

    # --------------------------------------
    # VIEW PARKING SLOTS
    # --------------------------------------

    def view_slots(self):

        print("\n========== PARKING SLOTS ==========\n")

        cursor = self.connection.cursor()

        try:
            cursor.execute("""
                SELECT slot_id, slot_number, vehicle_type, status
                FROM parking_slots
                WHERE slot_number LIKE 'B%'
                OR slot_number LIKE 'C%'
                ORDER BY slot_number
            """)

            records = cursor.fetchall()

            print("Slot         Vehicle Type    Status")
            print("----------------------------------------")

            for record in records:

                slot = ParkingSlot(*record)

                vehicle_type = (
                    "Bike" if slot.vehicle_type == "Motorcycle"
                    else slot.vehicle_type
                )

                print(
                    f"{slot.slot_number:<13}"
                    f"{vehicle_type:<16}"
                    f"{slot.status}"
                )

        except Exception as error:
            print("\nError displaying slots:", error)

        finally:
            cursor.close()

    # --------------------------------------
    # EXIT A VEHICLE
    # --------------------------------------

    def exit_vehicle(self):

        print("\n========== EXIT A VEHICLE ==========")

        plate_number = input("Enter vehicle number: ").strip().upper()

        if not plate_number:
            print("\nPlease enter a vehicle number.")
            return

        cursor = self.connection.cursor()

        try:

            cursor.execute("""
                SELECT
                    parking_sessions.session_id,
                    parking_sessions.slot_id,
                    parking_sessions.entry_time,
                    vehicles.vehicle_type,
                    vehicles.owner_name,
                    parking_slots.slot_number,
                    TIMESTAMPDIFF(
                        SECOND,
                        parking_sessions.entry_time,
                        NOW()
                    )
                FROM parking_sessions
                JOIN vehicles
                    ON parking_sessions.vehicle_id = vehicles.vehicle_id
                JOIN parking_slots
                    ON parking_sessions.slot_id = parking_slots.slot_id
                WHERE vehicles.plate_number = %s
                AND parking_sessions.status = 'Active'
            """, (plate_number,))

            record = cursor.fetchone()

            if record is None:
                print("\nNo active parking record found!")
                return

            (
                session_id,
                slot_id,
                entry_time,
                vehicle_type,
                owner_name,
                slot_number,
                duration_seconds
            ) = record

            vehicle_class = VEHICLE_CLASSES.get(vehicle_type)

            if vehicle_class is None:
                print("\nUnsupported vehicle type in database.")
                return

            vehicle = vehicle_class(plate_number, owner_name)

            hours = max(1, ceil(duration_seconds / 3600))

            # Polymorphism: calls the correct subclass method
            total_fee = vehicle.calculate_fee(hours)

            print("\n========== PARKING BILL ==========")
            print("Vehicle Number :", vehicle.plate_number)
            print("Vehicle Type   :", vehicle.display_type)
            print("Parking Slot   :", slot_number)
            print("Entry Time     :", entry_time)
            print("Duration       :", hours, "hour(s)")
            print("Total Fee      : NPR", total_fee)
            print("=================================")

            confirmation = input(
                "\nConfirm vehicle exit? (y/n): "
            ).strip().lower()

            if confirmation != "y":
                print("\nVehicle exit cancelled.")
                return

            cursor.execute("""
                UPDATE parking_sessions
                SET exit_time = NOW(),
                    fee = %s,
                    status = 'Completed'
                WHERE session_id = %s
            """, (total_fee, session_id))

            cursor.execute("""
                UPDATE parking_slots
                SET status = 'Available'
                WHERE slot_id = %s
            """, (slot_id,))

            cursor.execute("""
                INSERT INTO payments
                (session_id, amount)
                VALUES (%s, %s)
            """, (session_id, total_fee))

            self.connection.commit()

            print("\nVehicle exited successfully!")
            print("Payment record saved successfully.")

        except Exception as error:
            self.connection.rollback()
            print("\nError processing vehicle exit:", error)

        finally:
            cursor.close()

    # --------------------------------------
    # VIEW PARKING HISTORY
    # --------------------------------------

    def view_history(self):

        print("\n========== PARKING HISTORY ==========\n")

        cursor = self.connection.cursor()

        try:
            cursor.execute("""
                SELECT
                    vehicles.plate_number,
                    vehicles.owner_name,
                    vehicles.vehicle_type,
                    parking_slots.slot_number,
                    parking_sessions.entry_time,
                    parking_sessions.exit_time,
                    parking_sessions.fee,
                    parking_sessions.status
                FROM parking_sessions
                JOIN vehicles
                    ON parking_sessions.vehicle_id = vehicles.vehicle_id
                JOIN parking_slots
                    ON parking_sessions.slot_id = parking_slots.slot_id
                ORDER BY parking_sessions.session_id DESC
            """)

            records = cursor.fetchall()

            if not records:
                print("No parking history available.")

            else:

                for record in records:

                    vehicle_type = (
                        "Bike" if record[2] == "Motorcycle"
                        else record[2]
                    )

                    print("----------------------------------------")
                    print("Vehicle Number :", record[0])
                    print("Owner Name     :", record[1])
                    print("Vehicle Type   :", vehicle_type)
                    print("Parking Slot   :", record[3])
                    print("Entry Time     :", record[4])
                    print("Exit Time      :", record[5] or "Not exited")
                    print("Parking Fee    : NPR", record[6])
                    print("Status         :", record[7])

                print("----------------------------------------")

        except Exception as error:
            print("\nError displaying history:", error)

        finally:
            cursor.close()

    # --------------------------------------
    # VIEW PAYMENT DETAILS
    # --------------------------------------

    def view_payments(self):

        print("\n========== PAYMENT DETAILS ==========\n")

        cursor = self.connection.cursor()

        try:
            cursor.execute("""
                SELECT
                    payments.payment_id,
                    vehicles.plate_number,
                    payments.amount,
                    payments.payment_date
                FROM payments
                JOIN parking_sessions
                    ON payments.session_id = parking_sessions.session_id
                JOIN vehicles
                    ON parking_sessions.vehicle_id = vehicles.vehicle_id
                ORDER BY payments.payment_id DESC
            """)

            records = cursor.fetchall()

            if not records:
                print("No payment records available.")

            else:

                for record in records:

                    print("----------------------------------------")
                    print("Payment ID     :", record[0])
                    print("Vehicle Number :", record[1])
                    print("Amount         : NPR", record[2])
                    print("Payment Date   :", record[3])

                print("----------------------------------------")

        except Exception as error:
            print("\nError displaying payments:", error)

        finally:
            cursor.close()


# ==========================================
# MAIN PROGRAM
# ==========================================

def pause():
    input("\nPress Enter to return to the main menu...")


def main():

    connection = connect_database()

    if connection is None:
        print("Unable to connect to the database.")
        return

    try:

        manager = ParkingManager(connection)

        manager.initialize_slots()

        while True:

            print("\n========================================")
            print("       PARKING MANAGEMENT SYSTEM")
            print("========================================")

            print("1. Park a Vehicle")
            print("2. View Parking Slots")
            print("3. Exit a Vehicle")
            print("4. View Parking History")
            print("5. View Payment Details")
            print("6. Exit Program")

            print("========================================")

            choice = input("Enter your choice: ").strip()

            if choice == "1":
                manager.park_vehicle()
                pause()

            elif choice == "2":
                manager.view_slots()
                pause()

            elif choice == "3":
                manager.exit_vehicle()
                pause()

            elif choice == "4":
                manager.view_history()
                pause()

            elif choice == "5":
                manager.view_payments()
                pause()

            elif choice == "6":
                print("\nThank you for using the Parking Management System!")
                break

            else:
                print("\nInvalid choice! Please enter a number from 1 to 6.")
                pause()

    except Exception as error:
        print("\nAn error occurred:", error)

    finally:
        connection.close()
        print("\nDatabase connection closed.")


if __name__ == "__main__":
    main()
