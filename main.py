# Update 6 - Calendar and free time
# Update 5 - Room details and occupancy
# Update 4 - Edit and delete booking
# Update 3 - Booking logic
# Update 2 - Room creation logic
# Update 1 - Firebase login added

import json
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server
from firestore_services import (
    create_room,
    list_rooms,
    room_exists,
    create_booking,
    booking_overlaps,
    list_user_bookings_all_rooms,
    list_user_bookings_for_room,
    get_booking,
    delete_booking,
    update_booking,
    get_room,
    room_has_any_bookings,
    delete_room,
    list_all_bookings_for_day,
    list_all_bookings_for_room,
    get_room_occupancy_next_5_days,
    get_earliest_free_slots_next_5_days,
    get_room_calendar_next_5_days
)
from settings import FIREBASE_CONFIG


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
        start_response("404 Not Found", [("Content-Type", "text/plain")])
        return [b"File not found"]


def app(environ, start_response):
    method = environ["REQUEST_METHOD"]
    path = environ.get("PATH_INFO", "/")

    if path.startswith("/static/"):
        return serve_static(start_response, path)

    if path == "/" and method == "GET":
        with open("templates/index.html", "r", encoding="utf-8") as f:
            html = f.read()

        html = html.replace(
            "__FIREBASE_CONFIG__",
            json.dumps(FIREBASE_CONFIG).replace('"', '\\"')
        )

        return html_response(start_response, html)

    if path == "/edit-booking" and method == "GET":
        query_string = environ.get("QUERY_STRING", "")
        params = parse_qs(query_string)

        room_name = params.get("roomName", [""])[0].strip()
        date = params.get("date", [""])[0].strip()
        booking_id = params.get("bookingId", [""])[0].strip()
        user_email = params.get("userEmail", [""])[0].strip()

        booking = get_booking(room_name, date, booking_id)

        if not booking:
            return html_response(start_response, "<h1>Booking not found</h1>")

        if booking["userEmail"].lower() != user_email.lower():
            return html_response(start_response, "<h1>Unauthorized</h1>")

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

    if path == "/api/rooms" and method == "GET":
        try:
            rooms = list_rooms()
            return json_response(start_response, "200 OK", {"rooms": rooms})
        except Exception as e:
            return json_response(start_response, "500 Internal Server Error", {"error": str(e)})

    if path == "/api/rooms" and method == "POST":
        try:
            content_length = int(environ.get("CONTENT_LENGTH", "0") or 0)
            raw_body = environ["wsgi.input"].read(content_length).decode("utf-8")
            data = json.loads(raw_body)

            room_name = (data.get("roomName") or "").strip()
            user_email = (data.get("userEmail") or "").strip()

            if not room_name:
                return json_response(start_response, "400 Bad Request", {"error": "Room name is required."})

            if len(room_name) < 2:
                return json_response(start_response, "400 Bad Request", {"error": "Room name must be at least 2 characters."})

            if room_exists(room_name):
                return json_response(start_response, "400 Bad Request", {"error": "Room already exists."})

            create_room(room_name, user_email or "unknown")
            return json_response(start_response, "201 Created", {"message": "Room created successfully."})
        except Exception as e:
            return json_response(start_response, "500 Internal Server Error", {"error": str(e)})

    if path == "/api/rooms/delete" and method == "POST":
        try:
            content_length = int(environ.get("CONTENT_LENGTH", "0") or 0)
            raw_body = environ["wsgi.input"].read(content_length).decode("utf-8")
            data = json.loads(raw_body)

            room_name = (data.get("roomName") or "").strip()
            user_email = (data.get("userEmail") or "").strip()

            if not room_name or not user_email:
                return json_response(start_response, "400 Bad Request", {"error": "Room name and user email are required."})

            room = get_room(room_name)
            if not room:
                return json_response(start_response, "404 Not Found", {"error": "Room not found."})

            if room["createdBy"].lower() != user_email.lower():
                return json_response(start_response, "403 Forbidden", {"error": "Only the room creator can delete the room."})

            if room_has_any_bookings(room_name):
                return json_response(start_response, "400 Bad Request", {"error": "Room cannot be deleted because it has bookings."})

            delete_room(room_name)
            return json_response(start_response, "200 OK", {"message": "Room deleted successfully."})
        except Exception as e:
            return json_response(start_response, "500 Internal Server Error", {"error": str(e)})

    if path == "/api/bookings" and method == "POST":
        try:
            content_length = int(environ.get("CONTENT_LENGTH", "0") or 0)
            raw_body = environ["wsgi.input"].read(content_length).decode("utf-8")
            data = json.loads(raw_body)

            room_name = (data.get("roomName") or "").strip()
            date = (data.get("date") or "").strip()
            start_time = (data.get("startTime") or "").strip()
            end_time = (data.get("endTime") or "").strip()
            user_email = (data.get("userEmail") or "").strip()

            if not room_name or not date or not start_time or not end_time or not user_email:
                return json_response(start_response, "400 Bad Request", {"error": "All booking fields are required."})

            if not room_exists(room_name):
                return json_response(start_response, "400 Bad Request", {"error": "Selected room does not exist."})

            if start_time >= end_time:
                return json_response(start_response, "400 Bad Request", {"error": "End time must be after start time."})

            if booking_overlaps(room_name, date, start_time, end_time):
                return json_response(start_response, "400 Bad Request", {"error": "Booking overlaps with an existing booking."})

            create_booking(room_name, date, start_time, end_time, user_email)
            return json_response(start_response, "201 Created", {"message": "Booking created successfully."})
        except Exception as e:
            return json_response(start_response, "500 Internal Server Error", {"error": str(e)})

    if path == "/api/bookings/update" and method == "POST":
        try:
            content_length = int(environ.get("CONTENT_LENGTH", "0") or 0)
            raw_body = environ["wsgi.input"].read(content_length).decode("utf-8")
            data = json.loads(raw_body)

            original_room_name = (data.get("originalRoomName") or "").strip()
            original_date = (data.get("originalDate") or "").strip()
            booking_id = (data.get("bookingId") or "").strip()
            new_room_name = (data.get("roomName") or "").strip()
            new_date = (data.get("date") or "").strip()
            new_start_time = (data.get("startTime") or "").strip()
            new_end_time = (data.get("endTime") or "").strip()
            user_email = (data.get("userEmail") or "").strip()

            if not all([original_room_name, original_date, booking_id, new_room_name, new_date, new_start_time, new_end_time, user_email]):
                return json_response(start_response, "400 Bad Request", {"error": "All fields are required."})

            if not room_exists(new_room_name):
                return json_response(start_response, "400 Bad Request", {"error": "Selected room does not exist."})

            if new_start_time >= new_end_time:
                return json_response(start_response, "400 Bad Request", {"error": "End time must be after start time."})

            update_booking(
                original_room_name,
                original_date,
                booking_id,
                new_room_name,
                new_date,
                new_start_time,
                new_end_time,
                user_email
            )

            return json_response(start_response, "200 OK", {"message": "Booking updated successfully."})
        except Exception as e:
            return json_response(start_response, "400 Bad Request", {"error": str(e)})

    if path == "/api/my-bookings" and method == "GET":
        try:
            query_string = environ.get("QUERY_STRING", "")
            params = parse_qs(query_string)

            user_email = params.get("userEmail", [""])[0].strip()
            room_name = params.get("roomName", [""])[0].strip()

            if not user_email:
                return json_response(start_response, "400 Bad Request", {"error": "userEmail is required."})

            if room_name:
                bookings = list_user_bookings_for_room(user_email, room_name)
            else:
                bookings = list_user_bookings_all_rooms(user_email)

            return json_response(start_response, "200 OK", {"bookings": bookings})
        except Exception as e:
            return json_response(start_response, "500 Internal Server Error", {"error": str(e)})

    if path == "/api/bookings/by-day" and method == "GET":
        try:
            query_string = environ.get("QUERY_STRING", "")
            params = parse_qs(query_string)
            date = params.get("date", [""])[0].strip()

            if not date:
                return json_response(start_response, "400 Bad Request", {"error": "Date is required."})

            bookings = list_all_bookings_for_day(date)
            return json_response(start_response, "200 OK", {"bookings": bookings})
        except Exception as e:
            return json_response(start_response, "500 Internal Server Error", {"error": str(e)})

    if path == "/api/room-details" and method == "GET":
        try:
            query_string = environ.get("QUERY_STRING", "")
            params = parse_qs(query_string)
            room_name = params.get("roomName", [""])[0].strip()

            if not room_name:
                return json_response(start_response, "400 Bad Request", {"error": "Room name is required."})

            if not room_exists(room_name):
                return json_response(start_response, "404 Not Found", {"error": "Room not found."})

            bookings = list_all_bookings_for_room(room_name)
            occupancy = get_room_occupancy_next_5_days(room_name)
            earliest_free = get_earliest_free_slots_next_5_days(room_name)
            calendar = get_room_calendar_next_5_days(room_name)

            return json_response(start_response, "200 OK", {
                "roomName": room_name,
                "bookings": bookings,
                "occupancy": occupancy,
                "earliestFree": earliest_free,
                "calendar": calendar
            })
        except Exception as e:
            return json_response(start_response, "500 Internal Server Error", {"error": str(e)})

    if path == "/api/bookings/delete" and method == "POST":
        try:
            content_length = int(environ.get("CONTENT_LENGTH", "0") or 0)
            raw_body = environ["wsgi.input"].read(content_length).decode("utf-8")
            data = json.loads(raw_body)

            room_name = (data.get("roomName") or "").strip()
            date = (data.get("date") or "").strip()
            booking_id = (data.get("bookingId") or "").strip()
            user_email = (data.get("userEmail") or "").strip()

            if not room_name or not date or not booking_id or not user_email:
                return json_response(start_response, "400 Bad Request", {"error": "Missing delete details."})

            booking = get_booking(room_name, date, booking_id)

            if not booking:
                return json_response(start_response, "404 Not Found", {"error": "Booking not found."})

            if booking["userEmail"].lower() != user_email.lower():
                return json_response(start_response, "403 Forbidden", {"error": "You can only delete your own bookings."})

            delete_booking(room_name, date, booking_id)
            return json_response(start_response, "200 OK", {"message": "Booking deleted successfully."})
        except Exception as e:
            return json_response(start_response, "500 Internal Server Error", {"error": str(e)})

    start_response("404 Not Found", [("Content-Type", "text/plain")])
    return [b"Not Found"]


if __name__ == "__main__":
    print("Running on http://127.0.0.1:8080")
    with make_server("", 8080, app) as server:
        server.serve_forever()