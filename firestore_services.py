import json
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime, timedelta
from settings import PROJECT_ID, API_KEY

BASE_URL = f"https://firestore.googleapis.com/v1/projects/{PROJECT_ID}/databases/(default)/documents"


def _request(url, method="GET", data=None):
    headers = {
        "Content-Type": "application/json"
    }

    payload = None
    if data is not None:
        payload = json.dumps(data).encode("utf-8")

    req = urllib.request.Request(url, data=payload, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8")
        raise Exception(f"Firestore error {e.code}: {error_body}")


def _string_field(value):
    return {"stringValue": str(value)}


def _timestamp_now():
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"


def _safe_id(value):
    return urllib.parse.quote(str(value).strip())


def is_valid_time(t):
    try:
        hour, minute = t.split(":")
        hour = int(hour)
        minute = int(minute)
        return len(t) == 5 and 0 <= hour < 24 and 0 <= minute < 60
    except Exception:
        return False


def is_valid_date(d):
    try:
        datetime.strptime(d, "%Y-%m-%d")
        return True
    except Exception:
        return False


def _time_to_minutes(time_str):
    if not is_valid_time(time_str):
        raise Exception("Invalid time format. Use HH:MM.")
    hour, minute = time_str.split(":")
    return int(hour) * 60 + int(minute)


def create_room(room_name, created_by):
    room_id = _safe_id(room_name)

    doc = {
        "fields": {
            "name": _string_field(room_name.strip()),
            "createdBy": _string_field(created_by),
            "createdAt": {"timestampValue": _timestamp_now()}
        }
    }

    url = f"{BASE_URL}/rooms/{room_id}?key={API_KEY}"
    return _request(url, method="PATCH", data=doc)


def get_room_by_name(room_name):
    room_id = _safe_id(room_name)
    url = f"{BASE_URL}/rooms/{room_id}?key={API_KEY}"

    try:
        return _request(url, method="GET")
    except Exception:
        return None


def list_rooms():
    url = f"{BASE_URL}/rooms?key={API_KEY}"
    result = _request(url, method="GET")
    docs = result.get("documents", [])

    rooms = []
    for doc in docs:
        fields = doc.get("fields", {})
        rooms.append({
            "id": doc.get("name", "").split("/")[-1],
            "name": fields.get("name", {}).get("stringValue", ""),
            "createdBy": fields.get("createdBy", {}).get("stringValue", ""),
            "createdAt": fields.get("createdAt", {}).get("timestampValue", "")
        })

    rooms.sort(key=lambda x: x["name"].lower())
    return rooms


def room_exists(room_name):
    return get_room_by_name(room_name) is not None


def create_room_safe(room_name, created_by):
    if not room_name or len(room_name.strip()) < 2:
        raise Exception("Room name must be at least 2 characters.")

    if room_exists(room_name):
        raise Exception("Room already exists.")

    return create_room(room_name, created_by)


def create_day(room_name, day_value):
    room_id = _safe_id(room_name)
    day_id = _safe_id(day_value)

    doc = {
        "fields": {
            "roomName": _string_field(room_name),
            "date": _string_field(day_value),
            "createdAt": {"timestampValue": _timestamp_now()}
        }
    }

    url = f"{BASE_URL}/rooms/{room_id}/days/{day_id}?key={API_KEY}"
    return _request(url, method="PATCH", data=doc)


def list_bookings_for_room_day(room_name, day_value):
    room_id = _safe_id(room_name)
    day_id = _safe_id(day_value)
    url = f"{BASE_URL}/rooms/{room_id}/days/{day_id}/bookings?key={API_KEY}"

    try:
        result = _request(url, method="GET")
    except Exception:
        return []

    docs = result.get("documents", [])
    bookings = []

    for doc in docs:
        fields = doc.get("fields", {})
        bookings.append({
            "bookingId": doc.get("name", "").split("/")[-1],
            "roomName": fields.get("roomName", {}).get("stringValue", ""),
            "date": fields.get("date", {}).get("stringValue", ""),
            "startTime": fields.get("startTime", {}).get("stringValue", ""),
            "endTime": fields.get("endTime", {}).get("stringValue", ""),
            "userEmail": fields.get("userEmail", {}).get("stringValue", ""),
            "createdAt": fields.get("createdAt", {}).get("timestampValue", "")
        })

    bookings.sort(key=lambda x: x["startTime"])
    return bookings


def booking_overlaps(room_name, day_value, start_time, end_time):
    existing = list_bookings_for_room_day(room_name, day_value)

    new_start = _time_to_minutes(start_time)
    new_end = _time_to_minutes(end_time)

    for booking in existing:
        existing_start = _time_to_minutes(booking["startTime"])
        existing_end = _time_to_minutes(booking["endTime"])

        if new_start < existing_end and existing_start < new_end:
            return True

    return False


def create_booking(room_name, day_value, start_time, end_time, user_email):
    room_id = _safe_id(room_name)
    day_id = _safe_id(day_value)

    create_day(room_name, day_value)

    booking_id = _safe_id(f"{user_email}_{day_value}_{start_time}_{end_time}")

    doc = {
        "fields": {
            "roomName": _string_field(room_name),
            "date": _string_field(day_value),
            "startTime": _string_field(start_time),
            "endTime": _string_field(end_time),
            "userEmail": _string_field(user_email),
            "createdAt": {"timestampValue": _timestamp_now()}
        }
    }

    url = f"{BASE_URL}/rooms/{room_id}/days/{day_id}/bookings/{booking_id}?key={API_KEY}"
    return _request(url, method="PATCH", data=doc)


def create_booking_safe(room_name, day_value, start_time, end_time, user_email):
    if not room_name or len(room_name.strip()) < 2:
        raise Exception("Room name must be at least 2 characters.")

    if not room_exists(room_name):
        raise Exception("Room does not exist.")

    if not is_valid_date(day_value):
        raise Exception("Invalid date format. Use YYYY-MM-DD.")

    if not is_valid_time(start_time) or not is_valid_time(end_time):
        raise Exception("Invalid time format. Use HH:MM.")

    if _time_to_minutes(start_time) >= _time_to_minutes(end_time):
        raise Exception("End time must be after start time.")

    if booking_overlaps(room_name, day_value, start_time, end_time):
        raise Exception("Booking overlaps with an existing booking.")

    return create_booking(room_name, day_value, start_time, end_time, user_email)


def list_user_bookings_all_rooms(user_email):
    rooms = list_rooms()
    user_bookings = []

    for room in rooms:
        room_id = _safe_id(room["name"])
        days_url = f"{BASE_URL}/rooms/{room_id}/days?key={API_KEY}"

        try:
            days_result = _request(days_url, method="GET")
        except Exception:
            continue

        day_docs = days_result.get("documents", [])

        for day_doc in day_docs:
            day_id = day_doc.get("name", "").split("/")[-1]
            bookings = list_bookings_for_room_day(room["name"], urllib.parse.unquote(day_id))

            for booking in bookings:
                if booking["userEmail"].lower() == user_email.lower():
                    user_bookings.append(booking)

    user_bookings.sort(key=lambda x: (x["date"], x["startTime"], x["roomName"].lower()))
    return user_bookings


def list_user_bookings_for_room(user_email, room_name):
    room_id = _safe_id(room_name)
    days_url = f"{BASE_URL}/rooms/{room_id}/days?key={API_KEY}"

    try:
        days_result = _request(days_url, method="GET")
    except Exception:
        return []

    day_docs = days_result.get("documents", [])
    user_bookings = []

    for day_doc in day_docs:
        day_id = day_doc.get("name", "").split("/")[-1]
        bookings = list_bookings_for_room_day(room_name, urllib.parse.unquote(day_id))

        for booking in bookings:
            if booking["userEmail"].lower() == user_email.lower():
                user_bookings.append(booking)

    user_bookings.sort(key=lambda x: (x["date"], x["startTime"]))
    return user_bookings


def delete_booking(room_name, day_value, booking_id):
    room_id = _safe_id(room_name)
    day_id = _safe_id(day_value)
    booking_id = _safe_id(booking_id)

    url = f"{BASE_URL}/rooms/{room_id}/days/{day_id}/bookings/{booking_id}?key={API_KEY}"
    return _request(url, method="DELETE")


def get_booking(room_name, day_value, booking_id):
    room_id = _safe_id(room_name)
    day_id = _safe_id(day_value)
    booking_id = _safe_id(booking_id)

    url = f"{BASE_URL}/rooms/{room_id}/days/{day_id}/bookings/{booking_id}?key={API_KEY}"

    try:
        doc = _request(url, method="GET")
    except Exception:
        return None

    fields = doc.get("fields", {})
    return {
        "bookingId": doc.get("name", "").split("/")[-1],
        "roomName": fields.get("roomName", {}).get("stringValue", ""),
        "date": fields.get("date", {}).get("stringValue", ""),
        "startTime": fields.get("startTime", {}).get("stringValue", ""),
        "endTime": fields.get("endTime", {}).get("stringValue", ""),
        "userEmail": fields.get("userEmail", {}).get("stringValue", "")
    }


def delete_booking_safe(room_name, day_value, booking_id, user_email):
    booking = get_booking(room_name, day_value, booking_id)

    if not booking:
        raise Exception("Booking not found.")

    if booking["userEmail"].lower() != user_email.lower():
        raise Exception("You can only delete your own bookings.")

    return delete_booking(room_name, day_value, booking_id)


def room_has_any_bookings(room_name):
    room_id = _safe_id(room_name)
    days_url = f"{BASE_URL}/rooms/{room_id}/days?key={API_KEY}"

    try:
        days_result = _request(days_url, method="GET")
    except Exception:
        return False

    day_docs = days_result.get("documents", [])

    for day_doc in day_docs:
        day_id = day_doc.get("name", "").split("/")[-1]
        bookings = list_bookings_for_room_day(room_name, urllib.parse.unquote(day_id))
        if bookings:
            return True

    return False


def delete_room(room_name):
    room_id = _safe_id(room_name)
    url = f"{BASE_URL}/rooms/{room_id}?key={API_KEY}"
    return _request(url, method="DELETE")


def get_room(room_name):
    doc = get_room_by_name(room_name)
    if not doc:
        return None

    fields = doc.get("fields", {})
    return {
        "name": fields.get("name", {}).get("stringValue", ""),
        "createdBy": fields.get("createdBy", {}).get("stringValue", ""),
        "createdAt": fields.get("createdAt", {}).get("timestampValue", "")
    }


def delete_room_safe(room_name, user_email):
    if not room_name or len(room_name.strip()) < 2:
        raise Exception("Invalid room name.")

    room = get_room(room_name)

    if not room:
        raise Exception("Room not found.")

    if room["createdBy"].lower() != user_email.lower():
        raise Exception("Only the creator can delete this room.")

    if room_has_any_bookings(room_name):
        raise Exception("Cannot delete room with existing bookings.")

    return delete_room(room_name)


def booking_overlaps_excluding(room_name, day_value, start_time, end_time, excluded_booking_id):
    existing = list_bookings_for_room_day(room_name, day_value)

    new_start = _time_to_minutes(start_time)
    new_end = _time_to_minutes(end_time)

    for booking in existing:
        if booking["bookingId"] == excluded_booking_id:
            continue

        existing_start = _time_to_minutes(booking["startTime"])
        existing_end = _time_to_minutes(booking["endTime"])

        if new_start < existing_end and existing_start < new_end:
            return True

    return False


def update_booking(room_name, original_date, booking_id, new_room_name, new_date, new_start_time, new_end_time, user_email):
    old_booking = get_booking(room_name, original_date, booking_id)

    if not old_booking:
        raise Exception("Booking not found.")

    if old_booking["userEmail"].lower() != user_email.lower():
        raise Exception("You can only edit your own bookings.")

    if not new_room_name or len(new_room_name.strip()) < 2:
        raise Exception("Room name must be at least 2 characters.")

    if not room_exists(new_room_name):
        raise Exception("Room does not exist.")

    if not is_valid_date(new_date):
        raise Exception("Invalid date format. Use YYYY-MM-DD.")

    if not is_valid_time(new_start_time) or not is_valid_time(new_end_time):
        raise Exception("Invalid time format. Use HH:MM.")

    if _time_to_minutes(new_start_time) >= _time_to_minutes(new_end_time):
        raise Exception("End time must be after start time.")

    if booking_overlaps_excluding(new_room_name, new_date, new_start_time, new_end_time, booking_id):
        raise Exception("Booking overlaps with an existing booking.")

    delete_booking(room_name, original_date, booking_id)
    create_booking(new_room_name, new_date, new_start_time, new_end_time, user_email)


def list_all_bookings_for_day(day_value):
    rooms = list_rooms()
    results = []

    for room in rooms:
        bookings = list_bookings_for_room_day(room["name"], day_value)
        for booking in bookings:
            results.append(booking)

    results.sort(key=lambda x: (x["roomName"].lower(), x["startTime"]))
    return results


def list_all_bookings_for_room(room_name):
    room_id = _safe_id(room_name)
    days_url = f"{BASE_URL}/rooms/{room_id}/days?key={API_KEY}"

    try:
        days_result = _request(days_url, method="GET")
    except Exception:
        return []

    day_docs = days_result.get("documents", [])
    all_bookings = []

    for day_doc in day_docs:
        day_id = day_doc.get("name", "").split("/")[-1]
        date_value = urllib.parse.unquote(day_id)
        bookings = list_bookings_for_room_day(room_name, date_value)
        all_bookings.extend(bookings)

    all_bookings.sort(key=lambda x: (x["date"], x["startTime"]))
    return all_bookings


def _clip_booking_minutes(start_time, end_time, day_start="09:00", day_end="18:00"):
    booking_start = _time_to_minutes(start_time)
    booking_end = _time_to_minutes(end_time)
    work_start = _time_to_minutes(day_start)
    work_end = _time_to_minutes(day_end)

    clipped_start = max(booking_start, work_start)
    clipped_end = min(booking_end, work_end)

    if clipped_start >= clipped_end:
        return 0

    return clipped_end - clipped_start


def get_room_occupancy_next_5_days(room_name):
    results = []
    today = datetime.now().date()
    total_work_minutes = 9 * 60

    for i in range(5):
        current_day = today + timedelta(days=i)
        date_str = current_day.isoformat()

        bookings = list_bookings_for_room_day(room_name, date_str)
        booked_minutes = 0

        for booking in bookings:
            booked_minutes += _clip_booking_minutes(
                booking["startTime"],
                booking["endTime"]
            )

        occupancy = round((booked_minutes / total_work_minutes) * 100, 2)

        results.append({
            "date": date_str,
            "occupancy": occupancy
        })

    return results


def get_earliest_free_slots_next_5_days(room_name):
    results = []
    today = datetime.now().date()

    for i in range(5):
        current_day = today + timedelta(days=i)
        date_str = current_day.isoformat()
        bookings = list_bookings_for_room_day(room_name, date_str)

        intervals = []
        for booking in bookings:
            start_mins = _time_to_minutes(booking["startTime"])
            end_mins = _time_to_minutes(booking["endTime"])

            work_start = _time_to_minutes("09:00")
            work_end = _time_to_minutes("18:00")

            clipped_start = max(start_mins, work_start)
            clipped_end = min(end_mins, work_end)

            if clipped_start < clipped_end:
                intervals.append((clipped_start, clipped_end))

        intervals.sort()

        merged = []
        for start, end in intervals:
            if not merged or start > merged[-1][1]:
                merged.append([start, end])
            else:
                merged[-1][1] = max(merged[-1][1], end)

        earliest_free = "09:00"
        current_pointer = _time_to_minutes("09:00")

        for start, end in merged:
            if current_pointer < start:
                break
            current_pointer = max(current_pointer, end)

        if current_pointer >= _time_to_minutes("18:00"):
            earliest_free = "No free slot"
        else:
            hours = current_pointer // 60
            minutes = current_pointer % 60
            earliest_free = f"{hours:02d}:{minutes:02d}"

        results.append({
            "date": date_str,
            "earliestFree": earliest_free
        })

    return results


def get_room_calendar_next_5_days(room_name):
    results = []
    today = datetime.now().date()

    for i in range(5):
        current_day = today + timedelta(days=i)
        date_str = current_day.isoformat()
        bookings = list_bookings_for_room_day(room_name, date_str)

        results.append({
            "date": date_str,
            "bookings": [
                {
                    "startTime": booking["startTime"],
                    "endTime": booking["endTime"],
                    "userEmail": booking["userEmail"]
                }
                for booking in bookings
            ]
        })

    return results
