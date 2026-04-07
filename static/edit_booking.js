const form = document.getElementById("edit-booking-form");
const message = document.getElementById("edit-message");

form.addEventListener("submit", async (e) => {
  e.preventDefault();

  const payload = {
    originalRoomName: document.getElementById("original-room-name").value,
    originalDate: document.getElementById("original-date").value,
    bookingId: document.getElementById("booking-id").value,
    roomName: document.getElementById("room-name").value.trim(),
    date: document.getElementById("date").value,
    startTime: document.getElementById("start-time").value,
    endTime: document.getElementById("end-time").value,
    userEmail: document.getElementById("user-email").value
  };

  try {
    const response = await fetch("/api/bookings/update", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(payload)
    });

    const data = await response.json();

    if (!response.ok) {
      message.textContent = data.error || "Failed to update booking.";
      return;
    }

    message.textContent = data.message;
  } catch (error) {
    message.textContent = "An error occurred while updating the booking.";
  }
});
