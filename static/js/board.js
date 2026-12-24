"use strict";

let tasks = [];
const STATUS_NAMES = {
  todo: "К выполнению",
  in_progress: "В работе",
  done: "Готово"
};

function escapeHTML(value) {
  return String(value ?? "").replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[c]);
}

function showMessage(message, type = "error") {
  const el = document.getElementById("boardMessage");
  if (!el) return;
  el.textContent = message || "";
  el.className = type === "success" ? "form-message success" : "form-message";
}

async function api(url, options = {}) {
  const token = localStorage.getItem("access_token");
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {})
  };
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(url, { ...options, headers });
  const data = await response.json().catch(() => ({}));

  if (response.status === 401) {
    localStorage.removeItem("access_token");
    localStorage.removeItem("username");
    window.location.assign("/login");
    throw new Error("Требуется повторный вход в систему.");
  }
  if (!response.ok) {
    throw new Error(data.error || data.message || `Ошибка сервера (${response.status})`);
  }
  return data;
}

async function loadTasks() {
  const data = await api("/api/tasks");
  tasks = Array.isArray(data) ? data : (Array.isArray(data.tasks) ? data.tasks : []);
  renderTasks();
}

function renderTasks() {
  ["todo", "in_progress", "done"].forEach(status => {
    const list = document.getElementById(status);
    if (!list) return;
    const column = list.closest(".column");
    const group = tasks.filter(task => task.status === status);
    const count = column && column.querySelector(".count");
    if (count) count.textContent = String(group.length);

    list.innerHTML = group.map(task => `
      <article class="task-card" draggable="true" data-id="${Number(task.id)}">
        <div class="task-top">
          <span class="task-tag">${STATUS_NAMES[task.status] || "Задача"}</span>
          <button class="delete-task" type="button" data-delete="${Number(task.id)}" aria-label="Удалить задачу">×</button>
        </div>
        <h3>${escapeHTML(task.title)}</h3>
        <p>${escapeHTML(task.description || "")}</p>
        <div class="task-footer"><span>#${Number(task.id)}</span><span>⋮⋮ Перетащите</span></div>
      </article>`).join("");
  });
  bindCardEvents();
}

function bindCardEvents() {
  document.querySelectorAll(".task-card").forEach(card => {
    card.addEventListener("dragstart", event => {
      card.classList.add("dragging");
      event.dataTransfer.setData("text/plain", card.dataset.id);
      event.dataTransfer.effectAllowed = "move";
    });
    card.addEventListener("dragend", () => card.classList.remove("dragging"));
  });

  document.querySelectorAll("[data-delete]").forEach(button => {
    button.addEventListener("click", async () => {
      const id = Number(button.dataset.delete);
      if (!window.confirm("Удалить эту задачу?")) return;
      button.disabled = true;
      try {
        await api(`/api/tasks/${id}`, { method: "DELETE" });
        tasks = tasks.filter(task => Number(task.id) !== id);
        renderTasks();
        showMessage("Задача удалена.", "success");
      } catch (error) {
        showMessage(error.message);
        button.disabled = false;
      }
    });
  });
}

function initTaskForm() {
  const form = document.getElementById("newTaskForm");
  if (!form) return;
  form.addEventListener("submit", async event => {
    event.preventDefault();
    // currentTarget сохраняем до await: после await он может стать null.
    const currentForm = event.currentTarget;
    const formData = new FormData(currentForm);
    const payload = {
      title: String(formData.get("title") || "").trim(),
      description: String(formData.get("description") || "").trim()
    };
    if (!payload.title) return showMessage("Введите название задачи.");

    const submit = currentForm.querySelector('button[type="submit"], button:not([type])');
    if (submit) submit.disabled = true;
    try {
      await api("/api/tasks", { method: "POST", body: JSON.stringify(payload) });
      currentForm.reset();
      await loadTasks();
      showMessage("Задача добавлена.", "success");
    } catch (error) {
      showMessage(error.message);
    } finally {
      if (submit) submit.disabled = false;
    }
  });
}

async function moveTask(id, newStatus) {
  const task = tasks.find(item => Number(item.id) === id);
  if (!task || task.status === newStatus) return;
  const oldStatus = task.status;
  task.status = newStatus;
  renderTasks();
  try {
    const updated = await api(`/api/tasks/${id}`, {
      method: "PUT", body: JSON.stringify({ status: newStatus })
    });
    if (updated && updated.id !== undefined) {
      const index = tasks.findIndex(item => Number(item.id) === id);
      if (index !== -1) tasks[index] = updated;
    }
    renderTasks();
    showMessage("Статус сохранён.", "success");
  } catch (error) {
    task.status = oldStatus;
    renderTasks();
    showMessage(`Не удалось переместить задачу: ${error.message}`);
  }
}

function initColumns() {
  document.querySelectorAll(".column").forEach(column => {
    column.addEventListener("dragover", event => {
      event.preventDefault();
      column.classList.add("drag-over");
    });
    column.addEventListener("dragleave", event => {
      if (!column.contains(event.relatedTarget)) column.classList.remove("drag-over");
    });
    column.addEventListener("drop", async event => {
      event.preventDefault();
      column.classList.remove("drag-over");
      const id = Number(event.dataTransfer.getData("text/plain"));
      const status = column.dataset.status;
      if (id && Object.prototype.hasOwnProperty.call(STATUS_NAMES, status)) {
        await moveTask(id, status);
      }
    });
  });
}

function initAI() {
  const button = document.getElementById("aiBtn");
  const modal = document.getElementById("aiModal");
  const close = document.getElementById("closeModal");
  const output = document.getElementById("aiResult");
  if (!button || !modal || !output) {
    console.error("Окно рекомендаций не найдено: проверьте aiBtn, aiModal и aiResult в dashboard.html");
    return;
  }

  const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

  // Подсветить колонку зелёным и снять подсветку
  async function flashColumn(status, duration = 1500) {
    const col = document.querySelector(`.column[data-status="${status}"]`);
    if (!col) return;
    col.classList.add("green-flash");
    await sleep(duration);
    col.classList.remove("green-flash");
  }

  async function moveToStatus(taskId, newStatus) {
    const updated = await api(`/api/tasks/${taskId}`, {
      method: "PUT",
      body: JSON.stringify({ status: newStatus })
    });
    const index = tasks.findIndex(t => Number(t.id) === Number(taskId));
    if (index !== -1) {
      tasks[index] = { ...tasks[index], ...updated };
    }
    renderTasks();
  }

  button.addEventListener("click", async event => {
    event.preventDefault();

    const titleInput = document.querySelector('#newTaskForm input[name="title"]');
    const descInput = document.querySelector('#newTaskForm input[name="description"]');
    const title = titleInput ? titleInput.value.trim() : "";
    const description = descInput ? descInput.value.trim() : "";

    if (!title) {
      showMessage("Введите задачу в поле «Например: подготовить презентацию…»");
      return;
    }

    output.textContent = "Ассистент думает над задачей…";
    modal.classList.remove("hidden");

    try {
      // 1. Создаём задачу (она попадёт в "К выполнению")
      let task = await api("/api/tasks", {
        method: "POST",
        body: JSON.stringify({ title, description })
      });
      tasks.push(task);
      renderTasks();
      if (titleInput) titleInput.value = "";
      if (descInput) descInput.value = "";
      showMessage("Задача добавлена в «К выполнению».", "success");

      // 2. Параллельно запрашиваем ответ ассистента
      const advicePromise = api("/api/ai/advice", {
        method: "POST",
        body: JSON.stringify({ title, description })
      });

      // 3. Ждём 5 секунд, подсвечиваем "К выполнению" и переносим в "В работе"
      await sleep(5000);
      await flashColumn("todo", 1000);
      await moveToStatus(task.id, "in_progress");
      showMessage("Задача переведена в «В работе».", "success");

      // 4. Ждём 5 секунд, подсвечиваем "В работе" и переносим в "Готово"
      await sleep(5000);
      await flashColumn("in_progress", 1000);
      await moveToStatus(task.id, "done");
      showMessage("Задача переведена в «Готово».", "success");

      // 5. Получаем ответ ассистента и показываем
      let answer = "Не удалось получить ответ.";
      try {
        const data = await advicePromise;
        answer = data.recommendation || answer;
      } catch (e) {
        answer = `Ошибка ассистента: ${e.message}`;
      }
      output.textContent = answer;

      // Сохраняем ответ в описание задачи
      try {
        const withDesc = await api(`/api/tasks/${task.id}`, {
          method: "PUT",
          body: JSON.stringify({ status: "done", description: answer })
        });
        const index = tasks.findIndex(t => Number(t.id) === Number(task.id));
        if (index !== -1) {
          tasks[index] = { ...tasks[index], ...withDesc, description: answer };
        }
        renderTasks();
      } catch (e) { /* не критично */ }

      // 6. Через 5 секунд подсвечиваем "Готово" зелёным
      await sleep(5000);
      await flashColumn("done", 1500);
      showMessage("Ассистент ответил. Задача в «Готово».", "success");
    } catch (error) {
      output.textContent = `Ошибка: ${error.message}`;
      showMessage(`Ошибка: ${error.message}`);
    }
  });

  if (close) close.addEventListener("click", () => modal.classList.add("hidden"));
  modal.addEventListener("click", event => {
    if (event.target === modal) modal.classList.add("hidden");
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape") modal.classList.add("hidden");
  });
}
document.addEventListener("DOMContentLoaded", async () => {
  if (!document.querySelector(".board")) return;
  if (!localStorage.getItem("access_token")) {
    window.location.assign("/login");
    return;
  }
  initTaskForm();
  initColumns();
  initAI();
  try {
    await loadTasks();
  } catch (error) {
    console.error("Не удалось загрузить задачи:", error);
    showMessage(error.message);
  }
});
