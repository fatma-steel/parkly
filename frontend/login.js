const tokenKey = "parkly_access_token";
const testAdminKey = "parkly_test_admin";
const testUserKey = "parkly_test_user";
const form = document.querySelector("#login-form");
const message = document.querySelector("#login-message");

function enterIndex() {
  window.location.href = "/";
}

const forceLogin = new URLSearchParams(window.location.search).has("force");
if (!forceLogin && (localStorage.getItem(tokenKey) || localStorage.getItem(testAdminKey) === "1" || localStorage.getItem(testUserKey) === "1")) {
  enterIndex();
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = new FormData(form);
  message.textContent = "Bağlanıyor...";
  try {
    const response = await fetch("/api/v1/auth/login", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({email: data.get("email"), password: data.get("password")})
    });
    const result = await response.json().catch(() => null);
    if (!response.ok) throw new Error(result?.detail || result?.message || `HTTP ${response.status}`);
    localStorage.setItem(tokenKey, result.access_token);
    localStorage.removeItem(testAdminKey);
    localStorage.removeItem(testUserKey);
    enterIndex();
  } catch (error) {
    message.textContent = error.message;
  }
});

document.querySelector("#test-admin-login").addEventListener("click", () => {
  localStorage.setItem(testAdminKey, "1");
  localStorage.removeItem(testUserKey);
  enterIndex();
});

document.querySelector("#test-user-login").addEventListener("click", () => {
  localStorage.setItem(testUserKey, "1");
  localStorage.removeItem(testAdminKey);
  enterIndex();
});
