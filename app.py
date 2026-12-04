
from flask import Flask, render_template, request
from database import get_db_connection, create_tables
from werkzeug.security import generate_password_hash

app = Flask(__name__)

# Create database tables automatically
create_tables()


@app.route('/')
def home():
    return "Welcome to Snovasys Hackathon!"


@app.route('/database')
def database():
    return "Database connected successfully!"


@app.route('/events')
def events():
    return render_template('events.html')


@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')

        if not name or not email or not password:
            return "Please fill in all registration details."

        hashed_password = generate_password_hash(password)
        conn = get_db_connection()

        try:
            conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, hashed_password)
            )
            conn.commit()
            return "Registration successful!"

        except Exception as error:
            conn.rollback()
            print("Registration error:", error)
            return "Registration failed. Please check your details."

        finally:
            conn.close()

    return render_template('register.html')


@app.route('/book/<int:event_id>', methods=['GET', 'POST'])
def book(event_id):

    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        seats_text = request.form.get('seats')

        if not name or not email or not seats_text:
            return "Please fill in all booking details."

        try:
            seats = int(seats_text)
        except ValueError:
            return "Please enter a valid number of seats."

        if seats < 1:
            return "Please select at least one seat."

        conn = get_db_connection()

        try:
            conn.execute("BEGIN IMMEDIATE")

            user = conn.execute(
                "SELECT id FROM users WHERE email = ? AND name = ?",
                (email, name)
            ).fetchone()

            if user is None:
                conn.rollback()
                return "Please register with this name and email first."

            event = conn.execute(
                "SELECT id FROM events WHERE id = ?",
                (event_id,)
            ).fetchone()

            if event is None:
                conn.rollback()
                return "Event not found."

            booking_key = f"{user['id']}-{event_id}"

            existing = conn.execute(
                "SELECT id, seats FROM bookings WHERE booking_key = ?",
                (booking_key,)
            ).fetchone()

            # Prevent duplicate bookings when a request is retried
            if existing:
                conn.commit()
                return (
                    f"Booking already exists. "
                    f"Original booking ID: {existing['id']}, "
                    f"Seats: {existing['seats']}"
                )

            # Reduce seats only when enough seats are available
            result = conn.execute(
                """
                UPDATE events
                SET remaining = remaining - ?
                WHERE id = ? AND remaining >= ?
                """,
                (seats, event_id, seats)
            )

            if result.rowcount != 1:
                conn.rollback()
                return "Not enough seats available."

            cursor = conn.execute(
                """
                INSERT INTO bookings
                (user_id, event_id, booking_key, seats)
                VALUES (?, ?, ?, ?)
                """,
                (user['id'], event_id, booking_key, seats)
            )

            booking_id = cursor.lastrowid
            conn.commit()

            return f"Booking successful! Booking ID: {booking_id}"

        except Exception as error:
            conn.rollback()
            print("Booking error:", error)
            return "Booking failed. Please try again."

        finally:
            conn.close()

    return f"Booking page for event {event_id}"


if __name__ == '__main__':
    app.run(
        host='127.0.0.1',
        port=5000,
        debug=False,
        threaded=True,
        use_reloader=False
    )
