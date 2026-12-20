// Student Management System — frontend logic
// Connected to the Flask API when available; falls back to localStorage
// demo mode when opened as a static site (e.g. GitHub Pages).

const $ = (id) => document.getElementById(id);
let students = [];
let apiAvailable = null;
let session = null; // {token, role, student?}
// Login screen always comes first when the app opens:
// the session is kept in memory only, never restored on reload.
try { sessionStorage.removeItem("sms_session"); } catch {}

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function toast(msg) {
  const t = $("toast");
  t.textContent = msg;
  t.hidden = false;
  setTimeout(() => (t.hidden = true), 2600);
}

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json" };
  if (session && session.token) headers["Authorization"] = "Bearer " + session.token;
  const res = await fetch(path, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Something went wrong");
  return data;
}

// ---------- localStorage demo fallback ----------
const LS = {
  get(key, fallback) {
    try { return JSON.parse(localStorage.getItem("sms_" + key)) ?? fallback; }
    catch { return fallback; }
  },
  set(key, value) { localStorage.setItem("sms_" + key, JSON.stringify(value)); },
};

async function checkApi() {
  if (apiAvailable !== null) return apiAvailable;
  try {
    await api("/api/stats");
    apiAvailable = true;
  } catch {
    apiAvailable = false;
  }
  return apiAvailable;
}


// ---------- Login / Logout ----------
let loginRole = "admin";

function setLoginRole(role) {
  loginRole = role;
  $("tabAdmin").classList.toggle("active", role === "admin");
  $("tabStudent").classList.toggle("active", role === "student");
  $("loginUserLabel").textContent = role === "admin" ? "Username" : "Roll Number";
  $("loginUser").placeholder = role === "admin" ? "admin" : "Your roll number";
  $("loginHint").textContent = role === "admin"
    ? "Admin default: admin / admin123"
    : "Student: roll number + password (default password = roll number)";
  $("loginError").hidden = true;
}
$("tabAdmin").addEventListener("click", () => setLoginRole("admin"));
$("tabStudent").addEventListener("click", () => setLoginRole("student"));

$("loginForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const user = $("loginUser").value.trim();
  const password = $("loginPassword").value;
  try {
    if (await checkApi()) {
      const body = loginRole === "admin"
        ? { role: "admin", username: user, password }
        : { role: "student", roll: user, password };
      session = await api("/api/login", { method: "POST", body: JSON.stringify(body) });
    } else {
      // Demo mode login (localStorage)
      if (loginRole === "admin") {
        const adminPassword = LS.get("admin_password", "admin123");
        if (user !== "admin" || password !== adminPassword)
          throw new Error("Invalid admin username or password");
        session = { token: "demo-admin", role: "admin" };
      } else {
        const all = LS.get("students", []);
        const student = all.find((x) => x.roll === user);
        const expected = student ? (student.password || student.roll) : null;
        if (!student || password !== expected)
          throw new Error("Invalid roll number or password");
        const { password: _pw, ...safe } = student;
        session = { token: "demo-student", role: "student", student: safe };
      }
    }
    $("loginPassword").value = "";
    await enterApp();
  } catch (err) {
    $("loginError").textContent = "⚠️ " + err.message;
    $("loginError").hidden = false;
  }
});

$("logoutBtn").addEventListener("click", () => {
  session = null;
  sessionStorage.removeItem("sms_session");
  $("appLayout").hidden = true;
  $("loginScreen").hidden = false;
  toast("Logged out 👋");
});

function showPage(page) {
  document.querySelectorAll(".nav-btn").forEach((b) =>
    b.classList.toggle("active", b.dataset.page === page));
  document.querySelectorAll(".page").forEach((p) =>
    p.classList.toggle("active", p.id === "page-" + page));
}

async function enterApp() {
  $("loginScreen").hidden = true;
  $("appLayout").hidden = false;
  const isAdmin = session.role === "admin";
  document.querySelectorAll(".nav-btn").forEach((b) => {
    b.style.display = b.dataset.role === session.role ? "" : "none";
  });
  $("userInfo").textContent = isAdmin
    ? "👨‍💼 Logged in as Admin"
    : `🧑‍🎓 ${session.student ? session.student.name : "Student"}`;
  await loadSettings();
  if (isAdmin) {
    showPage("dashboard");
    await loadStudents();
    await loadStats();
  } else {
    showPage("profile");
    await loadMyProfile();
  }
}

async function loadMyProfile() {
  let data;
  if (await checkApi()) {
    data = await api("/api/me");
  } else {
    const me = session.student;
    const marks = LS.get("marks", []).filter((m) => m.student_id === me.id);
    let present = 0, absent = 0;
    Object.values(LS.get("attendance", {})).forEach((day) => {
      if (day[me.id] === "present") present++;
      if (day[me.id] === "absent") absent++;
    });
    data = { student: me, marks, attendance: { present, absent } };
  }
  const st = data.student;
  $("profileDetails").innerHTML = `
    <div><b>Name</b> ${esc(st.name)}</div>
    <div><b>Roll</b> ${esc(st.roll)}</div>
    <div><b>Email</b> ${esc(st.email)}</div>
    <div><b>Course</b> ${esc(st.course)}</div>
    <div><b>Phone</b> ${esc(st.phone || "-")}</div>`;
  const { present, absent } = data.attendance;
  $("myPresent").textContent = present;
  $("myAbsent").textContent = absent;
  $("myAttendancePct").textContent = present + absent
    ? Math.round((present / (present + absent)) * 100) + "%" : "-";
  $("myMarksTable").innerHTML = data.marks.map((m) => `
    <tr><td>${esc(m.subject)}</td><td>${esc(m.marks)} / ${esc(m.max_marks)}</td>
    <td>${((m.marks / m.max_marks) * 100).toFixed(1)}%</td></tr>`).join("");
  $("myMarksEmpty").hidden = data.marks.length > 0;
}

// ---------- Navigation ----------
document.querySelectorAll(".nav-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".page").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    $("page-" + btn.dataset.page).classList.add("active");
    if (btn.dataset.page === "dashboard") loadStats();
    if (btn.dataset.page === "attendance") loadAttendance();
    if (btn.dataset.page === "marks") loadMarks();
    if (btn.dataset.page === "profile") loadMyProfile();
  });
});

// ---------- Students ----------
async function loadStudents() {
  if (await checkApi()) {
    students = await api("/api/students");
  } else {
    students = LS.get("students", []);
  }
  renderStudents();
  renderMarksStudentOptions();
}

function renderStudents() {
  const q = $("search").value.trim().toLowerCase();
  const filtered = students.filter((s) =>
    [s.name, s.roll, s.email, s.course].join(" ").toLowerCase().includes(q)
  );
  $("studentTable").innerHTML = filtered.map((s) => `
    <tr>
      <td>${esc(s.name)}</td><td>${esc(s.roll)}</td><td>${esc(s.email)}</td>
      <td>${esc(s.course)}</td><td>${esc(s.phone || "-")}</td>
      <td>
        <button class="edit" onclick="editStudent(${s.id})">✏️ Edit</button>
        <button class="danger" onclick="deleteStudent(${s.id})">🗑 Delete</button>
      </td>
    </tr>`).join("");
  $("emptyMsg").hidden = filtered.length > 0;
}

$("search").addEventListener("input", renderStudents);

$("studentForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const data = {
    name: $("name").value.trim(), roll: $("roll").value.trim(),
    email: $("email").value.trim(), course: $("course").value.trim(),
    phone: $("phone").value.trim(),
    password: $("studentPassword").value.trim(),
  };
  const editId = $("editId").value;
  try {
    if (await checkApi()) {
      if (editId) await api(`/api/students/${editId}`, { method: "PUT", body: JSON.stringify(data) });
      else await api("/api/students", { method: "POST", body: JSON.stringify(data) });
    } else {
      if (students.some((s) => s.roll === data.roll && String(s.id) !== editId))
        throw new Error("Roll number already exists");
      if (editId) {
        students = students.map((s) => {
          if (String(s.id) !== editId) return s;
          const updated = { ...s, ...data };
          if (!data.password) updated.password = s.password || s.roll;
          return updated;
        });
      } else {
        students.push({ id: Date.now(), ...data, password: data.password || data.roll });
      }
      LS.set("students", students);
    }
    toast(editId ? "Student updated ✅" : "Student added ✅");
    resetStudentForm();
    await loadStudents();
    loadStats();
  } catch (err) {
    toast("⚠️ " + err.message);
  }
});

function resetStudentForm() {
  $("studentForm").reset();
  $("editId").value = "";
  $("submitBtn").textContent = "Add Student";
  $("cancelEdit").hidden = true;
}

window.editStudent = function (id) {
  const s = students.find((x) => x.id === id);
  if (!s) return;
  $("editId").value = s.id;
  $("name").value = s.name; $("roll").value = s.roll;
  $("email").value = s.email; $("course").value = s.course;
  $("phone").value = s.phone || "";
  $("submitBtn").textContent = "Save Changes";
  $("cancelEdit").hidden = false;
  window.scrollTo({ top: 0, behavior: "smooth" });
};

$("cancelEdit").addEventListener("click", resetStudentForm);

window.deleteStudent = async function (id) {
  const s = students.find((x) => x.id === id);
  if (!confirm(`Delete ${s ? s.name : "this student"}?`)) return;
  try {
    if (await checkApi()) await api(`/api/students/${id}`, { method: "DELETE" });
    else {
      students = students.filter((x) => x.id !== id);
      LS.set("students", students);
    }
    toast("Student deleted 🗑");
    await loadStudents();
    loadStats();
  } catch (err) {
    toast("⚠️ " + err.message);
  }
};

$("exportBtn").addEventListener("click", async () => {
  if (await checkApi()) {
    const res = await fetch("/api/export", {
      headers: { Authorization: "Bearer " + session.token },
    });
    if (!res.ok) return toast("⚠️ Export failed — admin login required");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(await res.blob());
    a.download = "students.csv";
    a.click();
    return;
  }
  const rows = [["ID", "Name", "Roll", "Email", "Course", "Phone"],
    ...students.map((s) => [s.id, s.name, s.roll, s.email, s.course, s.phone || ""])];
  const csv = rows.map((r) => r.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(",")).join("\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
  a.download = "students.csv";
  a.click();
});

// ---------- Dashboard ----------
async function loadStats() {
  let stats;
  if (await checkApi()) {
    stats = await api("/api/stats");
  } else {
    const today = new Date().toISOString().slice(0, 10);
    const att = LS.get("attendance", {})[today] || {};
    stats = {
      total_students: students.length,
      total_courses: new Set(students.map((s) => s.course)).size,
      present_today: Object.values(att).filter((v) => v === "present").length,
    };
  }
  $("statTotal").textContent = stats.total_students;
  $("statCourses").textContent = stats.total_courses;
  $("statPresent").textContent = stats.present_today;
}

// ---------- Attendance ----------
$("attendanceDate").value = new Date().toISOString().slice(0, 10);
$("attendanceDate").addEventListener("change", loadAttendance);

async function loadAttendance() {
  const date = $("attendanceDate").value;
  let rows;
  if (await checkApi()) {
    rows = await api(`/api/attendance?date=${date}`);
  } else {
    const att = LS.get("attendance", {})[date] || {};
    rows = students.map((s) => ({ ...s, status: att[s.id] || null }));
  }
  $("attendanceTable").innerHTML = rows.map((s) => `
    <tr>
      <td>${esc(s.name)}</td><td>${esc(s.roll)}</td><td>${esc(s.course)}</td>
      <td>
        <button class="status-btn ${s.status === "present" ? "present" : ""}"
          onclick="markStatus(this, ${s.id}, 'present')">Present</button>
        <button class="status-btn ${s.status === "absent" ? "absent" : ""}"
          onclick="markStatus(this, ${s.id}, 'absent')">Absent</button>
      </td>
    </tr>`).join("") || `<tr><td colspan="4">No students yet.</td></tr>`;
}

const attendanceDraft = {};
window.markStatus = function (btn, studentId, status) {
  attendanceDraft[studentId] = status;
  const cell = btn.parentElement;
  cell.querySelectorAll(".status-btn").forEach((b) => b.classList.remove("present", "absent"));
  btn.classList.add(status);
};

$("saveAttendance").addEventListener("click", async () => {
  const date = $("attendanceDate").value;
  const records = Object.entries(attendanceDraft).map(([student_id, status]) => ({
    student_id: Number(student_id), status,
  }));
  if (!records.length) return toast("Pehle present/absent mark karo");
  try {
    if (await checkApi()) {
      await api("/api/attendance", { method: "POST", body: JSON.stringify({ date, records }) });
    } else {
      const all = LS.get("attendance", {});
      all[date] = { ...(all[date] || {}), ...attendanceDraft };
      LS.set("attendance", all);
    }
    toast("Attendance saved ✅");
    loadStats();
  } catch (err) {
    toast("⚠️ " + err.message);
  }
});

// ---------- Marks ----------
function renderMarksStudentOptions() {
  $("marksStudent").innerHTML = students.length
    ? students.map((s) => `<option value="${s.id}">${esc(s.name)} (${esc(s.roll)})</option>`).join("")
    : `<option value="">No students</option>`;
}

async function loadMarks() {
  let rows;
  if (await checkApi()) {
    rows = await api("/api/marks");
  } else {
    rows = LS.get("marks", []).map((m) => {
      const s = students.find((x) => x.id === m.student_id) || {};
      return { ...m, name: s.name || "?", roll: s.roll || "?" };
    });
  }
  $("marksTable").innerHTML = rows.map((m) => `
    <tr>
      <td>${esc(m.name)}</td><td>${esc(m.roll)}</td><td>${esc(m.subject)}</td>
      <td>${esc(m.marks)} / ${esc(m.max_marks)}</td>
      <td>${((m.marks / m.max_marks) * 100).toFixed(1)}%</td>
      <td><button class="danger" onclick="deleteMarks(${m.id})">🗑 Delete</button></td>
    </tr>`).join("") || `<tr><td colspan="6">No marks records yet.</td></tr>`;
}

$("marksForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const data = {
    student_id: Number($("marksStudent").value),
    subject: $("marksSubject").value.trim(),
    marks: Number($("marksValue").value),
    max_marks: Number($("marksMax").value),
  };
  if (data.marks < 0 || data.marks > data.max_marks)
    return toast("⚠️ Marks max marks se zyada nahi ho sakte");
  try {
    if (await checkApi()) {
      await api("/api/marks", { method: "POST", body: JSON.stringify(data) });
    } else {
      const marks = LS.get("marks", []);
      marks.push({ id: Date.now(), ...data });
      LS.set("marks", marks);
    }
    toast("Marks added ✅");
    $("marksForm").reset();
    $("marksMax").value = 100;
    loadMarks();
  } catch (err) {
    toast("⚠️ " + err.message);
  }
});

window.deleteMarks = async function (id) {
  if (!confirm("Delete this marks record?")) return;
  try {
    if (await checkApi()) await api(`/api/marks/${id}`, { method: "DELETE" });
    else LS.set("marks", LS.get("marks", []).filter((m) => m.id !== id));
    toast("Marks deleted 🗑");
    loadMarks();
  } catch (err) {
    toast("⚠️ " + err.message);
  }
};

// ---------- Settings ----------
async function loadSettings() {
  let settings;
  if (await checkApi()) settings = await api("/api/settings");
  else settings = LS.get("settings", { institute_name: "My Institute", theme: "light", academic_year: "2026-27" });
  applySettings(settings);
  $("setInstitute").value = settings.institute_name || "";
  $("setYear").value = settings.academic_year || "";
  $("setTheme").value = settings.theme || "light";
}

function applySettings(settings) {
  $("instituteName").textContent = settings.institute_name || "My Institute";
  $("academicYear").textContent = settings.academic_year ? "Academic Year " + settings.academic_year : "";
  document.body.classList.toggle("dark", settings.theme === "dark");
  document.title = `${settings.institute_name || "Student"} — Student Management System`;
}

$("settingsForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const settings = {
    institute_name: $("setInstitute").value.trim() || "My Institute",
    academic_year: $("setYear").value.trim(),
    theme: $("setTheme").value,
  };
  const newAdminPassword = $("setAdminPassword").value.trim();
  if (newAdminPassword && newAdminPassword.length < 6)
    return toast("⚠️ Admin password kam se kam 6 characters ka ho");
  try {
    if (await checkApi()) {
      await api("/api/settings", {
        method: "PUT",
        body: JSON.stringify({ ...settings, admin_password: newAdminPassword }),
      });
    } else {
      LS.set("settings", settings);
      if (newAdminPassword) LS.set("admin_password", newAdminPassword);
    }
    $("setAdminPassword").value = "";
    applySettings(settings);
    toast("Settings saved ⚙️✅");
  } catch (err) {
    toast("⚠️ " + err.message);
  }
});

// ---------- Init ----------
(async function init() {
  setLoginRole("admin");
  if (session) {
    try {
      await enterApp();
      return;
    } catch {
      session = null;
      sessionStorage.removeItem("sms_session");
    }
  }
  $("loginScreen").hidden = false;
  $("appLayout").hidden = true;
})();
