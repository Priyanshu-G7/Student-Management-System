
// Student Management System

let students = JSON.parse(localStorage.getItem("students")) || [];

const studentForm = document.getElementById("studentForm");
const studentList = document.getElementById("studentList");
const totalStudents = document.getElementById("totalStudents");
const searchInput = document.getElementById("search");

let editIndex = -1;

// Save Data
function saveStudents() {
    localStorage.setItem("students", JSON.stringify(students));
}

// Display Students
function displayStudents(data = students) {

    studentList.innerHTML = "";

    data.forEach((student) => {

        const row = document.createElement("tr");

        const nameCell = document.createElement("td");
        nameCell.textContent = student.name;

        const rollCell = document.createElement("td");
        rollCell.textContent = student.roll;

        const emailCell = document.createElement("td");
        emailCell.textContent = student.email;

        const courseCell = document.createElement("td");
        courseCell.textContent = student.course;

        const actionCell = document.createElement("td");

        const editButton = document.createElement("button");
        editButton.textContent = "Edit";
        editButton.style.marginRight = "5px";
        editButton.onclick = () => editStudent(student.roll);

        const deleteButton = document.createElement("button");
        deleteButton.textContent = "Delete";
        deleteButton.style.background = "#dc2626";
        deleteButton.onclick = () => deleteStudent(student.roll);

        actionCell.append(editButton, deleteButton);

        row.append(
            nameCell,
            rollCell,
            emailCell,
            courseCell,
            actionCell
        );

        studentList.appendChild(row);
    });

    totalStudents.textContent = students.length;
}

// Add or Update Student
studentForm.addEventListener("submit", function(event) {

    event.preventDefault();

    const name = document.getElementById("name").value.trim();
    const roll = document.getElementById("roll").value.trim();
    const email = document.getElementById("email").value.trim();
    const course = document.getElementById("course").value.trim();

    if (!name || !roll || !email || !course) {
        alert("Please fill all fields!");
        return;
    }

    const duplicate = students.some((student, index) =>
        student.roll === roll && index !== editIndex
    );

    if (duplicate) {
        alert("This Roll Number already exists!");
        return;
    }

    const studentData = {
        name,
        roll,
        email,
        course
    };

    if (editIndex === -1) {
        students.push(studentData);
        alert("Student Added Successfully!");
    } else {
        students[editIndex] = studentData;
        alert("Student Updated Successfully!");
        editIndex = -1;
    }

    saveStudents();
    displayStudents();
    studentForm.reset();
});

// Edit Student
function editStudent(roll) {

    const index = students.findIndex(s => s.roll === roll);

    if (index === -1) return;

    const student = students[index];

    document.getElementById("name").value = student.name;
    document.getElementById("roll").value = student.roll;
    document.getElementById("email").value = student.email;
    document.getElementById("course").value = student.course;

    editIndex = index;

    document.querySelector(".student-section").scrollIntoView({
        behavior: "smooth"
    });
}

// Delete Student
function deleteStudent(roll) {

    if (confirm("Are you sure you want to delete this student?")) {

        students = students.filter(student => student.roll !== roll);

        saveStudents();
        displayStudents();

        alert("Student Deleted Successfully!");
    }
}

// Search Student
searchInput.addEventListener("input", function() {

    const searchText = this.value.toLowerCase();

    const filteredStudents = students.filter(student =>

        student.name.toLowerCase().includes(searchText) ||
        student.roll.toLowerCase().includes(searchText) ||
        student.email.toLowerCase().includes(searchText) ||
        student.course.toLowerCase().includes(searchText)

    );

    displayStudents(filteredStudents);
});

// Initial Display
displayStudents();
