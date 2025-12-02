// static/app.js

let socket = null;

document.addEventListener("DOMContentLoaded", () => {
  const grid = document.getElementById("availability-grid");
  const modeSelect = document.getElementById("mode-select");

  // Join Socket.IO room for this event
  if (typeof EVENT_ID !== "undefined" && typeof io !== "undefined") {
    socket = io();
    socket.emit("join_event", { event_id: EVENT_ID });

    socket.on("availability_updated", (payload) => {
      if (!payload || payload.event_id !== EVENT_ID) return;

      const dayIndex = payload.day_index;
      const slotIndex = payload.slot_index;
      const selector = `.grid-cell[data-day="${dayIndex}"][data-slot="${slotIndex}"]`;
      const cell = document.querySelector(selector);
      if (!cell) return;

      const counts = payload.cell_counts || {
        available: 0,
        maybe: 0,
        unavailable: 0,
      };

      cell.dataset.avail = counts.available;
      cell.dataset.maybe = counts.maybe;
      cell.dataset.unavail = counts.unavailable;

      applyUserStatusClasses(cell);
      applyHeatmapClasses(cell);

      if (payload.best_time) {
        updateBestTimeBox(payload.best_time);
      }
    });
  }

  // Initialize grid
  if (grid) {
    initGrid(grid, modeSelect);
  }

  // Leave room on unload
  window.addEventListener("beforeunload", () => {
    if (socket && typeof EVENT_ID !== "undefined") {
      socket.emit("leave_event", { event_id: EVENT_ID });
    }
  });
});

/**
 * Initialize grid interactions:
 * - Apply initial styles
 * - Single-click
 * - Click-and-drag
 */
function initGrid(grid, modeSelect) {
  const cells = grid.querySelectorAll(".grid-cell");

  // Initial paint
  cells.forEach((cell) => {
    applyUserStatusClasses(cell);
    applyHeatmapClasses(cell);
  });

  let isMouseDown = false;
  let dragStatus = null;

  cells.forEach((cell) => {
    cell.addEventListener("mousedown", (e) => {
      e.preventDefault();
      isMouseDown = true;
      dragStatus = getCurrentMode(modeSelect);
      handleCellUpdate(cell, dragStatus);
    });

    cell.addEventListener("click", (e) => {
      if (!isMouseDown) {
        const status = getCurrentMode(modeSelect);
        handleCellUpdate(cell, status);
      }
    });

    cell.addEventListener("mouseenter", () => {
      if (isMouseDown && dragStatus) {
        handleCellUpdate(cell, dragStatus);
      }
    });
  });

  document.addEventListener("mouseup", () => {
    isMouseDown = false;
    dragStatus = null;
  });
}

function getCurrentMode(modeSelect) {
  if (!modeSelect) return "available";
  return modeSelect.value || "available";
}

/**
 * Send availability to backend and update cell on success.
 */
function handleCellUpdate(cell, status) {
  const dayIndex = cell.getAttribute("data-day");
  const slotIndex = cell.getAttribute("data-slot");

  if (dayIndex === null || slotIndex === null || !status) return;

  fetch(`/api/events/${EVENT_ID}/availability`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      day_index: parseInt(dayIndex, 10),
      slot_index: parseInt(slotIndex, 10),
      status: status,
    }),
  })
    .then((res) => res.json())
    .then((data) => {
      if (!data.ok) {
        console.error("Error updating availability:", data.error);
        return;
      }

      // Your own status
      cell.dataset.userStatus = status;

      // Group counts for heatmap
      const counts = data.cell_counts || {
        available: 0,
        maybe: 0,
        unavailable: 0,
      };
      cell.dataset.avail = counts.available;
      cell.dataset.maybe = counts.maybe;
      cell.dataset.unavail = counts.unavailable;

      applyUserStatusClasses(cell);
      applyHeatmapClasses(cell);

      if (data.best_time) {
        updateBestTimeBox(data.best_time);
      }
    })
    .catch((err) => {
      console.error("Network error:", err);
    });
}

/**
 * Add/remove classes based on THIS user's status
 */
function applyUserStatusClasses(cell) {
  const status = cell.dataset.userStatus || "unavailable";

  cell.classList.remove("user-available", "user-maybe", "user-unavailable");

  if (status === "available") {
    cell.classList.add("user-available");
  } else if (status === "maybe") {
    cell.classList.add("user-maybe");
  } else {
    cell.classList.add("user-unavailable");
  }
}

/**
 * Add/remove heatmap classes based on group counts
 */
function applyHeatmapClasses(cell) {
  const avail = parseInt(cell.dataset.avail || "0", 10);
  const maybe = parseInt(cell.dataset.maybe || "0", 10);
  const unavail = parseInt(cell.dataset.unavail || "0", 10);

  cell.classList.remove(
    "heat-1",
    "heat-2",
    "heat-3",
    "heat-maybe",
    "heat-unavail"
  );

  if (avail > 0) {
    if (avail >= 3) {
      cell.classList.add("heat-3");
    } else if (avail === 2) {
      cell.classList.add("heat-2");
    } else {
      cell.classList.add("heat-1");
    }
  } else if (maybe > 0) {
    cell.classList.add("heat-maybe");
  } else if (unavail > 0) {
    cell.classList.add("heat-unavail");
  }
}

/**
 * Update Best Time to Meet box
 */
function updateBestTimeBox(bestTime) {
  const box = document.getElementById("best-time-box");
  if (!box) return;

  let html = "<h2>Best Time to Meet</h2>";

  if (!bestTime.has_data) {
    if (bestTime.message) {
      html += `<p>${bestTime.message}</p>`;
      if (bestTime.date && bestTime.time_range) {
        html += `<p>Date: <strong>${bestTime.date}</strong></p>`;
        html += `<p>Time: <strong>${bestTime.time_range}</strong></p>`;
      }
    } else {
      html += "<p>No availability submitted yet.</p>";
    }
  } else {
    html += `<p>Date: <strong>${bestTime.date}</strong></p>`;
    html += `<p>Time: <strong>${bestTime.time_range}</strong></p>`;
  }

  box.innerHTML = html;
}
