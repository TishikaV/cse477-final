// Make sure this file is loaded
console.log("chat.js loaded");

// Connect to the /chat namespace
const socket = io("/chat");

/**
 * Append a message to the chat window.
 * kind: "status" | "user"
 */
function pushMessage(kind, text) {
  const box = document.getElementById("chat-messages");
  if (!box) {
    console.error("chat-messages element not found");
    return;
  }

  const div = document.createElement("div");
  div.classList.add("chat-message");

  if (kind === "status") {
    div.classList.add("chat-message--status");
  } else {
    div.classList.add("chat-message--user");
  }

  div.textContent = text;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

// When connected, tell the server we joined
socket.on("connect", () => {
  console.log("Connected to /chat namespace");
  socket.emit("joined", {});
});

socket.on("connect_error", (err) => {
  console.error("Socket.IO connect_error:", err);
});

// Status messages (enter / leave)
socket.on("status", (data) => {
  console.log("status event:", data);
  pushMessage("status", data.msg);
});

// Chat messages from other users (and ourselves echoed from server)
socket.on("message", (data) => {
  console.log("message event:", data);
  pushMessage("user", data.msg);
});

// Handle sending messages
const form = document.getElementById("chat-form");
const input = document.getElementById("chat-input");

if (form && input) {
  form.addEventListener("submit", (event) => {
    event.preventDefault();

    const text = input.value.trim();
    if (!text) return;

    console.log("sending text:", text);

    // Must match @socketio.on("text", ...) in routes.py
    socket.emit("text", { msg: text });

    // Local echo so you see *something* immediately
    pushMessage("user", `You: ${text}`);

    input.value = "";
    input.focus();
  });
} else {
  console.error("Form or input not found");
}

// Handle leaving the chat
const leaveButton = document.getElementById("leave-button");
if (leaveButton) {
  leaveButton.addEventListener("click", () => {
    console.log("leaving chat");
    socket.emit("left", {});
    window.location.href = "/home";
  });
} else {
  console.error("leave-button not found");
}
