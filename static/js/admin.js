document.addEventListener("DOMContentLoaded", () => {
  const table = document.getElementById("usersTable");
  if (!table) return;
  async function loadUsers() {
    try {
      const response = await fetch("/api/admin/users", {headers: authHeaders()});
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Не удалось загрузить пользователей");
      table.innerHTML = data.map(u => `<tr><td>${u.id}</td><td>${u.username}</td><td>${u.email}</td><td>${u.is_admin ? "Администратор" : "Пользователь"}</td></tr>`).join("");
    } catch(e) { document.getElementById("adminMessage").textContent = e.message; }
  }
  document.getElementById("reloadUsers").addEventListener("click", loadUsers);
  loadUsers();
});
