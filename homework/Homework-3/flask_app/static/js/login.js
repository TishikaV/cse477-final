document.getElementById("loginBtn").addEventListener("click", async () => {
  const email = document.getElementById("email").value.trim().toLowerCase();
  const password = document.getElementById("password").value;
  const status = document.getElementById("status");
  status.textContent = "Signing in...";
  try {
    const res = await fetch("/processlogin", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    const data = await res.json();
    if (data.ok) {
      window.location.href = data.redirect;
    } else {
      status.textContent = `Login failed. Attempts: ${data.failures}`;
    }
  } catch (e) {
    status.textContent = "Network error. Try again.";
  }
});
