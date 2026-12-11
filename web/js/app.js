
/* =================================
   SeatDesk - Frontend Application
================================= */

let bookingConfirmationActive = false;

// Get required HTML elements
const loginForm = document.getElementById("login-form");
const searchForm = document.getElementById("search-form");
const message = document.getElementById("message");
const tripList = document.getElementById("trip-list");


// =================================
// 1. Display Messages
// =================================

function showMessage(text) {
    message.textContent = text;
}


// =================================
// 2. Display Trip Cards
// =================================

function displayTrips(trips) {

    tripList.textContent = "";

    if (trips.length === 0) {
        const emptyMessage = document.createElement("p");
        emptyMessage.className = "empty";
        emptyMessage.textContent = "No trips found";
        tripList.appendChild(emptyMessage);
        return;
    }

    trips.forEach(trip => {

        const card = document.createElement("article");
        card.className = "trip-card";

        const heading = document.createElement("h3");
        heading.textContent =
            trip.origin + " to " + trip.destination;

        const operator = document.createElement("p");
        operator.textContent =
            trip.operator + " - " + trip.bus_type;

        const departure = document.createElement("p");
        departure.textContent =
            "Departure: " + trip.departure_at;

        const fare = document.createElement("p");
        fare.textContent = "INR " + trip.fare_inr;

        const seats = document.createElement("p");
        seats.textContent = trip.seats_left + " seats left";

        const bookButton = document.createElement("button");
        bookButton.type = "button";
        bookButton.className = "book-btn";
        bookButton.textContent = "Book Seat";
        bookButton.setAttribute("data-trip-id", trip.id);

        card.appendChild(heading);
        card.appendChild(operator);
        card.appendChild(departure);
        card.appendChild(fare);
        card.appendChild(seats);
        card.appendChild(bookButton);

        tripList.appendChild(card);
    });
}


// =================================
// 3. Load Available Trips
// =================================

function loadTrips(preserveMessage = false) {

    const filters = {
        origin: document.getElementById("origin").value.trim(),
        destination: document.getElementById("destination").value.trim(),
        max_fare: document.getElementById("max-fare").value.trim()
    };

    fetchTrips(filters)
        .then(data => {

            displayTrips(data.items);

            if (!preserveMessage && !bookingConfirmationActive) {
                showMessage(data.total + " trips found");
            }

        })
        .catch(error => {

            if (!preserveMessage && !bookingConfirmationActive) {

                if (error.status === undefined) {
                    showMessage("Could not reach SeatDesk");
                } else {
                    showMessage(error.message);
                }

            }

        });
}


// =================================
// 4. Search Form
// =================================

searchForm.addEventListener("submit", function(event) {

    event.preventDefault();

    const maxFare =
        document.getElementById("max-fare").value.trim();

    if (
        maxFare !== "" &&
        (!/^\d+$/.test(maxFare) || Number(maxFare) <= 0)
    ) {
        showMessage(
            "Max fare must be a positive whole number"
        );
        return;
    }

    bookingConfirmationActive = false;
    loadTrips();

});


// =================================
// 5. Passenger Login
// =================================

loginForm.addEventListener("submit", function(event) {

    event.preventDefault();

    const email =
        document.getElementById("email").value.trim();

    const password =
        document.getElementById("password").value;

    loginUser(email, password)
        .then(data => {

            localStorage.setItem(
                "seatdesk_token",
                data.access_token
            );

            showMessage("Logged in as " + email);

        })
        .catch(error => {
            showMessage(error.message);
        });

});


// =================================
// 6. Book a Seat
// =================================

tripList.addEventListener("click", function(event) {

    const bookButton = event.target.closest(".book-btn");

    if (!bookButton || !tripList.contains(bookButton)) {
        return;
    }

    event.preventDefault();

    const tripId =
        bookButton.getAttribute("data-trip-id");

    const token =
        localStorage.getItem("seatdesk_token");

    if (!token) {
        showMessage("Please log in first");
        return;
    }

    createBooking(tripId, token)
        .then(data => {

            const confirmation =
                "Seat held: booking #" +
                data.id +
                ", INR " +
                data.amount_inr;

            bookingConfirmationActive = true;

            showMessage(confirmation);

            // Refresh trip cards without replacing confirmation
            loadTrips(true);

        })
        .catch(error => {
            showMessage(error.message);
        });

});


// =================================
// 7. Load Trips When Page Opens
// =================================

loadTrips();
