
/* =================================
   SeatDesk - Frontend Application
================================= */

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

    // Clear previous results
    tripList.textContent = "";

    // Show message if no trips are available
    if (trips.length === 0) {
        const emptyMessage = document.createElement("p");
        emptyMessage.className = "empty";
        emptyMessage.textContent = "No trips found";

        tripList.appendChild(emptyMessage);
        return;
    }

    // Create a card for every trip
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
        fare.textContent =
            "INR " + trip.fare_inr;

        const seats = document.createElement("p");
        seats.textContent =
            trip.seats_left + " seats left";

        const bookButton = document.createElement("button");
        bookButton.className = "book-btn";
        bookButton.textContent = "Book Seat";
        bookButton.setAttribute("data-trip-id", trip.id);

        // Add elements to the card
        card.appendChild(heading);
        card.appendChild(operator);
        card.appendChild(departure);
        card.appendChild(fare);
        card.appendChild(seats);
        card.appendChild(bookButton);

        // Add card to the page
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

            // Keep the booking confirmation message
            // when refreshing results after booking
            if (!preserveMessage) {
                showMessage(data.total + " trips found");
            }

        })

        .catch(error => {

            if (error.status === undefined) {
                showMessage("Could not reach SeatDesk.");
            } else {
                showMessage(error.message);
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

    // Validate maximum fare
    if (
        maxFare !== "" &&
        (!/^\d+$/.test(maxFare) || Number(maxFare) <= 0)
    ) {
        showMessage(
            "Max fare must be a positive whole number"
        );

        return;
    }

    // Load trips using the entered filters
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

            // Store the authentication token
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

// Use event delegation: only one click listener
// is attached to the trip-list container.

tripList.addEventListener("click", function(event) {

    // Ignore clicks that are not on Book Seat buttons
    if (!event.target.classList.contains("book-btn")) {
        return;
    }

    const tripId =
        event.target.getAttribute("data-trip-id");

    const token =
        localStorage.getItem("seatdesk_token");

    // Check whether the passenger is logged in
    if (!token) {
        showMessage("Please log in first");
        return;
    }

    // Send booking request
    createBooking(tripId, token)

        .then(data => {

            showMessage(
                "Seat held: booking #" +
                data.id +
                ", INR " +
                data.amount_inr
            );

            // Refresh trips so available seats decrease.
            // Preserve the booking confirmation message.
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
