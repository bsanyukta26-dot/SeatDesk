
/* =================================
   SeatDesk - API Communication
================================= */

// Backend API base URL
const API_BASE_URL =
    window.SEATDESK_API_BASE_URL || "http://127.0.0.1:8000";


// =================================
// 1. Handle API Responses
// =================================

function handleResponse(response) {
    return response.json().then(data => {
        if (!response.ok) {
            const error = new Error(
                typeof data.detail === "string"
                    ? data.detail
                    : "Something went wrong."
            );

            error.status = response.status;
            throw error;
        }

        return data;
    });
}

// =================================
// 2. Fetch Available Trips
// =================================

function fetchTrips(filters = {}) {

    let url = API_BASE_URL + "/trips";
    const params = [];

    if (filters.origin) {
        params.push(
            "origin=" + encodeURIComponent(filters.origin)
        );
    }

    if (filters.destination) {
        params.push(
            "destination=" + encodeURIComponent(filters.destination)
        );
    }

    if (filters.max_fare) {
        params.push(
            "max_fare=" + encodeURIComponent(filters.max_fare)
        );
    }

    if (params.length > 0) {
        url += "?" + params.join("&");
    }

    let responseStatus = 0;

    return fetch(url)

        .then(res => {
            responseStatus = res.status;
            return res.json();
        })

        .then(data => {

            if (responseStatus < 200 || responseStatus >= 300) {

                const error = new Error(
                    typeof data.detail === "string"
                        ? data.detail
                        : "Something went wrong."
                );

                error.status = responseStatus;
                throw error;
            }

            return data;

        })

        .catch(error => {

            if (error.status === undefined) {
                throw new Error("Could not reach SeatDesk");
            }

            throw error;

        });
}



// =================================
// 3. Passenger Login
// =================================

function loginUser(email, password) {

    return fetch(API_BASE_URL + "/auth/login", {

        method: "POST",

        headers: {
            "Content-Type": "application/json"
        },

        body: JSON.stringify({
            email: email,
            password: password
        })

    })
    .then(response => handleResponse(response));
}


// =================================
// 4. Create Seat Booking
// =================================

function createBooking(tripId, token) {

    return fetch(API_BASE_URL + "/bookings", {

        method: "POST",

        headers: {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + token
        },

        body: JSON.stringify({
            trip_id: Number(tripId),
            seats: 1
        })

    })
    .then(response => handleResponse(response));
}
