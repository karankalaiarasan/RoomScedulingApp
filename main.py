import json
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

from firestore_services import (
    create_room_safe,
    list_rooms,
    create_booking_safe,
    list_user_bookings_all_rooms,
    list_user_bookings_for_room,
    get_booking,
    delete_booking_safe,
    update_booking,
    get_room,
    room_has_any_bookings,
    delete_room_safe,
    list_all_bookings_for_day,
    list_all_bookings_for_room,
    get_room_occupancy_next_5_days,
    get_earliest_free_slots_next_5_days,
    get_room_calendar_next_5_days
)

from settings import FIREBASE_CONFIG


# ---------- RESPONSE HELPERS ----------
def json_response(start_response, status, data):
    body = json.dumps(data).encode("utf-8")
    headers = [
        ("Content-Type", "application/json"),
        ("Content-Length", str(len(body)))
    ]
    start_response(status, headers)
    return [body]


def html_response(start_response, html):
    body = html.encode("utf-8")
    headers = [
        ("Content-Type", "text/html; charset=utf-8"),
        ("Content-Length", str(len(body)))
    ]
    start_response("200 OK", headers)
    return [body]


def serve_static(start_response, path):
    file_path = path.lstrip("/")
    try:
        with open(file_path, "rb") as f:
            content = f.read()

        if file_path.endswith(".js"):
            content_type = "application/javascript"
        elif file_path.endswith(".css"):
            content_type = "text/css"
        else:
            content_type = "application/octet-stream"

        headers = [
            ("Content-Type", content_type),
            ("Content-Length", str(len(content)))
        ]
        start_response("200 OK", headers)
        return [content]

    except FileNotFoundError:
        return json_response(start_response, "404 Not Found", {"error": "File not found"})


# ---------- MAIN APP ----------
def app(environ, start_response):
    method = environ["REQUEST_METHOD"]
    path = environ.get("PATH_INFO", "/")

    # ---------- STATIC ----------
    if path.startswith("/static/"):
        return serve_static(start_response, path)

    # ---------- HOME ----------
    if path == "/" and method == "GET":
        with open("templates/index.html", "r", encoding="utf-8") as f:
            html = f.read()

        html = html.replace(
            "__FIREBASE_CONFIG__",
            json.dumps(FIREBASE_CONFIG).replace('"', '\\"')
        )

        return html_response(start_response, html)

    # ---------- EDIT PAGE ----------
    if path == "/edit-booking" and method == "GET":
        params = parse_qs(environ.get("QUERY_STRING", ""))

        room_name = params.get("roomName", [""])[0]
        date = params.get("date", [""])[0]
        booking_id = params.get("bookingId", [""])[0]
        user_email = params.get("userEmail", [""])[0]

        booking = get_booking(room_name, date, booking_id)

        if not booking:
            return json_response(start_response, "404 Not Found", {"error": "Booking not found"})

        if booking["userEmail"].lower() != user_email.lower():
            return json_response(start_response, "403 Forbidden", {"error": "Unauthorized"})

        with open("templates/edit_booking.html", "r", encoding="utf-8") as f:
            html = f.read()

        replacements = {
            "__FIREBASE_CONFIG__": json.dumps(FIREBASE_CONFIG).replace('"', '\\"'),
            "__ROOM_NAME__": booking["roomName"],
            "__DATE__": booking["date"],
            "__START_TIME__": booking["startTime"],
            "__END_TIME__": booking["endTime"],
            "__BOOKING_ID__": booking["bookingId"],
            "__USER_EMAIL__": booking["userEmail"]
        }

        for key, value in replacements.items():
            html = html.replace(key, value)

        return html_response(start_response, html)

    # ---------- ROOMS ----------
    if path == "/api/rooms" and method == "GET":
        return json_response(start_response, "200 OK", {"rooms": list_rooms()})

    if path == "/api/rooms" and method == "POST":
        try:
            data = json.loads(environ["wsgi.input"].read(int(environ.get("CONTENT_LENGTH", 0))))
            create_room_safe(data.get("roomName"), data.get("userEmail"))
            return json_response(start_response, "201 Created", {"message": "Room created"})
        except Exception as e:
            return json_response(start_response, "400 Bad Request", {"error": str(e)})

    if path == "/api/rooms/delete" and method == "POST":
        try:
            data = json.loads(environ["wsgi.input"].read(int(environ.get("CONTENT_LENGTH", 0))))
            delete_room_safe(data.get("roomName"), data.get("userEmail"))
            return json_response(start_response, "200 OK", {"message": "Room deleted"})
        except Exception as e:
            return json_response(start_response, "400 Bad Request", {"error": str(e)})

    # ---------- BOOKINGS ----------
    if path == "/api/bookings" and method == "POST":
        try:
            data = json.loads(environ["wsgi.input"].read(int(environ.get("CONTENT_LENGTH", 0))))
            create_booking_safe(
                data.get("roomName"),
                data.get("date"),
                data.get("startTime"),
                data.get("endTime"),
                data.get("userEmail")
            )
            return json_response(start_response, "201 Created", {"message": "Booking created"})
        except Exception as e:
            return json_response(start_response, "400 Bad Request", {"error": str(e)})

    if path == "/api/bookings/update" and method == "POST":
        try:
            data = json.loads(environ["wsgi.input"].read(int(environ.get("CONTENT_LENGTH", 0))))

            update_booking(
                data.get("originalRoomName"),
                data.get("originalDate"),
                data.get("bookingId"),
                data.get("roomName"),
                data.get("date"),
                data.get("startTime"),
                data.get("endTime"),
                data.get("userEmail")
            )

            return json_response(start_response, "200 OK", {"message": "Booking updated"})
        except Exception as e:
            return json_response(start_response, "400 Bad Request", {"error": str(e)})

    if path == "/api/bookings/delete" and method == "POST":
        try:
            data = json.loads(environ["wsgi.input"].read(int(environ.get("CONTENT_LENGTH", 0))))

            delete_booking_safe(
                data.get("roomName"),
                data.get("date"),
                data.get("bookingId"),
                data.get("userEmail")
            )

            return json_response(start_response, "200 OK", {"message": "Booking deleted"})
        except Exception as e:
            return json_response(start_response, "400 Bad Request", {"error": str(e)})

    # ---------- USER BOOKINGS ----------
    if path == "/api/my-bookings" and method == "GET":
        params = parse_qs(environ.get("QUERY_STRING", ""))
        user_email = params.get("userEmail", [""])[0]
        room_name = params.get("roomName", [""])[0]

        if not user_email:
            return json_response(start_response, "400 Bad Request", {"error": "userEmail required"})

        if room_name:
            bookings = list_user_bookings_for_room(user_email, room_name)
        else:
            bookings = list_user_bookings_all_rooms(user_email)

        return json_response(start_response, "200 OK", {"bookings": bookings})

    # ---------- DAY VIEW ----------
    if path == "/api/bookings/by-day" and method == "GET":
        params = parse_qs(environ.get("QUERY_STRING", ""))
        date = params.get("date", [""])[0]

        if not date:
            return json_response(start_response, "400 Bad Request", {"error": "Date required"})

        return json_response(start_response, "200 OK", {
            "bookings": list_all_bookings_for_day(date)
        })

    # ---------- ROOM DETAILS ----------
    if path == "/api/room-details" and method == "GET":
        params = parse_qs(environ.get("QUERY_STRING", ""))
        room_name = params.get("roomName", [""])[0]

        if not room_name:
            return json_response(start_response, "400 Bad Request", {"error": "Room name required"})

        if not get_room(room_name):
            return json_response(start_response, "404 Not Found", {"error": "Room not found"})

        return json_response(start_response, "200 OK", {
            "roomName": room_name,
            "bookings": list_all_bookings_for_room(room_name),
            "occupancy": get_room_occupancy_next_5_days(room_name),
            "earliestFree": get_earliest_free_slots_next_5_days(room_name),
            "calendar": get_room_calendar_next_5_days(room_name)
        })

    # ---------- DEFAULT ----------
    return json_response(start_response, "404 Not Found", {"error": "Route not found"})


if __name__ == "__main__":
    print("Running on http://127.0.0.1:8080")
    with make_server("", 8080, app) as server:
        server.serve_forever()