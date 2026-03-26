import os
import sqlite3
import uuid
from flask import (
    Flask, render_template, request, redirect, url_for, g, flash
)
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(24).hex())

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "cars.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB

BRANDS = [
    "Toyota", "BMW", "Mercedes-Benz", "Honda", "Ford",
    "Audi", "Hyundai", "Chevrolet", "Nissan", "Kia",
    "Volkswagen", "Tesla", "Mazda", "Subaru", "Lexus",
]

TITLE_STATUSES = ["Clean", "Rebuilt", "Salvage"]

BRAND_COLORS = {
    "Toyota": "#EB0A1E", "BMW": "#0066B1", "Mercedes-Benz": "#333333",
    "Honda": "#CC0000", "Ford": "#003478", "Audi": "#BB0A30",
    "Hyundai": "#002C5F", "Chevrolet": "#D1A730", "Nissan": "#C3002F",
    "Kia": "#05141F", "Volkswagen": "#001E50", "Tesla": "#CC0000",
    "Mazda": "#910000", "Subaru": "#013C74", "Lexus": "#1A1A1A",
}


# ── Database helpers ──────────────────────────────────────────────


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    db.execute("""
        CREATE TABLE IF NOT EXISTS cars (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            brand           TEXT    NOT NULL,
            model           TEXT    NOT NULL,
            year            INTEGER,
            price           REAL,
            mileage         INTEGER,
            fuel_type       TEXT,
            transmission    TEXT,
            color           TEXT,
            features        TEXT,
            description     TEXT,
            image_filename  TEXT,
            title_status    TEXT    DEFAULT 'Clean',
            created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    db.commit()

    row = db.execute("SELECT COUNT(*) FROM cars").fetchone()
    if row[0] == 0:
        seed_database(db)

    db.close()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ── Seed data ─────────────────────────────────────────────────────


def seed_database(db):
    #                brand, model, year, price, mileage, fuel, trans, color, features, description, title_status
    cars = [
        ("Toyota", "Camry", 2023, 28999, 12000, "Petrol", "Automatic", "White",
         "Adaptive Cruise Control, Lane Departure Warning, Apple CarPlay",
         "Well-maintained 2023 Toyota Camry with low mileage. Single owner, full service history. Perfect family sedan with excellent fuel economy.",
         "Clean"),
        ("Toyota", "RAV4", 2022, 34500, 25000, "Hybrid", "Automatic", "Silver",
         "All-Wheel Drive, Blind Spot Monitor, Heated Seats",
         "Reliable Toyota RAV4 Hybrid with great fuel efficiency. Spacious interior, perfect for adventure seekers and daily commuters alike.",
         "Clean"),
        ("BMW", "3 Series", 2023, 45999, 8000, "Petrol", "Automatic", "Black",
         "M Sport Package, Leather Interior, Navigation, Sunroof",
         "Stunning BMW 330i M Sport in pristine condition. Turbocharged engine delivers exhilarating performance with luxury comfort.",
         "Clean"),
        ("BMW", "X5", 2021, 58900, 35000, "Diesel", "Automatic", "Dark Blue",
         "Panoramic Roof, Harman Kardon Sound, 360 Camera, Air Suspension",
         "Premium BMW X5 xDrive with every option ticked. Powerful diesel engine, perfect blend of luxury SUV comfort and driving dynamics.",
         "Rebuilt"),
        ("Mercedes-Benz", "C-Class", 2023, 47500, 10000, "Petrol", "Automatic", "Silver",
         "AMG Line, Burmester Sound, Digital Cockpit, Ambient Lighting",
         "Elegant Mercedes C300 AMG Line with the latest tech. Refined luxury sedan that turns heads everywhere it goes.",
         "Clean"),
        ("Mercedes-Benz", "GLE", 2022, 72000, 18000, "Diesel", "Automatic", "White",
         "4MATIC, MBUX System, Heated/Ventilated Seats, Air Suspension",
         "Commanding Mercedes GLE 400d with exceptional presence. Loaded with technology, spacious 7-seat configuration available.",
         "Clean"),
        ("Honda", "Civic", 2024, 26500, 5000, "Petrol", "CVT", "Red",
         "Honda Sensing Suite, Wireless CarPlay, LED Headlights",
         "Nearly new Honda Civic with sporty design. Renowned reliability meets modern styling. Fun to drive with excellent safety ratings.",
         "Clean"),
        ("Honda", "CR-V", 2023, 36800, 15000, "Hybrid", "Automatic", "Grey",
         "AWD, Wireless Charging, Power Tailgate, Panoramic Roof",
         "Popular Honda CR-V Hybrid combining efficiency with practicality. Spacious cargo area, advanced driver assistance features included.",
         "Rebuilt"),
        ("Ford", "Mustang", 2022, 42000, 20000, "Petrol", "Manual", "Yellow",
         "GT Premium, V8 Engine, Brembo Brakes, Active Exhaust",
         "Iconic Ford Mustang GT in striking Grabber Yellow. 5.0L V8 produces an incredible 450hp. A true American muscle car experience.",
         "Clean"),
        ("Ford", "F-150", 2023, 55000, 12000, "Petrol", "Automatic", "Blue",
         "Lariat Trim, FX4 Off-Road, 360 Camera, B&O Sound System",
         "America's best-selling truck loaded with premium features. Powerful EcoBoost engine, luxurious Lariat interior, ready for work or play.",
         "Salvage"),
        ("Audi", "A4", 2023, 43900, 9000, "Petrol", "Automatic", "Grey",
         "S Line, Virtual Cockpit, Matrix LED, Quattro AWD",
         "Sophisticated Audi A4 S Line with Quattro all-wheel drive. Premium build quality, cutting-edge technology, and refined driving experience.",
         "Clean"),
        ("Audi", "Q7", 2022, 65000, 22000, "Diesel", "Automatic", "Black",
         "7 Seats, Adaptive Air Suspension, Head-Up Display, Bang & Olufsen",
         "Imposing Audi Q7 with full-size luxury SUV credentials. Seven genuine seats, powerful diesel engine, and flagship-level equipment.",
         "Clean"),
        ("Hyundai", "Tucson", 2024, 32000, 3000, "Hybrid", "Automatic", "Green",
         "Parametric Design, Digital Key, Bose Sound, Ventilated Seats",
         "Award-winning Hyundai Tucson Hybrid with futuristic design. Exceptionally low mileage, industry-leading warranty, and packed with tech.",
         "Clean"),
        ("Hyundai", "Ioniq 5", 2023, 48500, 11000, "Electric", "Automatic", "Matte Grey",
         "Long Range, 800V Charging, Vehicle-to-Load, Relaxation Seats",
         "Revolutionary Hyundai Ioniq 5 electric crossover. Ultra-fast charging capability, retro-futuristic design, and zero-emission driving.",
         "Rebuilt"),
        ("Tesla", "Model 3", 2023, 41000, 15000, "Electric", "Automatic", "White",
         "Long Range, Autopilot, Glass Roof, Premium Audio",
         "Popular Tesla Model 3 Long Range with Autopilot. Over-the-air updates keep the car fresh. Instant torque and minimal running costs.",
         "Clean"),
        ("Chevrolet", "Corvette", 2022, 69000, 8000, "Petrol", "Automatic", "Red",
         "Stingray, Mid-Engine, Magnetic Ride, Performance Exhaust",
         "Mid-engine Chevrolet Corvette Stingray in Torch Red. Supercar performance at an attainable price. 495hp V8, head-turning design.",
         "Clean"),
        ("Nissan", "Altima", 2023, 27500, 14000, "Petrol", "CVT", "Blue",
         "ProPilot Assist, Bose Audio, Zero Gravity Seats, AWD",
         "Comfortable Nissan Altima with intelligent AWD. Smooth CVT transmission, excellent highway comfort, and modern safety tech throughout.",
         "Salvage"),
        ("Kia", "EV6", 2023, 52000, 7000, "Electric", "Automatic", "White",
         "GT-Line, 800V Ultra-Fast Charging, Augmented Reality HUD",
         "Award-winning Kia EV6 GT-Line with stunning performance. Charges from 10-80% in just 18 minutes. Sleek crossover design.",
         "Clean"),
        ("Volkswagen", "Golf GTI", 2023, 35500, 6000, "Petrol", "Automatic", "Red",
         "Digital Cockpit Pro, DCC Adaptive Dampers, Harman Kardon",
         "The benchmark hot hatch — Volkswagen Golf GTI. Turbocharged 2.0L engine, precise handling, and iconic plaid seats. Pure driving joy.",
         "Rebuilt"),
        ("Mazda", "CX-5", 2024, 33000, 2000, "Petrol", "Automatic", "Soul Red",
         "Premium Plus, Bose Audio, Head-Up Display, 360 Camera",
         "Beautiful Mazda CX-5 in signature Soul Red Crystal. Premium feel that rivals luxury brands. Skyactiv technology for engaging drives.",
         "Clean"),
    ]

    for car in cars:
        db.execute(
            """INSERT INTO cars
               (brand, model, year, price, mileage, fuel_type, transmission,
                color, features, description, title_status, image_filename)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (*car, None),
        )
    db.commit()


# ── Routes ────────────────────────────────────────────────────────


@app.route("/")
def index():
    db = get_db()
    selected_brand = request.args.get("brand", "")
    selected_title = request.args.get("title", "")

    if selected_brand and selected_title:
        cars = db.execute(
            "SELECT * FROM cars WHERE brand = ? AND title_status = ? ORDER BY created_at DESC",
            (selected_brand, selected_title),
        ).fetchall()
    elif selected_brand:
        cars = db.execute(
            "SELECT * FROM cars WHERE brand = ? ORDER BY created_at DESC",
            (selected_brand,),
        ).fetchall()
    else:
        cars = db.execute(
            "SELECT * FROM cars ORDER BY created_at DESC"
        ).fetchall()

    return render_template(
        "index.html", cars=cars, brands=BRANDS, selected_brand=selected_brand,
        brand_colors=BRAND_COLORS, title_statuses=TITLE_STATUSES,
        selected_title=selected_title,
    )


@app.route("/search")
def search():
    query = request.args.get("q", "").strip()
    cars = []
    if query:
        db = get_db()
        like = f"%{query}%"
        cars = db.execute(
            """SELECT * FROM cars
               WHERE brand       LIKE ?
                  OR model       LIKE ?
                  OR description LIKE ?
                  OR features    LIKE ?
               ORDER BY created_at DESC""",
            (like, like, like, like),
        ).fetchall()

    return render_template("search.html", cars=cars, query=query, brands=BRANDS)


@app.route("/car/<int:car_id>")
def car_detail(car_id):
    db = get_db()
    car = db.execute("SELECT * FROM cars WHERE id = ?", (car_id,)).fetchone()
    if car is None:
        flash("Car not found.", "error")
        return redirect(url_for("index"))
    return render_template("car_detail.html", car=car)


@app.route("/add", methods=["GET", "POST"])
def add_car():
    if request.method == "POST":
        brand = request.form.get("brand", "").strip()
        model = request.form.get("model", "").strip()
        year = request.form.get("year", type=int)
        price = request.form.get("price", type=float)
        mileage = request.form.get("mileage", type=int)
        fuel_type = request.form.get("fuel_type", "").strip()
        transmission = request.form.get("transmission", "").strip()
        color = request.form.get("color", "").strip()
        features = request.form.get("features", "").strip()
        description = request.form.get("description", "").strip()
        title_status = request.form.get("title_status", "Clean").strip()

        if not brand or not model:
            flash("Brand and Model are required.", "error")
            return redirect(url_for("add_car"))

        image_filename = None
        file = request.files.get("image")
        if file and file.filename and allowed_file(file.filename):
            ext = file.filename.rsplit(".", 1)[1].lower()
            image_filename = f"{uuid.uuid4().hex}.{ext}"
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], image_filename))

        db = get_db()
        db.execute(
            """INSERT INTO cars
               (brand, model, year, price, mileage, fuel_type, transmission,
                color, features, description, title_status, image_filename)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (brand, model, year, price, mileage, fuel_type, transmission,
             color, features, description, title_status, image_filename),
        )
        db.commit()
        flash("Car listed successfully!", "success")
        return redirect(url_for("index"))

    return render_template("add_car.html", brands=BRANDS, title_statuses=TITLE_STATUSES)


@app.route("/delete/<int:car_id>", methods=["POST"])
def delete_car(car_id):
    db = get_db()
    car = db.execute("SELECT image_filename FROM cars WHERE id = ?", (car_id,)).fetchone()
    if car and car["image_filename"]:
        img_path = os.path.join(app.config["UPLOAD_FOLDER"], car["image_filename"])
        if os.path.exists(img_path):
            os.remove(img_path)
    db.execute("DELETE FROM cars WHERE id = ?", (car_id,))
    db.commit()
    flash("Car removed.", "success")
    return redirect(url_for("index"))


# ── Bootstrap ─────────────────────────────────────────────────────

with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
