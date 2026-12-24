const API = "";
function getToken() { return localStorage.getItem("access_token"); }
function authHeaders(extra = {}) {
  return {...extra, ...(getToken() ? {"Authorization": `Bearer ${getToken()}`} : {})};
}
function requireAuth() {
  if (!getToken() && !["/login", "/register"].includes(location.pathname)) location.href = "/login";
}
document.addEventListener("DOMContentLoaded", () => {
  const name = localStorage.getItem("username");
  const user = document.getElementById("currentUser");
  if (user && name) user.textContent = name;
  const logout = document.getElementById("logoutBtn");
  if (logout) logout.addEventListener("click", () => {
    localStorage.removeItem("access_token"); localStorage.removeItem("username");
    location.href = "/login";
  });
  requireAuth();
});
