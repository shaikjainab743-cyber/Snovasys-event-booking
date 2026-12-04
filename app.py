
from flask import Flask, render_template, request
from database import get_db_connection, create_tables
from werkzeug.security import generate_password_hash

app = Flask(__name__)

create_tables()


def show_page(message=None):
    return render_template("events.html", message=message)


@app.route('/')
def home():
    return show_page()


@app.route('/database')
def database():
    return "Database connected successfully!"


@app.route('/events')
def events():
    return show_page()


@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')

        if not name or not email or not password:
            return show_page("Please fill in all registration details.")

        hashed_password = generate_password_hash(password)
        conn = get_db_connection()

        try:
            conn.execute(
                """
                INSERT INTO users (name, email, password)
                VALUES (%s, %s, %s)
                """,
                (name, email, hashed_password)
            )
            conn.commit()
            return show_page("Registration successful!")

        except Exception as error:
            conn.rollback()
            print("Registration error:", error)
            return show_page(
                "Registration failed. Please check your details."
            )

        finally:
            conn.close()

    return show_page()


@app.route('/book/<int:event_id>', methods=['GET', 'POST'])
def book(event_id):

    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        seats_text = request.form.get('seats')

        if not name or not email or not seats_text:
            return show_page("Please fill in all booking details.")

        try:
            seats = int(seats_text)
        except ValueError:
            return show_page("Please enter a valid number of seats.")

        if seats < 1:
            return show_page("Please select at least one seat.")

        conn = get_db_connection()

        try:
            user = conn.execute(
                "SELECT id FROM users WHERE email = %s AND name = %s",
                (email, name)
            ).fetchone()

            if user is None:
                conn.rollback()
                return show_page(
                    "Please register with this name and email first."
                )

            event = conn.execute(
                "SELECT id FROM events WHERE id = %s FOR UPDATE",
                (event_id,)
            ).fetchone()

            if event is None:
                conn.rollback()
                return show_page("Event not found.")

            booking_key = f"{user['id']}-{event_id}"

            existing = conn.execute(
                "SELECT id, seats FROM bookings WHERE booking_key = %s",
                (booking_key,)
            ).fetchone()

            if existing:
                conn.commit()
                return show_page(
                    f"Booking already exists. "
                    f"Booking ID: {existing['id']}, "
                    f"Seats: {existing['seats']}"
                )

            result = conn.execute(
                """
                UPDATE events
                SET remaining = remaining - %s
                WHERE id = %s AND remaining >= %s
                """,
                (seats, event_id, seats)
            )

            if result.rowcount != 1:
                conn.rollback()
                return show_page("Not enough seats available.")

            cursor = conn.execute(
                """
                INSERT INTO bookings
                (user_id, event_id, booking_key, seats)
                VALUES (%s, %s, %s, %s)
                RETURNING id
                """,
                (user['id'], event_id, booking_key, seats)
            )

            booking_id = cursor.fetchone()['id']
            conn.commit()

            return show_page(
                f"Booking successful! Booking ID: {booking_id}"
            )

        except Exception as error:
            conn.rollback()
            print("Booking error:", error)
            return show_page("Booking failed. Please try again.")

        finally:
            conn.close()

    return show_page()


if __name__ == '__main__':
    app.run(
        host='127.0.0.1',
        port=5000,
        debug=False,
        threaded=True,
        use_reloader=False
    )
