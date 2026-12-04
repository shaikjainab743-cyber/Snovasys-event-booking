
import urllib.request
import urllib.parse
import urllib.error
import sqlite3
from concurrent.futures import ThreadPoolExecutor

URL = "http://127.0.0.1:5000/book/1"

# Create fresh test users automatically
conn = sqlite3.connect("booking.db", timeout=30)

test_users = [
    ("ConcurrentUser1", "concurrent1_test@gmail.com"),
    ("ConcurrentUser2", "concurrent2_test@gmail.com")
]

for name, email in test_users:
    conn.execute(
        """
        INSERT OR IGNORE INTO users (name, email, password)
        VALUES (?, ?, ?)
        """,
        (name, email, "test-password")
    )

conn.commit()

users = conn.execute(
    """
    SELECT name, email FROM users
    WHERE email IN (?, ?)
    """,
    ("concurrent1_test@gmail.com", "concurrent2_test@gmail.com")
).fetchall()

conn.close()


def make_booking(user):
    data = urllib.parse.urlencode({
        "name": user[0],
        "email": user[1],
        "seats": "1"
    }).encode()

    req = urllib.request.Request(
        URL,
        data=data,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.read().decode()

    except urllib.error.HTTPError as error:
        return error.read().decode()

    except Exception as error:
        return str(error)


print("Starting concurrent booking test...")

with ThreadPoolExecutor(max_workers=2) as executor:
    results = list(executor.map(make_booking, users))

for number, result in enumerate(results, start=1):
    print(f"User {number}: {result}")

print("Concurrent booking test completed.")
