import json, os, random
from datetime import datetime

DATA_FILE = "rapido_data.json"
VEHICLE_RATES = {
    "BIKE": {"base": 20.0, "per_km": 6.0},
    "AUTO": {"base": 30.0, "per_km": 11.0},
    "CAB":  {"base": 50.0, "per_km": 16.0}
}


class RapidoError(Exception):
    pass


class RapidoSystem:
    def __init__(self):
        self.routes = {}      # (pickup, drop) -> distance_km
        self.captains = {}    # captain_id -> dict
        self.rides = {}       # ride_id -> dict
        self.load_default_data()

    def load_default_data(self):
        route_list = [
            ("Hoskote", "Whitefield", 14.0),
            ("Whitefield", "Indiranagar", 12.5),
            ("Indiranagar", "MG Road", 4.5),
            ("Majestic", "MSRUAS Campus", 9.0),
            ("Electronic City", "Silk Board", 10.0),
            ("Koramangala", "HSR Layout", 5.0)
        ]
        for p, d, km in route_list:
            self.routes[(p.lower(), d.lower())] = (p, d, km)
            self.routes[(d.lower(), p.lower())] = (d, p, km)

        captain_list = [
            ("CAP101", "Ramesh Kumar", "BIKE", "KA-53-EQ-4120", 4.8, True),
            ("CAP102", "Suresh Babu", "BIKE", "KA-03-JH-8891", 4.6, True),
            ("CAP103", "Manjunath V", "AUTO", "KA-05-AF-3319", 4.7, True),
            ("CAP104", "Arjun Shetty", "CAB",  "KA-01-MN-7742", 4.9, True)
        ]
        for cid, name, vtype, plate, rating, avail in captain_list:
            self.captains[cid] = {
                "name": name, "vtype": vtype, "plate": plate,
                "rating": rating, "available": avail
            }
    def estimate_fare(self, pickup, drop, vtype):
        p_key, d_key = pickup.strip().lower(), drop.strip().lower()
        if not p_key or not d_key:
            raise RapidoError("Pickup and drop locations cannot be empty")
        if p_key == d_key:
            raise RapidoError("Pickup and drop locations cannot be the same")
        if (p_key, d_key) not in self.routes:
            raise RapidoError("Route not serviceable between given locations")
        vtype = vtype.strip().upper()
        if vtype not in VEHICLE_RATES:
            raise RapidoError("Invalid vehicle type, choose BIKE, AUTO, or CAB")

        p_name, d_name, dist = self.routes[(p_key, d_key)]
        rate = VEHICLE_RATES[vtype]
        fare = round(rate["base"] + dist * rate["per_km"], 2)
        return p_name, d_name, dist, fare
    
    def book_ride(self, rider_name, phone, pickup, drop, vtype, promo=""):
        if not rider_name.strip() or not rider_name.replace(" ", "").isalpha():
            raise RapidoError("Invalid rider name")
        if not phone.isdigit() or len(phone) != 10:
            raise RapidoError("Invalid 10-digit mobile number")

        vtype = vtype.strip().upper()
        p_name, d_name, dist, fare = self.estimate_fare(pickup, drop, vtype)

        # Find first available captain for the requested vehicle type
        assigned_cid = None
        for cid, cap in self.captains.items():
            if cap["vtype"] == vtype and cap["available"]:
                assigned_cid = cid
                break
        if assigned_cid is None:
            raise RapidoError("No %s captains available right now" % vtype)

        discount = 0.0
        if promo.strip().upper() == "RAPIDO20":
            discount = round(min(fare * 0.20, 40.0), 2)
        final_fare = round(fare - discount, 2)

        ride_id = "RPD" + str(random.randint(100000, 999999))
        otp = str(random.randint(1000, 9999))
        self.captains[assigned_cid]["available"] = False

        self.rides[ride_id] = {
            "rider": rider_name.title(),
            "phone": phone,
            "pickup": p_name,
            "drop": d_name,
            "distance": dist,
            "vtype": vtype,
            "captain_id": assigned_cid,
            "captain_name": self.captains[assigned_cid]["name"],
            "plate": self.captains[assigned_cid]["plate"],
            "otp": otp,
            "fare": final_fare,
            "status": "BOOKED",
            "time": datetime.now().strftime("%d-%m-%Y %H:%M")
        }
        return ride_id
    def complete_ride(self, ride_id, entered_otp):
        ride = self.rides.get(ride_id)
        if ride is None:
            raise RapidoError("Ride ID not found")
        if ride["status"] != "BOOKED":
            raise RapidoError("Cannot complete ride in %s state" % ride["status"])
        if str(entered_otp).strip() != ride["otp"]:
            raise RapidoError("Invalid Start OTP")
            ride["status"] = "COMPLETED"
            self.captains[ride["captain_id"]]["available"] = True
            return ride["fare"]
    
    def cancel_ride(self, ride_id):
        ride = self.rides.get(ride_id)
        if ride is None:
            raise RapidoError("Ride ID not found")
        if ride["status"] == "CANCELLED":
            raise RapidoError("Ride is already cancelled")
        if ride["status"] == "COMPLETED":
            raise RapidoError("Completed ride cannot be cancelled")

        ride["status"] = "CANCELLED"
        self.captains[ride["captain_id"]]["available"] = True
        cancel_fee = 15.0 if ride["fare"] >= 50.0 else 0.0
        return cancel_fee
    def get_ride(self, ride_id):
        if ride_id not in self.rides:
            raise RapidoError("Ride ID not found")
        return self.rides[ride_id]
    def save(self, path=DATA_FILE):
        serial_routes = {f"{k[0]}|{k[1]}": v for k, v in self.routes.items()}
        with open(path, "w") as f:
            json.dump({
                "routes": serial_routes,
                "captains": self.captains,
                "rides": self.rides
            }, f, indent=2)
    def load(self, path=DATA_FILE):
        if not os.path.exists(path):
            raise RapidoError("No saved data file found")
        with open(path) as f:
            d = json.load(f)
        self.routes = {tuple(k.split("|")): tuple(v) for k, v in d["routes"].items()}
        self.captains = d["captains"]
        self.rides = d["rides"]

def menu():
    rs = RapidoSystem()
    while True:
        print("\n===== RAPIDO RIDE BOOKING SYSTEM =====")
        print("1.Fare estimate  2.Book ride      3.Complete ride")
        print("4.Cancel ride    5.Ride status    6.Save & Exit")
        ch = input("Enter choice: ").strip()
        try:
            if ch == "1":
                p, d, km, fare = rs.estimate_fare(
                    input("Pickup: "), input("Drop: "), input("Vehicle (BIKE/AUTO/CAB): ")
                )
                print(f"{p} -> {d} ({km} km) | Estimated Fare: Rs. {fare}")
            elif ch == "2":
                rid = rs.book_ride(
                    input("Rider Name: "), input("Mobile (10-digit): "),
                    input("Pickup: "), input("Drop: "),
                    input("Vehicle (BIKE/AUTO/CAB): "), input("Promo Code (optional): ")
                )
                r = rs.rides[rid]
                print(f"Ride Booked! ID: {rid} | OTP: {r['otp']} | Captain: {r['captain_name']} ({r['plate']}) | Fare: Rs. {r['fare']}")
            elif ch == "3":
                fare = rs.complete_ride(input("Ride ID: ").strip().upper(), input("Start OTP: ").strip())
                print(f"Ride Completed! Please pay Rs. {fare}")
            elif ch == "4":
                fee = rs.cancel_ride(input("Ride ID: ").strip().upper())
                print(f"Ride Cancelled. Cancellation Fee: Rs. {fee}")
            elif ch == "5":
                r = rs.get_ride(input("Ride ID: ").strip().upper())
                print(f"{r['rider']} | {r['pickup']} -> {r['drop']} | {r['vtype']} | {r['status']} | Rs. {r['fare']}")
            elif ch == "6":
                rs.save()
                print("Data saved. Thank you for riding with Rapido!")
                break
            else:
                print("Invalid choice, try again")
        except RapidoError as e:
            print("Error:", e)
if __name__ == "__main__":
    menu()