import json
import os

class Trip:
    def __init__(self, trip_id, origin, destination, capacity, fare):
        self.trip_id = trip_id
        self.origin = origin
        self.destination = destination
        self.capacity = capacity
        self.fare = fare
        self.seats = [0] * capacity

    def is_free(self, seat):
        return 1 <= seat <= self.capacity and self.seats[seat - 1] == 0

    def reserve_seat(self, res_id, seat):
        if not self.is_free(seat):
            return False
        self.seats[seat - 1] = res_id
        return True

    def release(self, res_id):
        released = 0
        for i in range(self.capacity):
            if self.seats[i] == res_id:
                self.seats[i] = 0
                released += 1
        return released

    def free_seats(self):
        return [i + 1 for i in range(self.capacity) if self.seats[i] == 0]

    def percent_filled(self):
        if self.capacity == 0:
            return 0.0
        taken = self.capacity - len(self.free_seats())
        return taken / self.capacity * 100

    def find_block(self, size):
        if size < 1:
            return 0
        run = 0                    
        for i in range(self.capacity):
            if self.seats[i] == 0:
                run += 1
            else:
                run = 0
            if run == size:

                return i - size + 2   
        return 0

    def longest_free_block(self):
        best_start = 0
        best_length = 0
        run = 0
        for i in range(self.capacity):
            if self.seats[i] == 0:
                run += 1
                if run > best_length:
                    best_length = run
                    best_start = i - run + 2
            else:
                run = 0
        return best_start, best_length

    def set_fare(self, new_fare):
        if new_fare < 0:
            return False
        self.fare = new_fare
        return True

    def seat_map(self):
        text = ""
        for i in range(self.capacity):
            if self.seats[i] == 0:
                text += "[" + str(i + 1) + "] "
            else:
                text += "[X] "
        return text.strip()


class Reservation:
    def __init__(self, res_id, trip_id, seats, fare):
        self.res_id = res_id
        self.trip_id = trip_id
        self.seats = seats     
        self.fare = fare        

    def value(self):
        return len(self.seats) * self.fare

    def __str__(self):
        return (f"Reservation {self.res_id} on trip {self.trip_id}: "
                f"seats {self.seats}, fare {self.fare} each, "
                f"value {self.value():.2f}")


class ReservationManager:
    def __init__(self):
        self.trips = []
        self.reservations = []
        self.next_id = 1    

    def find_trip(self, trip_id):
        for trip in self.trips:
            if trip.trip_id == trip_id:
                return trip
        return None

    def find_reservation(self, res_id):
        for res in self.reservations:
            if res.res_id == res_id:
                return res
        return None

    def add_trip(self, trip_id, origin, destination, capacity, fare):
        if len(trip_id) == 0 or len(origin) == 0 or len(destination) == 0:
            return False, "Trip ID, origin and destination cannot be empty."
        if self.find_trip(trip_id) is not None:
            return False, f"Trip ID {trip_id} already exists."
        if capacity < 1:
            return False, "Capacity must be at least 1."
        if fare < 0:
            return False, "Fare cannot be negative."
        self.trips.append(Trip(trip_id, origin, destination, capacity, fare))
        return True, f"Trip {trip_id} added with {capacity} seats."

    def __record(self, trip, seats):
        res_id = self.next_id
        for seat in seats:
            trip.reserve_seat(res_id, seat)
        self.reservations.append(Reservation(res_id, trip.trip_id,
                                             seats, trip.fare))
        self.next_id += 1
        return res_id

    def reserve_seat(self, trip_id, seat):
        trip = self.find_trip(trip_id)
        if trip is None:
            return 0, f"Unknown trip {trip_id}."
        if seat < 1 or seat > trip.capacity:
            return 0, (f"Seat {seat} does not exist. "
                       f"Seats are numbered 1 to {trip.capacity}.")
        if not trip.is_free(seat):
            return 0, f"Seat {seat} is already reserved."
        res_id = self.__record(trip, [seat])
        return res_id, f"Reservation {res_id} created for seat {seat}."

    def reserve_group(self, trip_id, size):
        trip = self.find_trip(trip_id)
        if trip is None:
            return 0, f"Unknown trip {trip_id}."
        if size < 1:
            return 0, "Group size must be at least 1."
        start = trip.find_block(size)
        if start == 0:
            return 0, f"No block of {size} consecutive free seats on this trip."
        seats = [s for s in range(start, start + size)]
        res_id = self.__record(trip, seats)
        return res_id, (f"Reservation {res_id} created for seats "
                        f"{start} to {start + size - 1}.")

    def cancel_reservation(self, res_id):
        res = self.find_reservation(res_id)
        if res is None:
            return False, f"Unknown reservation {res_id}."
        trip = self.find_trip(res.trip_id)
        released = trip.release(res_id)
        self.reservations.remove(res)
        return True, f"Reservation {res_id} cancelled. {released} seat(s) released."

    def save_to_file(self, filename):
        data = {
            "trips": [],
            "reservations": [],
            "next_id": self.next_id
        }

        for trip in self.trips:
            data["trips"].append({
                "trip_id": trip.trip_id,
                "origin": trip.origin,
                "destination": trip.destination,
                "capacity": trip.capacity,
                "fare": trip.fare,
                "seats": trip.seats
            })

        for res in self.reservations:
            data["reservations"].append({
                "res_id": res.res_id,
                "trip_id": res.trip_id,
                "seats": res.seats,
                "fare": res.fare
            })

        with open(filename, "w") as file:
            json.dump(data, file, indent=4)

    def load_from_file(self, filename):
        with open(filename, "r") as file:
            data = json.load(file)

        loaded_trips = []
        loaded_reservations = []

        for item in data["trips"]:
            trip = Trip(
                item["trip_id"],
                item["origin"],
                item["destination"],
                item["capacity"],
                item["fare"]
            )
            trip.seats = item["seats"]

            if len(trip.seats) != trip.capacity:
                raise ValueError("Saved seat information does not match trip capacity.")

            loaded_trips.append(trip)

        for item in data["reservations"]:
            reservation = Reservation(
                item["res_id"],
                item["trip_id"],
                item["seats"],
                item["fare"]
            )
            loaded_reservations.append(reservation)

        self.trips = loaded_trips
        self.reservations = loaded_reservations
        self.next_id = data["next_id"]


    def trip_summary(self, trip_id):
        trip = self.find_trip(trip_id)
        if trip is None:
            return None
        start, length = trip.longest_free_block()
        return trip.free_seats(), trip.percent_filled(), start, length

    def reservation_value(self, res_id):
        res = self.find_reservation(res_id)
        if res is None:
            return None
        return res.value()

    def trip_reservations(self, trip_id):
        return [res for res in self.reservations if res.trip_id == trip_id]

    def trip_value(self, trip_id):
        total = 0
        for res in self.trip_reservations(trip_id):
            total += res.value()
        return total



def read_whole_number(prompt):
    text = input(prompt).strip()
    while not text.isdigit():
        print("Please enter a whole number (0 or more).")
        text = input(prompt).strip()
    return int(text)


def read_text(prompt):

    text = input(prompt).strip()
    while len(text) == 0:
        print("This cannot be empty.")
        text = input(prompt).strip()
    return text


def seats_to_text(seats):
    if len(seats) == 0:
        return "none"
    text = ""
    for seat in seats:
        text += str(seat) + " "
    return text.strip()


def show_menu():
    print()
    print("===== Trip Seat Reservation =====")
    print("1. List trips")
    print("2. Add a trip")
    print("3. Reserve a seat")
    print("4. Reserve consecutive seats for a group")
    print("5. Cancel a reservation")
    print("6. Trip report")
    print("7. Reservation value")
    print("8. Save data")
    print("9. Load data")
    print("0. Exit")


def list_trips(manager):
    if len(manager.trips) == 0:
        print("No trips stored.")
    for trip in manager.trips:
        print(f"{trip.trip_id}: {trip.origin} -> {trip.destination}, "
              f"{trip.capacity} seats, fare {trip.fare}")


def add_trip_menu(manager):
    trip_id = read_text("Trip ID: ").upper()
    origin = read_text("Origin: ")
    destination = read_text("Destination: ")
    capacity = read_whole_number("Seat capacity: ")
    fare = read_whole_number("Fare per seat: ")
    ok, message = manager.add_trip(trip_id, origin, destination, capacity, fare)
    print(message)


def reserve_seat_menu(manager):
    trip_id = read_text("Trip ID: ").upper()
    seat = read_whole_number("Seat number: ")
    res_id, message = manager.reserve_seat(trip_id, seat)
    print(message)


def reserve_group_menu(manager):
    trip_id = read_text("Trip ID: ").upper()
    size = read_whole_number("Group size: ")
    res_id, message = manager.reserve_group(trip_id, size)
    print(message)


def cancel_menu(manager):
    res_id = read_whole_number("Reservation ID: ")
    ok, message = manager.cancel_reservation(res_id)
    print(message)


def report_menu(manager):
    trip_id = read_text("Trip ID: ").upper()
    summary = manager.trip_summary(trip_id)
    if summary is None:
        print(f"Unknown trip {trip_id}.")
        return
    free, percent, start, length = summary
    trip = manager.find_trip(trip_id)
    print(f"Trip {trip.trip_id}: {trip.origin} -> {trip.destination}")
    print("Seats:", trip.seat_map())
    print("Free seats:", seats_to_text(free))
    print(f"Filled: {percent:.1f}%")
    if length == 0:
        print("Longest free block: none (the trip is full)")
    else:
        print(f"Longest free block: seats {start} to {start + length - 1} "
              f"({length} seats)")
    reservations = manager.trip_reservations(trip_id)
    if len(reservations) == 0:
        print("No reservations on this trip.")
    for res in reservations:
        print(res)
    print(f"Total reservation value: {manager.trip_value(trip_id):.2f}")


def value_menu(manager):
    res_id = read_whole_number("Reservation ID: ")
    value = manager.reservation_value(res_id)
    if value is None:
        print(f"Unknown reservation {res_id}.")
    else:
        print(f"Reservation {res_id} value: {value:.2f}")


def save_menu(manager):
    filename = "trip_data.json"
    try:
        manager.save_to_file(filename)
        print(f"Data saved successfully in {filename}.")
    except OSError:
        print("Error: Could not save the data.")


def load_menu(manager):
    filename = "trip_data.json"
    try:
        manager.load_from_file(filename)
        print(f"Data loaded successfully from {filename}.")
    except FileNotFoundError:
        print("No saved data file was found.")
    except (json.JSONDecodeError, KeyError, TypeError, ValueError):
        print("Error: The saved data file is invalid or damaged.")
    except OSError:
        print("Error: Could not load the data.")


def load_sample_data(manager):
    manager.add_trip("T101", "Beirut", "Tripoli", 10, 15)
    manager.add_trip("T102", "Beirut", "Sidon", 8, 10)
    manager.add_trip("T103", "Beirut", "Tyre", 12, 12)
    manager.reserve_seat("T101", 3)
    manager.reserve_seat("T101", 4)
    manager.reserve_group("T102", 3)


def main():
    manager = ReservationManager()
    if os.path.exists("trip_data.json"):
        try:
            manager.load_from_file("trip_data.json")
            print("Previously saved data loaded.")
        except (json.JSONDecodeError, KeyError, TypeError, ValueError, OSError):
            print("Saved data could not be loaded. Starting with sample data.")
            load_sample_data(manager)
    else:
        load_sample_data(manager)
    choice = ""
    while choice != "0":
        show_menu()
        choice = input("Choose an option: ").strip()
        if choice == "1":
            list_trips(manager)
        elif choice == "2":
            add_trip_menu(manager)
        elif choice == "3":
            reserve_seat_menu(manager)
        elif choice == "4":
            reserve_group_menu(manager)
        elif choice == "5":
            cancel_menu(manager)
        elif choice == "6":
            report_menu(manager)
        elif choice == "7":
            value_menu(manager)
        elif choice == "8":
            save_menu(manager)
        elif choice == "9":
            load_menu(manager)
        elif choice == "0":
            print("Goodbye.")
        else:
            print("Invalid choice. Please enter a number from 0 to 9.")


if __name__ == "__main__":
    main()
