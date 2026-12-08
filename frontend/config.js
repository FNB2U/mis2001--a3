// Where the backend API lives.
// Local (no Docker): backend runs separately on port 5000.
// In Docker this file is replaced so the API is reached via the nginx proxy (same origin).
window.API_BASE = "http://localhost:5000";
