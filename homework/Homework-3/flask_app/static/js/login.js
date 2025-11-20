document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("login-form");
  const status = document.getElementById("status");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();

    const email = document.getElementById("email").value.trim().toLowerCase();
    const password = document.getElementById("password").value;
    const next = document.getElementById("next").value || "/chat";

    status.textContent = "Signing in...";

    try {
      const res = await fetch("/processlogin", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({ email, password }),
      });

      const data = await res.json();

      if (data.success === 1) {
        // If there was a protected page redirect, go there; otherwise go to /chat
        window.location.href = next || "/chat";
      } else {
        status.textContent = data.message || "Login failed. Please try again.";
      }
    } catch (err) {
      console.error(err);
      status.textContent = "Network error. Please try again.";
    }
  });
});
