const roomForm = document.getElementById("room-form");
const roomNameInput = document.getElementById("room-name");
const roomMessage = document.getElementById("room-message");
const roomList = document.getElementById("room-list");
const refreshBtn = document.getElementById("refresh-btn");

const bookingForm = document.getElementById("booking-form");
const bookingRoomName = document.getElementById("booking-room-name");
const bookingDate = document.getElementById("booking-date");
const bookingStartTime = document.getElementById("booking-start-time");
const bookingEndTime = document.getElementById("booking-end-time");
const bookingMessage = document.getElementById("booking-message");

const loadMyBookingsBtn = document.getElementById("load-my-bookings-btn");
const myBookingsList = document.getElementById("my-bookings-list");

const myRoomBookingsForm = document.getElementById("my-room-bookings-form");
const myRoomName = document.getElementById("my-room-name");
const myRoomBookingsList = document.getElementById("my-room-bookings-list");

const dayFilterForm = document.getElementById("day-filter-form");
const filterDate = document.getElementById("filter-date");
const dayBookingsList = document.getElementById("day-bookings-list");

const selectedRoomName = document.getElementById("selected-room-name");
const roomDetailsBookingsList = document.getElementById("room-details-bookings-list");
const roomOccupancyList = document.getElementById("room-occupancy-list");
const roomEarliestFreeList = document.getElementById("room-earliest-free-list");
const roomCalendarView = document.getElementById("room-calendar-view");

async function loadRooms() {
  if (!roomList) return;

  roomList.innerHTML = "<li>Loading...</li>";

  try {
    const response = await fetch("/api/rooms");
    const data = await response.json();

    roomList.innerHTML = "";

    if (!data.rooms || data.rooms.length === 0) {
      roomList.innerHTML = "<li>No rooms added yet.</li>";
      return;
    }

    data.rooms.forEach((room) => {
      const li = document.createElement("li");

      const roomBtn = document.createElement("button");
      roomBtn.textContent = room.name;
      roomBtn.classList.add("btn-primary");
      roomBtn.addEventListener("click", () => {
        loadRoomDetails(room.name);
      });
      li.appendChild(roomBtn);

      const infoSpan = document.createElement("span");
      infoSpan.textContent = ` (added by ${room.createdBy || "unknown"}) `;
      li.appendChild(infoSpan);

      const deleteBtn = document.createElement("button");
      deleteBtn.textContent = "Delete Room";
      deleteBtn.classList.add("btn-danger");
      deleteBtn.addEventListener("click", async () => {
        if (!window.currentUser) {
          alert("You must be logged in.");
          return;
        }

        try {
          const response = await fetch("/api/rooms/delete", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              roomName: room.name,
              userEmail: window.currentUser.email
            })
          });

          const data = await response.json();

          if (!response.ok) {
            alert(data.error || "Failed to delete room.");
            return;
          }

          await loadRooms();

          if (selectedRoomName) {
            selectedRoomName.textContent = "Click a room to view details.";
          }
          if (roomDetailsBookingsList) {
            roomDetailsBookingsList.innerHTML = "";
          }
          if (roomOccupancyList) {
            roomOccupancyList.innerHTML = "";
          }
        } catch (error) {
          alert("An error occurred while deleting the room.");
        }
      });

      li.appendChild(deleteBtn);
      roomList.appendChild(li);
    });
  } catch (error) {
    roomList.innerHTML = "<li>Failed to load rooms.</li>";
  }
}

async function loadRoomDetails(roomName) {
  if (!selectedRoomName || !roomDetailsBookingsList || !roomOccupancyList || !roomEarliestFreeList || !roomCalendarView) return;

  selectedRoomName.textContent = `Room: ${roomName}`;
  roomDetailsBookingsList.innerHTML = "<li>Loading...</li>";
  roomOccupancyList.innerHTML = "<li>Loading...</li>";
  roomEarliestFreeList.innerHTML = "<li>Loading...</li>";
  roomCalendarView.innerHTML = "<p>Loading...</p>";

  try {
    const response = await fetch(`/api/room-details?roomName=${encodeURIComponent(roomName)}`);
    const data = await response.json();

    roomDetailsBookingsList.innerHTML = "";
    roomOccupancyList.innerHTML = "";
    roomEarliestFreeList.innerHTML = "";
    roomCalendarView.innerHTML = "";

    if (!data.bookings || data.bookings.length === 0) {
      roomDetailsBookingsList.innerHTML = "<li>No bookings for this room.</li>";
    } else {
      data.bookings.forEach((booking) => {
        const li = document.createElement("li");
        li.textContent = `${booking.date} | ${booking.startTime}-${booking.endTime} | ${booking.userEmail}`;
        roomDetailsBookingsList.appendChild(li);
      });
    }

    if (!data.occupancy || data.occupancy.length === 0) {
      roomOccupancyList.innerHTML = "<li>No occupancy data.</li>";
    } else {
      data.occupancy.forEach((item) => {
        const li = document.createElement("li");
        li.textContent = `${item.date} | ${item.occupancy}%`;
        roomOccupancyList.appendChild(li);
      });
    }

    if (!data.earliestFree || data.earliestFree.length === 0) {
      roomEarliestFreeList.innerHTML = "<li>No earliest free data.</li>";
    } else {
      data.earliestFree.forEach((item) => {
        const li = document.createElement("li");
        li.textContent = `${item.date} | ${item.earliestFree}`;
        roomEarliestFreeList.appendChild(li);
      });
    }

    if (!data.calendar || data.calendar.length === 0) {
      roomCalendarView.innerHTML = "<p>No calendar data.</p>";
    } else {
      data.calendar.forEach((day) => {
        const dayCard = document.createElement("div");
        dayCard.className = "calendar-day-card";

        const title = document.createElement("h4");
        title.textContent = day.date;
        dayCard.appendChild(title);

        if (!day.bookings || day.bookings.length === 0) {
          const empty = document.createElement("p");
          empty.textContent = "No bookings";
          dayCard.appendChild(empty);
        } else {
          day.bookings.forEach((booking) => {
            const block = document.createElement("div");
            block.className = "calendar-booking-block";
           block.innerHTML = `
  <div>${booking.startTime} - ${booking.endTime}</div>
  <div style="font-size:12px; font-weight:500; margin-top:4px;">${booking.userEmail}</div>
`;
            dayCard.appendChild(block);
          });
        }

        roomCalendarView.appendChild(dayCard);
      });
    }
  } catch (error) {
    roomDetailsBookingsList.innerHTML = "<li>Failed to load room details.</li>";
    roomOccupancyList.innerHTML = "<li>Failed to load occupancy.</li>";
    roomEarliestFreeList.innerHTML = "<li>Failed to load earliest free times.</li>";
    roomCalendarView.innerHTML = "<p>Failed to load calendar.</p>";
  }
}

async function loadMyBookings() {
  if (!myBookingsList) return;

  if (!window.currentUser) {
    myBookingsList.innerHTML = "<li>You must be logged in.</li>";
    return;
  }

  myBookingsList.innerHTML = "<li>Loading...</li>";

  try {
    const response = await fetch(`/api/my-bookings?userEmail=${encodeURIComponent(window.currentUser.email)}`);
    const data = await response.json();

    myBookingsList.innerHTML = "";

    if (!data.bookings || data.bookings.length === 0) {
      myBookingsList.innerHTML = "<li>No bookings found.</li>";
      return;
    }

    data.bookings.forEach((booking) => {
      const li = createBookingListItem(booking, loadMyBookings);
      myBookingsList.appendChild(li);
    });
  } catch (error) {
    myBookingsList.innerHTML = "<li>Failed to load bookings.</li>";
  }
}

function createBookingListItem(booking, reloadFn) {
  const li = document.createElement("li");
  li.textContent = `${booking.roomName} | ${booking.date} | ${booking.startTime}-${booking.endTime} `;

  const editBtn = document.createElement("button");
  editBtn.textContent = "Edit";
  editBtn.classList.add("btn-edit");
  editBtn.addEventListener("click", () => {
    if (!window.currentUser) {
      alert("You must be logged in.");
      return;
    }

    const url =
      `/edit-booking?roomName=${encodeURIComponent(booking.roomName)}` +
      `&date=${encodeURIComponent(booking.date)}` +
      `&bookingId=${encodeURIComponent(booking.bookingId)}` +
      `&userEmail=${encodeURIComponent(window.currentUser.email)}`;

    window.location.href = url;
  });

  const deleteBtn = document.createElement("button");
  deleteBtn.textContent = "Delete";
  deleteBtn.addEventListener("click", async () => {
    if (!window.currentUser) {
      alert("You must be logged in.");
      return;
    }

    try {
      const response = await fetch("/api/bookings/delete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          roomName: booking.roomName,
          date: booking.date,
          bookingId: booking.bookingId,
          userEmail: window.currentUser.email
        })
      });

      const data = await response.json();

      if (!response.ok) {
        alert(data.error || "Failed to delete booking.");
        return;
      }

      reloadFn();
    } catch (error) {
      alert("An error occurred while deleting the booking.");
    }
  });

  li.appendChild(editBtn);
  li.appendChild(deleteBtn);
  return li;
}

if (roomForm) {
  roomForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    if (!window.currentUser) {
      roomMessage.textContent = "You must be logged in to add a room.";
      return;
    }

    const roomName = roomNameInput.value.trim();

    if (!roomName) {
      roomMessage.textContent = "Please enter a room name.";
      return;
    }

    try {
      const response = await fetch("/api/rooms", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          roomName: roomName,
          userEmail: window.currentUser.email
        })
      });

      const data = await response.json();

      if (!response.ok) {
        roomMessage.textContent = data.error || "Failed to add room.";
        return;
      }

      roomMessage.textContent = data.message;
      roomNameInput.value = "";
      loadRooms();
    } catch (error) {
      roomMessage.textContent = "An error occurred while adding the room.";
    }
  });
}

if (bookingForm) {
  bookingForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    if (!window.currentUser) {
      bookingMessage.textContent = "You must be logged in to book a room.";
      return;
    }

    try {
      const response = await fetch("/api/bookings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          roomName: bookingRoomName.value.trim(),
          date: bookingDate.value,
          startTime: bookingStartTime.value,
          endTime: bookingEndTime.value,
          userEmail: window.currentUser.email
        })
      });

      const data = await response.json();

      if (!response.ok) {
        bookingMessage.textContent = data.error || "Failed to create booking.";
        return;
      }

      bookingMessage.textContent = data.message;
      bookingForm.reset();
      loadMyBookings();
    } catch (error) {
      bookingMessage.textContent = "An error occurred while creating the booking.";
    }
  });
}

if (loadMyBookingsBtn) {
  loadMyBookingsBtn.addEventListener("click", loadMyBookings);
}

if (myRoomBookingsForm) {
  myRoomBookingsForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    if (!window.currentUser) {
      myRoomBookingsList.innerHTML = "<li>You must be logged in.</li>";
      return;
    }

    const roomName = myRoomName.value.trim();
    if (!roomName) {
      myRoomBookingsList.innerHTML = "<li>Please enter a room name.</li>";
      return;
    }

    myRoomBookingsList.innerHTML = "<li>Loading...</li>";

    try {
      const response = await fetch(
        `/api/my-bookings?userEmail=${encodeURIComponent(window.currentUser.email)}&roomName=${encodeURIComponent(roomName)}`
      );
      const data = await response.json();

      myRoomBookingsList.innerHTML = "";

      if (!data.bookings || data.bookings.length === 0) {
        myRoomBookingsList.innerHTML = "<li>No bookings found for this room.</li>";
        return;
      }

      data.bookings.forEach((booking) => {
        const li = createBookingListItem(booking, async () => {
          myRoomBookingsForm.dispatchEvent(new Event("submit"));
        });
        myRoomBookingsList.appendChild(li);
      });
    } catch (error) {
      myRoomBookingsList.innerHTML = "<li>Failed to load room bookings.</li>";
    }
  });
}

if (dayFilterForm) {
  dayFilterForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const selectedDate = filterDate.value;
    if (!selectedDate) {
      dayBookingsList.innerHTML = "<li>Please choose a date.</li>";
      return;
    }

    dayBookingsList.innerHTML = "<li>Loading...</li>";

    try {
      const response = await fetch(`/api/bookings/by-day?date=${encodeURIComponent(selectedDate)}`);
      const data = await response.json();

      dayBookingsList.innerHTML = "";

      if (!data.bookings || data.bookings.length === 0) {
        dayBookingsList.innerHTML = "<li>No bookings found for this day.</li>";
        return;
      }

      data.bookings.forEach((booking) => {
        const li = document.createElement("li");
        li.textContent = `${booking.roomName} | ${booking.date} | ${booking.startTime}-${booking.endTime} | ${booking.userEmail}`;
        dayBookingsList.appendChild(li);
      });
    } catch (error) {
      dayBookingsList.innerHTML = "<li>Failed to load bookings for that day.</li>";
    }
  });
}

if (refreshBtn) {
  refreshBtn.addEventListener("click", loadRooms);
}

loadRooms();