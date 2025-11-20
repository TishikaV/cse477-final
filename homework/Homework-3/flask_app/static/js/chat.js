const socket = io("/chat");

function pushMessage(elClass, text) {
  const box = document.getElementById("chatBox");
  const div = document.createElement("div");
  div.className = elClass;
  div.textContent = text;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

socket.on("connect", () => {
  socket.emit("joined", {});
});

socket.on("status", (data) => {
  pushMessage("msg status", data.msg);
});

socket.on("message", (data) => {
  const cls = data.role === "owner" ? "msg owner" : "msg guest";
  pushMessage(cls, `${data.email}: ${data.text}`);
});

document.getElementById("sendBtn").addEventListener("click", () => {
  const i = document.getElementById("chatInput");
  const text = i.value.trim();
  if (!text) return;
  socket.emit("message", { text });
  i.value = "";
});

document.getElementById("leaveBtn").addEventListener("click", () => {
  socket.emit("left", {});
  window.location.href = "/";
});
