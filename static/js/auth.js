document.addEventListener("DOMContentLoaded", () => {
  const login = document.getElementById("loginForm");
  const register = document.getElementById("registerForm");
  const form = login || register;
  if (!form) return;
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = document.getElementById("formMessage");
    const data = Object.fromEntries(new FormData(form).entries());
    const endpoint = login ? "/api/auth/login" : "/api/auth/register";
    try {
      const response = await fetch(endpoint, {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify(data)
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Ошибка запроса");
      localStorage.setItem("access_token", result.access_token);
      localStorage.setItem("username", result.user.username);
      location.href = "/dashboard";
    } catch (error) { message.textContent = error.message; }
  });
});
