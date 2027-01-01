"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import ChatbotPanel from "@/components/ChatbotPanel";
import LoginView from "@/components/LoginView";
import TaskModal from "@/components/TaskModal";
import {
  clearAuthSession,
  getStoredToken,
  getStoredUser,
  setAuthSession,
  tasksApi,
  usersApi,
} from "@/lib/api";

const STATUS_OPTIONS = ["Todo", "In Progress", "Done"];

const AVATAR_COLORS = [
  { bg: "#e0e7ff", text: "#3730a3" },
  { bg: "#dcfce7", text: "#166534" },
  { bg: "#fef3c7", text: "#92400e" },
  { bg: "#fce7f3", text: "#9d174d" },
  { bg: "#e0f2fe", text: "#075985" },
];

function getInitials(name) {
  if (!name) return "?";
  const parts = name.trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

function getAvatarStyle(name) {
  const index = (name ? name.charCodeAt(0) : 0) % AVATAR_COLORS.length;
  return {
    backgroundColor: AVATAR_COLORS[index].bg,
    color: AVATAR_COLORS[index].text,
  };
}

function getStatusBadgeClass(status) {
  if (status === "Done") return "status-badge status-done";
  if (status === "In Progress") return "status-badge status-progress";
  return "status-badge status-todo";
}

function getDeadlineInfo(deadline, status) {
  if (!deadline) return { label: "Tanpa deadline", className: "deadline-pill" };
  const todayStr = new Date().toISOString().slice(0, 10);
  if (status !== "Done" && deadline < todayStr) {
    return {
      label: `Terlambat · ${deadline}`,
      className: "deadline-pill deadline-overdue",
    };
  }
  if (status !== "Done" && deadline === todayStr) {
    return {
      label: `Hari ini · ${deadline}`,
      className: "deadline-pill deadline-today",
    };
  }
  return { label: deadline, className: "deadline-pill" };
}

export default function HomePage() {
  const [user, setUser] = useState(null);
  const [authReady, setAuthReady] = useState(false);

  const [tasks, setTasks] = useState([]);
  const [users, setUsers] = useState([]);
  const [loadingData, setLoadingData] = useState(false);
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");

  const [viewMode, setViewMode] = useState("list");
  const [statusFilter, setStatusFilter] = useState("");
  const [assigneeFilter, setAssigneeFilter] = useState("");
  const [searchQuery, setSearchQuery] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editingTask, setEditingTask] = useState(null);
  const [submittingTask, setSubmittingTask] = useState(false);

  const [deletingTask, setDeletingTask] = useState(null);
  const [isDeleting, setIsDeleting] = useState(false);

  const showToast = useCallback((message) => {
    setToast(message);
    setTimeout(() => {
      setToast((curr) => (curr === message ? "" : curr));
    }, 2800);
  }, []);

  useEffect(() => {
    const token = getStoredToken();
    const storedUser = getStoredUser();
    if (token && storedUser) {
      setUser(storedUser);
    }
    setAuthReady(true);
  }, []);

  const fetchDashboardData = useCallback(async () => {
    setLoadingData(true);
    setError("");
    try {
      const [tasksRes, usersRes] = await Promise.all([
        tasksApi.list(),
        usersApi.list(),
      ]);
      setTasks(tasksRes);
      setUsers(usersRes);
    } catch (err) {
      if (err.status === 401) {
        clearAuthSession();
        setUser(null);
      } else {
        setError(err.message || "Gagal memuat data dari server.");
      }
    } finally {
      setLoadingData(false);
    }
  }, []);

  useEffect(() => {
    if (user) {
      fetchDashboardData();
    }
  }, [user, fetchDashboardData]);

  function handleLoginSuccess(token, loggedInUser) {
    setAuthSession(token, loggedInUser);
    setUser(loggedInUser);
  }

  function handleLogout() {
    clearAuthSession();
    setUser(null);
    setTasks([]);
    setUsers([]);
  }

  function openCreateModal() {
    setEditingTask(null);
    setModalOpen(true);
  }

  function openEditModal(task) {
    setEditingTask(task);
    setModalOpen(true);
  }

  async function handleSaveTask(payload) {
    setSubmittingTask(true);
    try {
      if (editingTask) {
        const updated = await tasksApi.update(editingTask.id, payload);
        setTasks((prev) =>
          prev.map((t) => (t.id === updated.id ? updated : t))
        );
        showToast("Task berhasil diperbarui.");
      } else {
        const created = await tasksApi.create(payload);
        setTasks((prev) => [created, ...prev]);
        showToast("Task baru berhasil ditambahkan.");
      }
      setModalOpen(false);
      setEditingTask(null);
    } finally {
      setSubmittingTask(false);
    }
  }

  async function handleQuickStatusChange(taskId, newStatus) {
    try {
      const updated = await tasksApi.update(taskId, { status: newStatus });
      setTasks((prev) => prev.map((t) => (t.id === updated.id ? updated : t)));
      showToast(`Status diubah ke ${newStatus}.`);
    } catch (err) {
      setError(err.message || "Gagal mengubah status task.");
    }
  }

  async function confirmDeleteTask() {
    if (!deletingTask) return;
    setIsDeleting(true);
    try {
      await tasksApi.remove(deletingTask.id);
      setTasks((prev) => prev.filter((t) => t.id !== deletingTask.id));
      showToast("Task berhasil dihapus.");
      setDeletingTask(null);
    } catch (err) {
      setError(err.message || "Gagal menghapus task.");
    } finally {
      setIsDeleting(false);
    }
  }

  const filteredTasks = useMemo(() => {
    return tasks.filter((task) => {
      const matchesStatus = !statusFilter || task.status === statusFilter;
      const matchesAssignee =
        !assigneeFilter ||
        (assigneeFilter === "unassigned"
          ? !task.assignee_id
          : String(task.assignee_id) === assigneeFilter);
      const q = searchQuery.trim().toLowerCase();
      const matchesSearch =
        !q ||
        task.title.toLowerCase().includes(q) ||
        (task.description && task.description.toLowerCase().includes(q)) ||
        (task.assignee && task.assignee.name.toLowerCase().includes(q));
      return matchesStatus && matchesAssignee && matchesSearch;
    });
  }, [tasks, statusFilter, assigneeFilter, searchQuery]);

  const stats = useMemo(() => {
    return {
      total: tasks.length,
      todo: tasks.filter((t) => t.status === "Todo").length,
      inProgress: tasks.filter((t) => t.status === "In Progress").length,
      done: tasks.filter((t) => t.status === "Done").length,
    };
  }, [tasks]);

  const hasActiveFilters = Boolean(
    statusFilter || assigneeFilter || searchQuery.trim()
  );

  if (!authReady) {
    return null;
  }

  if (!user) {
    return <LoginView onLoginSuccess={handleLoginSuccess} />;
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="topbar-brand">
            <div className="topbar-logo">M</div>
            <div>
              <h1 className="topbar-title">Moonlay Task Management</h1>
              <p className="topbar-sub">Workspace Tugas & AI Assistant</p>
            </div>
          </div>

          <div className="topbar-user">
            <span className="user-pill">
              <span className="avatar" style={getAvatarStyle(user.name)}>
                {getInitials(user.name)}
              </span>
              {user.name}
            </span>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={handleLogout}
            >
              Keluar
            </button>
          </div>
        </div>
      </header>

      <main className="main-container">
        <section>
          <div className="stats-grid">
            <div className="stat-card">
              <p className="stat-label">
                <span className="dot dot-all" /> Total Task
              </p>
              <p className="stat-value">{stats.total}</p>
            </div>
            <div className="stat-card">
              <p className="stat-label">
                <span className="dot dot-todo" /> Todo
              </p>
              <p className="stat-value">{stats.todo}</p>
            </div>
            <div className="stat-card">
              <p className="stat-label">
                <span className="dot dot-progress" /> In Progress
              </p>
              <p className="stat-value">{stats.inProgress}</p>
            </div>
            <div className="stat-card">
              <p className="stat-label">
                <span className="dot dot-done" /> Done
              </p>
              <p className="stat-value">{stats.done}</p>
            </div>
          </div>

          {error && <div className="alert-error">{error}</div>}

          <div className="toolbar">
            <div className="toolbar-filters">
              <input
                type="search"
                className="input"
                placeholder="Cari task atau assignee..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
              <select
                className="select"
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
              >
                <option value="">Semua Status</option>
                {STATUS_OPTIONS.map((st) => (
                  <option key={st} value={st}>
                    {st}
                  </option>
                ))}
              </select>
              <select
                className="select"
                value={assigneeFilter}
                onChange={(e) => setAssigneeFilter(e.target.value)}
              >
                <option value="">Semua Assignee</option>
                <option value="unassigned">Belum ditugaskan</option>
                {users.map((u) => (
                  <option key={u.id} value={String(u.id)}>
                    {u.name}
                  </option>
                ))}
              </select>
              {hasActiveFilters && (
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  onClick={() => {
                    setStatusFilter("");
                    setAssigneeFilter("");
                    setSearchQuery("");
                  }}
                >
                  Reset
                </button>
              )}
            </div>

            <div className="toolbar-actions">
              <div className="view-toggle" role="group" aria-label="Tampilan">
                <button
                  type="button"
                  className={`view-toggle-btn ${
                    viewMode === "list" ? "active" : ""
                  }`}
                  onClick={() => setViewMode("list")}
                >
                  List
                </button>
                <button
                  type="button"
                  className={`view-toggle-btn ${
                    viewMode === "board" ? "active" : ""
                  }`}
                  onClick={() => setViewMode("board")}
                >
                  Board
                </button>
              </div>

              <button
                type="button"
                className="btn btn-primary"
                onClick={openCreateModal}
              >
                + Tambah Task
              </button>
            </div>
          </div>

          {loadingData ? (
            <div className="empty-state">Memuat daftar task...</div>
          ) : filteredTasks.length === 0 ? (
            <div className="empty-state">
              Tidak ada task yang sesuai filter. Klik &quot;+ Tambah Task&quot;
              untuk membuat task baru.
            </div>
          ) : viewMode === "list" ? (
            <div className="task-list">
              {filteredTasks.map((task) => {
                const deadlineInfo = getDeadlineInfo(
                  task.deadline,
                  task.status
                );
                return (
                  <article key={task.id} className="task-card">
                    <div className="task-card-header">
                      <h3
                        className={`task-title ${
                          task.status === "Done" ? "task-title-done" : ""
                        }`}
                      >
                        {task.title}
                      </h3>
                      <span className={getStatusBadgeClass(task.status)}>
                        {task.status}
                      </span>
                    </div>

                    {task.description && (
                      <p className="task-desc">{task.description}</p>
                    )}

                    <div className="task-meta">
                      <div className="task-meta-left">
                        <span className="assignee-chip">
                          <span
                            className="avatar"
                            style={getAvatarStyle(
                              task.assignee ? task.assignee.name : "?"
                            )}
                          >
                            {getInitials(
                              task.assignee ? task.assignee.name : "?"
                            )}
                          </span>
                          {task.assignee ? task.assignee.name : "Unassigned"}
                        </span>
                        <span className={deadlineInfo.className}>
                          {deadlineInfo.label}
                        </span>
                      </div>

                      <div className="task-actions">
                        <select
                          aria-label={`Ubah status ${task.title}`}
                          className="select status-select"
                          value={task.status}
                          onChange={(e) =>
                            handleQuickStatusChange(task.id, e.target.value)
                          }
                        >
                          {STATUS_OPTIONS.map((st) => (
                            <option key={st} value={st}>
                              {st}
                            </option>
                          ))}
                        </select>

                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => openEditModal(task)}
                        >
                          Edit
                        </button>

                        <button
                          type="button"
                          className="btn btn-danger btn-sm"
                          onClick={() => setDeletingTask(task)}
                        >
                          Hapus
                        </button>
                      </div>
                    </div>
                  </article>
                );
              })}
            </div>
          ) : (
            <div className="board-grid">
              {STATUS_OPTIONS.map((colStatus) => {
                const colTasks = filteredTasks.filter(
                  (t) => t.status === colStatus
                );
                return (
                  <div key={colStatus} className="board-col">
                    <div className="board-col-header">
                      <h3 className="board-col-title">{colStatus}</h3>
                      <span className="board-count">{colTasks.length}</span>
                    </div>

                    {colTasks.length === 0 ? (
                      <div
                        style={{
                          fontSize: "12.5px",
                          color: "var(--text-muted)",
                          padding: "12px 4px",
                        }}
                      >
                        Kosong
                      </div>
                    ) : (
                      colTasks.map((task) => {
                        const deadlineInfo = getDeadlineInfo(
                          task.deadline,
                          task.status
                        );
                        return (
                          <div key={task.id} className="board-card">
                            <h4
                              className={`task-title ${
                                task.status === "Done" ? "task-title-done" : ""
                              }`}
                              style={{ fontSize: "14px" }}
                            >
                              {task.title}
                            </h4>
                            {task.description && (
                              <p
                                className="task-desc"
                                style={{ fontSize: "12.5px" }}
                              >
                                {task.description}
                              </p>
                            )}
                            <div
                              style={{
                                display: "flex",
                                flexWrap: "wrap",
                                gap: "6px",
                                alignItems: "center",
                                justifyContent: "space-between",
                              }}
                            >
                              <span
                                className="assignee-chip"
                                style={{ fontSize: "12px" }}
                              >
                                <span
                                  className="avatar"
                                  style={getAvatarStyle(
                                    task.assignee ? task.assignee.name : "?"
                                  )}
                                >
                                  {getInitials(
                                    task.assignee ? task.assignee.name : "?"
                                  )}
                                </span>
                                {task.assignee
                                  ? task.assignee.name
                                  : "Unassigned"}
                              </span>
                              <span
                                className={deadlineInfo.className}
                                style={{ fontSize: "11px" }}
                              >
                                {deadlineInfo.label}
                              </span>
                            </div>
                            <div
                              className="task-actions"
                              style={{
                                justifyContent: "space-between",
                                paddingTop: "6px",
                                borderTop: "1px solid var(--surface-subtle)",
                              }}
                            >
                              <select
                                aria-label={`Ubah status ${task.title}`}
                                className="select status-select"
                                value={task.status}
                                onChange={(e) =>
                                  handleQuickStatusChange(
                                    task.id,
                                    e.target.value
                                  )
                                }
                              >
                                {STATUS_OPTIONS.map((st) => (
                                  <option key={st} value={st}>
                                    {st}
                                  </option>
                                ))}
                              </select>
                              <div style={{ display: "flex", gap: "4px" }}>
                                <button
                                  type="button"
                                  className="btn btn-secondary btn-sm"
                                  onClick={() => openEditModal(task)}
                                >
                                  Edit
                                </button>
                                <button
                                  type="button"
                                  className="btn btn-danger btn-sm"
                                  onClick={() => setDeletingTask(task)}
                                >
                                  ✕
                                </button>
                              </div>
                            </div>
                          </div>
                        );
                      })
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </section>

        <ChatbotPanel />
      </main>

      <TaskModal
        isOpen={modalOpen}
        initialTask={editingTask}
        users={users}
        onClose={() => {
          setModalOpen(false);
          setEditingTask(null);
        }}
        onSubmit={handleSaveTask}
        submitting={submittingTask}
      />

      {deletingTask && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          onClick={(e) => {
            if (e.target === e.currentTarget && !isDeleting) {
              setDeletingTask(null);
            }
          }}
        >
          <div className="modal-card" style={{ maxWidth: "420px" }}>
            <div className="modal-header">
              <h2 className="modal-title">Hapus Task?</h2>
            </div>
            <p className="task-desc">
              Apakah Anda yakin ingin menghapus task{" "}
              <strong>&quot;{deletingTask.title}&quot;</strong>? Tindakan ini
              tidak dapat dibatalkan.
            </p>
            <div className="modal-footer">
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setDeletingTask(null)}
                disabled={isDeleting}
              >
                Batal
              </button>
              <button
                type="button"
                className="btn btn-danger-solid"
                onClick={confirmDeleteTask}
                disabled={isDeleting}
              >
                {isDeleting ? "Menghapus..." : "Ya, Hapus"}
              </button>
            </div>
          </div>
        </div>
      )}

      {toast && <div className="toast">{toast}</div>}
    </div>
  );
}
