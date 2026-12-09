// ILMORA STUDY NOTES SEARCH

const noteSearch = document.getElementById("noteSearch");
const noteCards = document.querySelectorAll(".note-card");

if (noteSearch) {
    noteSearch.addEventListener("input", function () {
        const searchValue = this.value.toLowerCase().trim();

        noteCards.forEach(function (card) {
            const cardText = card.innerText.toLowerCase();

            if (cardText.includes(searchValue)) {
                card.style.display = "";
            } else {
                card.style.display = "none";
            }
        });
    });
}


// ILMORA CONTACT FORM

const contactForm = document.getElementById("contactForm");

if (contactForm) {
    contactForm.addEventListener("submit", function(event) {
        event.preventDefault();

        const name = document.getElementById("name").value;
        const status = document.getElementById("formStatus");

        status.textContent =
            "Thank you, " + name +
            "! Your form design is working. Message delivery will be enabled later.";

        contactForm.reset();
    });
}


// ILMORA COURSE SEARCH

const courseSearch = document.getElementById("courseSearch");
const courseCards = document.querySelectorAll(".course-card");

if (courseSearch) {
    courseSearch.addEventListener("input", function () {
        const searchValue = this.value.toLowerCase().trim();

        courseCards.forEach(function (card) {
            const cardText = card.innerText.toLowerCase();

            if (cardText.includes(searchValue)) {
                card.style.display = "";
            } else {
                card.style.display = "none";
            }
        });
    });
}


// ILMORA ENROLLMENT FORM

const enrollForm = document.getElementById("enrollForm");

if (enrollForm) {
    enrollForm.addEventListener("submit", function(event) {
        event.preventDefault();

        const studentName = document.getElementById("studentName").value;
        const enrollStatus = document.getElementById("enrollStatus");

        enrollStatus.textContent =
            "Thank you, " + studentName +
            "! Your enrollment form has been submitted successfully. Enrollment processing will be enabled later.";

        enrollStatus.style.color = "green";
        enrollForm.reset();
    });
}



// ==========================================
// ILMORA LOGIN FORM
// ==========================================

const loginForm = document.getElementById("loginForm");

if (loginForm) {

    loginForm.addEventListener("submit", function(event) {

        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value;

        const loginStatus = document.getElementById("loginStatus");

        if (!email || !password) {

            event.preventDefault();

            loginStatus.textContent = "Please enter your email and password.";
            loginStatus.style.color = "red";

            return;
        }

        // Allow Flask to process login.
    });
}


// ==========================================
// ILMORA SIGNUP FORM
// ==========================================

const signupForm = document.getElementById("signupForm");

if (signupForm) {

    signupForm.addEventListener("submit", function(event) {

        const password = document.getElementById("signupPassword").value;
        const confirmPassword = document.getElementById("confirmPassword").value;

        const signupStatus = document.getElementById("signupStatus");

        if (password !== confirmPassword) {

            event.preventDefault();

            signupStatus.textContent = "Passwords do not match. Please try again.";
            signupStatus.style.color = "red";

            return;
        }

        if (password.length < 8) {

            event.preventDefault();

            signupStatus.textContent = "Password must be at least 8 characters long.";
            signupStatus.style.color = "red";

            return;
        }

        // Allow Flask to process signup.
    });
}


// ==========================================
// ILMORA SHOW / HIDE PASSWORD
// ==========================================

const passwordToggles = document.querySelectorAll(".toggle-password");

passwordToggles.forEach(function(button) {

    button.addEventListener("click", function() {

        const targetId = this.getAttribute("data-target");

        const passwordInput = document.getElementById(targetId);

        if (!passwordInput) return;

        if (passwordInput.type === "password") {

            passwordInput.type = "text";

            this.setAttribute("aria-label", "Hide password");

        } else {

            passwordInput.type = "password";

            this.setAttribute("aria-label", "Show password");

        }
    });
});


// ==========================================
// ILMORA FORGOT PASSWORD FORM
// ==========================================

const forgotForm = document.getElementById("forgotForm");

if (forgotForm) {

    forgotForm.addEventListener("submit", function(event) {

        // Forgot Password backend is not implemented yet.
        event.preventDefault();

        const forgotStatus = document.getElementById("forgotStatus");

        if (forgotStatus) {

            forgotStatus.textContent =
                "Password recovery is not available yet. Please contact support.";

            forgotStatus.style.color = "red";
        }
    });
}

// ILMORA ADD COURSE FORM

const addCourseForm = document.getElementById("addCourseForm");

if (addCourseForm) {
    addCourseForm.addEventListener("submit", function(event) {
        event.preventDefault();

        const courseTitle = document.getElementById("courseTitle").value;
        const courseStatusMessage = document.getElementById("courseStatusMessage");

        courseStatusMessage.textContent =
            courseTitle + " has been submitted successfully! Course management will be enabled later.";

        courseStatusMessage.style.color = "green";
        addCourseForm.reset();
    });
}


// ILMORA ADD STUDY NOTES FORM

const addNotesForm = document.getElementById("addNotesForm");

if (addNotesForm) {
    addNotesForm.addEventListener("submit", function(event) {
        event.preventDefault();

        const noteTitleValue = document.getElementById("noteTitle").value;
        const notesStatusMessage = document.getElementById("notesStatusMessage");

        notesStatusMessage.textContent =
            noteTitleValue + " has been submitted successfully! Study notes management will be enabled later.";

        notesStatusMessage.style.color = "green";
        addNotesForm.reset();
    });
}


// ILMORA COURSE EDIT AND DELETE
// This code runs only on admin-courses.html.

const courseTable = window.location.pathname.includes("admin-courses.html")
    ? document.querySelector(".students-table")
    : null;

if (courseTable) {
    const deleteButtons = courseTable.querySelectorAll(".delete-btn");

    deleteButtons.forEach(function(button) {
        button.addEventListener("click", function() {
            const confirmDelete = confirm("Are you sure you want to delete this course?");

            if (confirmDelete) {
                this.closest("tr").remove();
            }
        });
    });

    const editButtons = courseTable.querySelectorAll(".edit-btn");

    editButtons.forEach(function(button) {
        button.addEventListener("click", function() {
            const row = this.closest("tr");
            const cells = row.querySelectorAll("td");

            const courseName = prompt("Enter Course Name:", cells[0].textContent);
            if (courseName === null) return;

            const category = prompt("Enter Category:", cells[1].textContent);
            if (category === null) return;

            const duration = prompt("Enter Duration:", cells[2].textContent);
            if (duration === null) return;

            const price = prompt("Enter Price:", cells[3].textContent);
            if (price === null) return;

            cells[0].textContent = courseName;
            cells[1].textContent = category;
            cells[2].textContent = duration;
            cells[3].textContent = price;

            alert("Course updated successfully!");
        });
    });
}


// ILMORA NOTES EDIT AND DELETE

const notesTable = document.querySelector(".students-table");

if (notesTable && window.location.pathname.includes("admin-notes.html")) {
    const noteDeleteButtons = notesTable.querySelectorAll(".delete-btn");

    noteDeleteButtons.forEach(function(button) {
        button.addEventListener("click", function() {
            const confirmDelete = confirm("Are you sure you want to delete these notes?");

            if (confirmDelete) {
                this.closest("tr").remove();
            }
        });
    });

    const noteEditButtons = notesTable.querySelectorAll(".edit-btn");

    noteEditButtons.forEach(function(button) {
        button.addEventListener("click", function() {
            const row = this.closest("tr");
            const cells = row.querySelectorAll("td");

            const title = prompt("Enter Note Title:", cells[0].textContent);
            if (title === null) return;

            const subject = prompt("Enter Subject:", cells[1].textContent);
            if (subject === null) return;

            const fileType = prompt("Enter File Type:", cells[2].textContent);
            if (fileType === null) return;

            const uploadDate = prompt("Enter Upload Date:", cells[3].textContent);
            if (uploadDate === null) return;

            const status = prompt("Enter Status (Published or Draft):", cells[4].textContent.trim());
            if (status === null) return;

            cells[0].textContent = title;
            cells[1].textContent = subject;
            cells[2].textContent = fileType;
            cells[3].textContent = uploadDate;

            cells[4].innerHTML = status.toLowerCase() === "published"
                ? '<span class="student-status active">Published</span>'
                : '<span class="student-status inactive">Draft</span>';

            alert("Study notes updated successfully!");
        });
    });
}



// ILMORA ENROLLMENT MANAGEMENT

const enrollmentTable = document.querySelector(".students-table");

if (enrollmentTable && window.location.pathname.includes("admin-enrollments.html")) {

    // APPROVE ENROLLMENT
    const approveButtons = enrollmentTable.querySelectorAll(".approve-btn");

    approveButtons.forEach(function(button) {
        button.addEventListener("click", function() {
            const row = this.closest("tr");
            const statusCell = row.querySelectorAll("td")[4];

            statusCell.innerHTML =
                '<span class="student-status active">Approved</span>';

            alert("Enrollment approved successfully!");
        });
    });

    // REJECT ENROLLMENT
    const rejectButtons = enrollmentTable.querySelectorAll(".reject-btn");

    rejectButtons.forEach(function(button) {
        button.addEventListener("click", function() {
            const row = this.closest("tr");
            const statusCell = row.querySelectorAll("td")[4];

            statusCell.innerHTML =
                '<span class="student-status inactive">Rejected</span>';

            alert("Enrollment rejected successfully!");
        });
    });

    // DELETE ENROLLMENT
    const deleteButtons = enrollmentTable.querySelectorAll(".delete-btn");

    deleteButtons.forEach(function(button) {
        button.addEventListener("click", function() {
            const confirmDelete = confirm("Are you sure you want to delete this enrollment?");

            if (confirmDelete) {
                this.closest("tr").remove();
            }
        });
    });
}


// ILMORA MESSAGE MANAGEMENT

const messageTable = document.querySelector(".students-table");

if (messageTable && window.location.pathname.includes("admin-messages.html")) {

    // MARK MESSAGE AS READ
    const readButtons = messageTable.querySelectorAll(".read-message-btn");

    readButtons.forEach(function(button) {
        button.addEventListener("click", function() {
            const row = this.closest("tr");
            const statusCell = row.querySelectorAll("td")[4];

            statusCell.innerHTML =
                '<span class="student-status active">Read</span>';

            alert("Message marked as read!");
        });
    });

    // DELETE MESSAGE
    const messageDeleteButtons = messageTable.querySelectorAll(".delete-btn");

    messageDeleteButtons.forEach(function(button) {
        button.addEventListener("click", function() {
            const confirmDelete = confirm("Are you sure you want to delete this message?");

            if (confirmDelete) {
                this.closest("tr").remove();
            }
        });
    });

    // VIEW MESSAGE
    const viewButtons = messageTable.querySelectorAll(".view-message-btn");

    viewButtons.forEach(function(button) {
        button.addEventListener("click", function() {
            const row = this.closest("tr");
            const cells = row.querySelectorAll("td");

            alert(
                "Sender: " + cells[0].textContent +
                "\nEmail: " + cells[1].textContent +
                "\nSubject: " + cells[2].textContent +
                "\nReceived: " + cells[3].textContent +
                "\nStatus: " + cells[4].textContent
            );
        });
    });
}


// ILMORA STUDENT MANAGEMENT

const studentTable = document.querySelector(".students-table");

if (studentTable && window.location.pathname.includes("students.html")) {

    // VIEW STUDENT
    const viewStudentButtons = studentTable.querySelectorAll(".view-student-btn");

    viewStudentButtons.forEach(function(button) {
        button.addEventListener("click", function() {
            const cells = this.closest("tr").querySelectorAll("td");

            alert(
                "Student Name: " + cells[0].textContent +
                "\nEmail: " + cells[1].textContent +
                "\nCourse: " + cells[2].textContent +
                "\nJoin Date: " + cells[3].textContent +
                "\nStatus: " + cells[4].textContent
            );
        });
    });

    // EDIT STUDENT
    const editStudentButtons = studentTable.querySelectorAll(".edit-btn");

    editStudentButtons.forEach(function(button) {
        button.addEventListener("click", function() {
            const cells = this.closest("tr").querySelectorAll("td");

            const name = prompt("Enter Student Name:", cells[0].textContent);
            if (name === null) return;

            const email = prompt("Enter Email:", cells[1].textContent);
            if (email === null) return;

            const course = prompt("Enter Course:", cells[2].textContent);
            if (course === null) return;

            const joinDate = prompt("Enter Join Date:", cells[3].textContent);
            if (joinDate === null) return;

            const status = prompt("Enter Status (Active or Inactive):", cells[4].textContent.trim());
            if (status === null) return;

            cells[0].textContent = name;
            cells[1].textContent = email;
            cells[2].textContent = course;
            cells[3].textContent = joinDate;

            cells[4].innerHTML = status.toLowerCase() === "active"
                ? '<span class="student-status active">Active</span>'
                : '<span class="student-status inactive">Inactive</span>';

            alert("Student updated successfully!");
        });
    });

    // DELETE STUDENT
    const deleteStudentButtons = studentTable.querySelectorAll(".delete-btn");

    deleteStudentButtons.forEach(function(button) {
        button.addEventListener("click", function() {
            const confirmDelete = confirm("Are you sure you want to delete this student?");

            if (confirmDelete) {
                this.closest("tr").remove();
            }
        });
    });
}


// ILMORA COMMON NOTES VIEWER

const noteTitle = document.getElementById("noteTitle");
const noteDescription = document.getElementById("noteDescription");
const noteContent = document.getElementById("noteContent");

if (noteTitle && noteDescription && noteContent) {

    const notesData = {

        programming: {
            title: "Programming Fundamentals",
            description: "Basic programming concepts and problem-solving techniques.",
            topics: [
                {
                    title: "Introduction to Programming",
                    content: `
                        <h4>What is Programming?</h4>
                        <p>Programming is the process of writing instructions that tell a computer what to do. These instructions are written using programming languages such as Python, Java and C++.</p>

                        <h4>Why is Programming Important?</h4>
                        <ul>
                            <li>It helps solve real-world problems.</li>
                            <li>It is used to develop websites and applications.</li>
                            <li>It supports automation and data processing.</li>
                            <li>It is an important skill in modern technology.</li>
                        </ul>

                        <h4>Examples of Programming Languages</h4>
                        <ul>
                            <li>Python</li>
                            <li>Java</li>
                            <li>C++</li>
                            <li>JavaScript</li>
                        </ul>
                    `
                },
                {
                    title: "Variables and Data Types",
                    content: `
                        <h4>What is a Variable?</h4>
                        <p>A variable is a named storage location used to hold data in a program.</p>

                        <h4>Example in Python</h4>
                        <pre><code>name = "Ali"
age = 20
marks = 85.5</code></pre>

                        <h4>Common Data Types</h4>
                        <ul>
                            <li>Integer: Whole numbers, such as 10 and 25.</li>
                            <li>Float: Decimal numbers, such as 3.14.</li>
                            <li>String: Text, such as "Hello".</li>
                            <li>Boolean: True or False values.</li>
                        </ul>
                    `
                },
                {
                    title: "Loops and Conditions",
                    content: `
                        <h4>Conditional Statements</h4>
                        <p>Conditions allow a program to make decisions based on whether a condition is true or false.</p>

                        <h4>Python Example</h4>
                        <pre><code>age = 18

if age >= 18:
    print("You are an adult")
else:
    print("You are under 18")</code></pre>

                        <h4>What are Loops?</h4>
                        <p>Loops repeat a block of instructions multiple times.</p>

                        <h4>Types of Loops</h4>
                        <ul>
                            <li>For Loop</li>
                            <li>While Loop</li>
                        </ul>

                        <h4>For Loop Example</h4>
                        <pre><code>for number in range(1, 6):
    print(number)</code></pre>
                    `
                },
                {
                    title: "Functions",
                    content: `
                        <h4>What is a Function?</h4>
                        <p>A function is a reusable block of code that performs a specific task.</p>

                        <h4>Benefits of Functions</h4>
                        <ul>
                            <li>Reduce repeated code.</li>
                            <li>Make programs easier to understand.</li>
                            <li>Improve code organization.</li>
                            <li>Make debugging easier.</li>
                        </ul>

                        <h4>Python Example</h4>
                        <pre><code>def greet():
    print("Welcome to Ilmora")

greet()</code></pre>
                    `
                }
            ]
        },

        computer: {
            title: "Computer Fundamentals",
            description: "Introduction to computer systems and hardware.",
            topics: [
                {
                    title: "Introduction to Computers",
                    content: `
                        <h4>What is a Computer?</h4>
                        <p>A computer is an electronic device that accepts data, processes it according to instructions, stores information and produces useful output.</p>

                        <h4>Basic Functions of a Computer</h4>
                        <ul>
                            <li>Input: Receiving data through input devices.</li>
                            <li>Processing: Performing operations on the data.</li>
                            <li>Output: Displaying the processed information.</li>
                            <li>Storage: Saving data for future use.</li>
                        </ul>

                        <h4>Characteristics of Computers</h4>
                        <ul>
                            <li>Speed: Performs operations very quickly.</li>
                            <li>Accuracy: Produces accurate results when given correct instructions and data.</li>
                            <li>Storage: Stores large amounts of information.</li>
                            <li>Automation: Performs tasks automatically according to instructions.</li>
                        </ul>
                    `
                },
                {
                    title: "Computer Hardware",
                    content: `
                        <h4>What is Hardware?</h4>
                        <p>Computer hardware refers to the physical parts of a computer that can be seen and touched.</p>

                        <h4>Main Hardware Components</h4>
                        <ul>
                            <li>CPU: Processes instructions and controls computer operations.</li>
                            <li>RAM: Temporarily stores data currently being used.</li>
                            <li>Hard Drive or SSD: Stores data permanently.</li>
                            <li>Motherboard: Connects the main computer components.</li>
                            <li>Monitor: Displays visual output.</li>
                            <li>Keyboard and Mouse: Allow users to enter information and commands.</li>
                        </ul>

                        <h4>CPU Components</h4>
                        <ul>
                            <li>ALU: Performs arithmetic and logical operations.</li>
                            <li>Control Unit: Directs and coordinates computer activities.</li>
                            <li>Registers: Hold small amounts of data temporarily inside the CPU.</li>
                        </ul>
                    `
                },
                {
                    title: "Computer Software",
                    content: `
                        <h4>What is Software?</h4>
                        <p>Software is a collection of programs and instructions that tell a computer how to perform tasks.</p>

                        <h4>Types of Software</h4>
                        <p><strong>1. System Software:</strong> Manages computer hardware and provides a platform for applications.</p>
                        <ul>
                            <li>Operating Systems</li>
                            <li>Device Drivers</li>
                            <li>Utility Programs</li>
                        </ul>

                        <p><strong>2. Application Software:</strong> Helps users perform specific tasks.</p>
                        <ul>
                            <li>Word Processors</li>
                            <li>Web Browsers</li>
                            <li>Media Players</li>
                            <li>Spreadsheet Applications</li>
                        </ul>

                        <h4>Hardware vs Software</h4>
                        <p>Hardware is the physical part of a computer, while software is the set of instructions that operates the hardware. Both are necessary for a computer system to work.</p>
                    `
                },
                {
                    title: "Input and Output Devices",
                    content: `
                        <h4>Input Devices</h4>
                        <p>Input devices are used to enter data and instructions into a computer.</p>
                        <ul>
                            <li>Keyboard: Enters text and numbers.</li>
                            <li>Mouse: Controls the pointer and selects items.</li>
                            <li>Scanner: Converts physical documents into digital form.</li>
                            <li>Microphone: Records sound.</li>
                            <li>Webcam: Captures images and video.</li>
                        </ul>

                        <h4>Output Devices</h4>
                        <p>Output devices present processed information to the user.</p>
                        <ul>
                            <li>Monitor: Displays text, images and video.</li>
                            <li>Printer: Produces printed documents.</li>
                            <li>Speakers: Produce audio output.</li>
                            <li>Projector: Displays images on a larger screen.</li>
                        </ul>

                        <h4>Input and Output Devices</h4>
                        <p>Some devices, such as touchscreens, can perform both input and output functions.</p>
                    `
                }
            ]
        },

        dataStructures: {
            title: "Data Structures",
            description: "Explore important data structures and their concepts.",
            topics: [
                {
                    title: "Introduction to Data Structures",
                    content: `
                        <h4>What is a Data Structure?</h4>
                        <p>A data structure is a way of organizing and storing data in a computer so that it can be accessed and modified efficiently.</p>

                        <h4>Importance of Data Structures</h4>
                        <ul>
                            <li>Organize data efficiently.</li>
                            <li>Improve searching and sorting operations.</li>
                            <li>Help manage large amounts of information.</li>
                            <li>Improve program performance.</li>
                        </ul>

                        <h4>Types of Data Structures</h4>
                        <ul>
                            <li>Linear: Arrays, Linked Lists, Stacks and Queues.</li>
                            <li>Non-Linear: Trees and Graphs.</li>
                        </ul>
                    `
                },
                {
                    title: "Arrays",
                    content: `
                        <h4>What is an Array?</h4>
                        <p>An array is a data structure that stores multiple elements in an ordered collection. In many programming languages, elements are accessed using an index.</p>

                        <h4>Example in Python</h4>
                        <pre><code>numbers = [10, 20, 30, 40, 50]

print(numbers[0])
print(numbers[2])</code></pre>

                        <h4>Advantages of Arrays</h4>
                        <ul>
                            <li>Easy access to elements by index.</li>
                            <li>Simple way to store related data.</li>
                            <li>Useful for searching and sorting.</li>
                        </ul>

                        <h4>Limitations</h4>
                        <ul>
                            <li>In some languages, arrays have a fixed size.</li>
                            <li>Inserting or deleting elements can require shifting other elements.</li>
                        </ul>
                    `
                },
                {
                    title: "Linked Lists",
                    content: `
                        <h4>What is a Linked List?</h4>
                        <p>A linked list is a linear data structure made up of nodes. Each node stores data and a reference to the next node.</p>

                        <h4>Types of Linked Lists</h4>
                        <ul>
                            <li>Singly Linked List</li>
                            <li>Doubly Linked List</li>
                            <li>Circular Linked List</li>
                        </ul>

                        <h4>Advantages</h4>
                        <ul>
                            <li>Can grow or shrink dynamically.</li>
                            <li>Insertion and deletion can be efficient when the required node position is known.</li>
                        </ul>

                        <h4>Limitations</h4>
                        <ul>
                            <li>No direct index-based access.</li>
                            <li>Extra memory is needed for references.</li>
                        </ul>
                    `
                },
                {
                    title: "Stacks and Queues",
                    content: `
                        <h4>Stack</h4>
                        <p>A stack is a linear data structure that follows LIFO (Last In, First Out). The last element added is the first one removed.</p>

                        <h4>Stack Operations</h4>
                        <ul>
                            <li>Push: Adds an element.</li>
                            <li>Pop: Removes the top element.</li>
                            <li>Peek: Views the top element.</li>
                        </ul>

                        <h4>Queue</h4>
                        <p>A queue is a linear data structure that follows FIFO (First In, First Out). The first element added is the first one removed.</p>

                        <h4>Queue Operations</h4>
                        <ul>
                            <li>Enqueue: Adds an element.</li>
                            <li>Dequeue: Removes an element.</li>
                            <li>Front: Views the first element.</li>
                        </ul>

                        <h4>Real-Life Examples</h4>
                        <ul>
                            <li>Stack: A pile of books.</li>
                            <li>Queue: People waiting in a line.</li>
                        </ul>
                    `
                },
                {
                    title: "Trees",
                    content: `
                        <h4>What is a Tree?</h4>
                        <p>A tree is a non-linear hierarchical data structure made up of nodes connected by edges.</p>

                        <h4>Important Tree Terms</h4>
                        <ul>
                            <li>Root: The topmost node.</li>
                            <li>Parent: A node that has child nodes.</li>
                            <li>Child: A node connected below a parent.</li>
                            <li>Leaf: A node with no children.</li>
                            <li>Subtree: A tree formed from a node and its descendants.</li>
                        </ul>

                        <h4>Types of Trees</h4>
                        <ul>
                            <li>Binary Tree</li>
                            <li>Binary Search Tree</li>
                            <li>AVL Tree</li>
                        </ul>

                        <h4>Applications</h4>
                        <ul>
                            <li>File systems.</li>
                            <li>Database indexing.</li>
                            <li>Searching and sorting.</li>
                            <li>Hierarchical data representation.</li>
                        </ul>
                    `
                }
            ]
        },




        networks: {
            title: "Computer Networks",
            description: "Introduction to computer networking and communication.",
            topics: [
                {
                    title: "Introduction to Networks",
                    content: `
                        <h4>What is a Computer Network?</h4>
                        <p>A computer network is a group of computers and other devices connected together to share information and resources.</p>

                        <h4>Advantages of Networks</h4>
                        <ul>
                            <li>Sharing files and information.</li>
                            <li>Sharing printers and other devices.</li>
                            <li>Communication between users.</li>
                            <li>Sharing internet connections.</li>
                        </ul>

                        <h4>Types of Networks</h4>
                        <ul>
                            <li>LAN: Local Area Network.</li>
                            <li>MAN: Metropolitan Area Network.</li>
                            <li>WAN: Wide Area Network.</li>
                        </ul>
                    `
                },
                {
                    title: "Network Topologies",
                    content: `
                        <h4>What is Network Topology?</h4>
                        <p>Network topology describes how computers and devices are physically or logically arranged in a network.</p>

                        <h4>Common Types</h4>
                        <ul>
                            <li>Bus Topology: All devices connect to a single main cable.</li>
                            <li>Star Topology: All devices connect to a central device.</li>
                            <li>Ring Topology: Devices are connected in a circular arrangement.</li>
                            <li>Mesh Topology: Devices have multiple connections with one another.</li>
                            <li>Tree Topology: Devices are arranged in a hierarchical structure.</li>
                        </ul>
                    `
                },
                {
                    title: "OSI Model",
                    content: `
                        <h4>What is the OSI Model?</h4>
                        <p>The Open Systems Interconnection (OSI) model is a conceptual framework that explains how data travels between devices through seven layers.</p>

                        <h4>Seven Layers of OSI Model</h4>
                        <ol>
                            <li>Physical Layer</li>
                            <li>Data Link Layer</li>
                            <li>Network Layer</li>
                            <li>Transport Layer</li>
                            <li>Session Layer</li>
                            <li>Presentation Layer</li>
                            <li>Application Layer</li>
                        </ol>

                        <h4>Purpose</h4>
                        <p>The OSI model helps understand, design and troubleshoot network communication.</p>
                    `
                },
                {
                    title: "TCP/IP Protocol",
                    content: `
                        <h4>What is TCP/IP?</h4>
                        <p>TCP/IP stands for Transmission Control Protocol / Internet Protocol. It is a set of communication protocols used to connect devices over networks, including the internet.</p>

                        <h4>Main Layers</h4>
                        <ul>
                            <li>Application Layer</li>
                            <li>Transport Layer</li>
                            <li>Internet Layer</li>
                            <li>Network Access Layer</li>
                        </ul>

                        <h4>Common Protocols</h4>
                        <ul>
                            <li>HTTP: Used to access web pages.</li>
                            <li>HTTPS: Secure communication for websites.</li>
                            <li>FTP: Used for file transfer.</li>
                            <li>TCP: Provides reliable data delivery.</li>
                            <li>IP: Handles addressing and routing of data.</li>
                        </ul>
                    `
                }
            ]
        },

        algebra: {
            title: "Algebra",
            description: "Learn basic algebraic concepts and equations.",
            topics: [
                {
                    title: "Introduction to Algebra",
                    content: `
                        <h4>What is Algebra?</h4>
                        <p>Algebra is a branch of mathematics that uses letters, symbols and numbers to represent unknown values and relationships.</p>

                        <h4>Basic Terms</h4>
                        <ul>
                            <li>Variable: A symbol representing an unknown value, such as x or y.</li>
                            <li>Constant: A fixed numerical value.</li>
                            <li>Coefficient: A number multiplied by a variable.</li>
                            <li>Expression: A combination of numbers, variables and operations.</li>
                        </ul>

                        <h4>Example</h4>
                        <p>In the expression 5x + 3, x is the variable, 5 is the coefficient and 3 is the constant.</p>
                    `
                },
                {
                    title: "Algebraic Expressions",
                    content: `
                        <h4>What is an Algebraic Expression?</h4>
                        <p>An algebraic expression is a mathematical phrase containing variables, constants and operations.</p>

                        <h4>Examples</h4>
                        <ul>
                            <li>2x + 5</li>
                            <li>3a - 7</li>
                            <li>x² + 4x + 4</li>
                        </ul>

                        <h4>Like Terms</h4>
                        <p>Like terms contain the same variables raised to the same powers.</p>

                        <h4>Example</h4>
                        <p>3x + 5x = 8x</p>

                        <h4>Basic Operations</h4>
                        <ul>
                            <li>Addition</li>
                            <li>Subtraction</li>
                            <li>Multiplication</li>
                            <li>Division</li>
                        </ul>
                    `
                },
                {
                    title: "Linear Equations",
                    content: `
                        <h4>What is a Linear Equation?</h4>
                        <p>A linear equation is an equation in which the highest power of the variable is one.</p>

                        <h4>General Form</h4>
                        <p>ax + b = 0, where a is not equal to zero.</p>

                        <h4>Example</h4>
                        <p>Solve: 2x + 4 = 10</p>
                        <ol>
                            <li>2x + 4 = 10</li>
                            <li>2x = 10 - 4</li>
                            <li>2x = 6</li>
                            <li>x = 3</li>
                        </ol>

                        <h4>Applications</h4>
                        <p>Linear equations are used in business calculations, budgeting, science and everyday problem-solving.</p>
                    `
                },
                {
                    title: "Quadratic Equations",
                    content: `
                        <h4>What is a Quadratic Equation?</h4>
                        <p>A quadratic equation is an equation in which the highest power of the variable is two.</p>

                        <h4>General Form</h4>
                        <p>ax² + bx + c = 0, where a is not equal to zero.</p>

                        <h4>Quadratic Formula</h4>
                        <p>x = (-b ± √(b² - 4ac)) / 2a</p>

                        <h4>Example</h4>
                        <p>Solve: x² - 5x + 6 = 0</p>
                        <p>Factorizing:</p>
                        <p>(x - 2)(x - 3) = 0</p>
                        <p>Therefore, x = 2 or x = 3.</p>
                    `
                }
            ]
        },

        geometry: {
            title: "Geometry",
            description: "Understand shapes, angles and geometric measurements.",
            topics: [
                {
                    title: "Introduction to Geometry",
                    content: `
                        <h4>What is Geometry?</h4>
                        <p>Geometry is a branch of mathematics that studies shapes, sizes, positions and properties of figures.</p>

                        <h4>Basic Geometric Concepts</h4>
                        <ul>
                            <li>Point: An exact position in space.</li>
                            <li>Line: A straight path extending infinitely in both directions.</li>
                            <li>Line Segment: A part of a line with two endpoints.</li>
                            <li>Ray: A line that starts at one point and extends infinitely in one direction.</li>
                            <li>Plane: A flat surface extending in two dimensions.</li>
                        </ul>
                    `
                },
                {
                    title: "Lines and Angles",
                    content: `
                        <h4>What is an Angle?</h4>
                        <p>An angle is formed when two rays meet at a common endpoint called the vertex.</p>

                        <h4>Types of Angles</h4>
                        <ul>
                            <li>Acute Angle: Less than 90 degrees.</li>
                            <li>Right Angle: Exactly 90 degrees.</li>
                            <li>Obtuse Angle: Greater than 90 but less than 180 degrees.</li>
                            <li>Straight Angle: Exactly 180 degrees.</li>
                            <li>Reflex Angle: Greater than 180 but less than 360 degrees.</li>
                        </ul>

                        <h4>Important Facts</h4>
                        <ul>
                            <li>Angles on a straight line add up to 180 degrees.</li>
                            <li>Angles around a point add up to 360 degrees.</li>
                        </ul>
                    `
                },
                {
                    title: "Types of Triangles",
                    content: `
                        <h4>What is a Triangle?</h4>
                        <p>A triangle is a closed geometric shape with three sides, three vertices and three angles.</p>

                        <h4>Types Based on Sides</h4>
                        <ul>
                            <li>Equilateral: All three sides are equal.</li>
                            <li>Isosceles: Two sides are equal.</li>
                            <li>Scalene: All sides are different.</li>
                        </ul>

                        <h4>Types Based on Angles</h4>
                        <ul>
                            <li>Acute Triangle: All angles are less than 90 degrees.</li>
                            <li>Right Triangle: One angle is exactly 90 degrees.</li>
                            <li>Obtuse Triangle: One angle is greater than 90 degrees.</li>
                        </ul>

                        <h4>Important Rule</h4>
                        <p>The sum of the three interior angles of a triangle is always 180 degrees.</p>
                    `
                },
                {
                    title: "Area and Perimeter",
                    content: `
                        <h4>What is Area?</h4>
                        <p>Area is the amount of surface covered by a two-dimensional shape.</p>

                        <h4>What is Perimeter?</h4>
                        <p>Perimeter is the total length of the boundary of a shape.</p>

                        <h4>Common Formulas</h4>
                        <ul>
                            <li>Square Area = Side × Side</li>
                            <li>Square Perimeter = 4 × Side</li>
                            <li>Rectangle Area = Length × Width</li>
                            <li>Rectangle Perimeter = 2 × (Length + Width)</li>
                            <li>Triangle Area = ½ × Base × Height</li>
                            <li>Circle Area = π × Radius²</li>
                            <li>Circle Circumference = 2 × π × Radius</li>
                        </ul>
                    `
                }
            ]
        },

        statistics: {
            title: "Statistics",
            description: "Learn data collection, analysis and basic statistical methods.",
            topics: [
                {
                    title: "Introduction to Statistics",
                    content: `
                        <h4>What is Statistics?</h4>
                        <p>Statistics is the branch of mathematics that deals with collecting, organizing, analyzing, interpreting and presenting data.</p>

                        <h4>Types of Statistics</h4>
                        <ul>
                            <li>Descriptive Statistics: Summarizes and describes data.</li>
                            <li>Inferential Statistics: Uses sample data to make conclusions about a larger population.</li>
                        </ul>

                        <h4>Important Terms</h4>
                        <ul>
                            <li>Population: The complete group being studied.</li>
                            <li>Sample: A smaller group selected from a population.</li>
                            <li>Data: Information collected for analysis.</li>
                            <li>Variable: A characteristic that can take different values.</li>
                        </ul>
                    `
                },
                {
                    title: "Mean, Median and Mode",
                    content: `
                        <h4>Mean</h4>
                        <p>Mean is the average of a set of numbers. It is calculated by adding all values and dividing by the number of values.</p>

                        <p>Example: 2, 4, 6, 8</p>
                        <p>Mean = (2 + 4 + 6 + 8) / 4 = 5</p>

                        <h4>Median</h4>
                        <p>Median is the middle value when data is arranged in ascending or descending order.</p>

                        <p>Example: 2, 4, 6, 8, 10</p>
                        <p>Median = 6</p>

                        <h4>Mode</h4>
                        <p>Mode is the value that appears most frequently in a dataset.</p>

                        <p>Example: 2, 3, 3, 4, 5</p>
                        <p>Mode = 3</p>
                    `
                },
                {
                    title: "Range and Data Distribution",
                    content: `
                        <h4>What is Range?</h4>
                        <p>Range is the difference between the maximum and minimum values in a dataset.</p>

                        <h4>Example</h4>
                        <p>Data: 5, 10, 15, 20, 25</p>
                        <p>Range = 25 - 5 = 20</p>

                        <h4>Data Distribution</h4>
                        <p>Data distribution describes how values are spread across a dataset.</p>

                        <h4>Common Measures</h4>
                        <ul>
                            <li>Range</li>
                            <li>Variance</li>
                            <li>Standard Deviation</li>
                            <li>Quartiles</li>
                        </ul>

                        <h4>Importance</h4>
                        <p>Measures of distribution help understand variation, consistency and patterns in data.</p>
                    `
                },
                {
                    title: "Introduction to Probability",
                    content: `
                        <h4>What is Probability?</h4>
                        <p>Probability is the mathematical study of how likely an event is to happen.</p>

                        <h4>Probability Formula</h4>
                        <p>Probability = Number of Favorable Outcomes / Total Number of Possible Outcomes</p>

                        <h4>Example</h4>
                        <p>When a fair coin is tossed, the probability of getting heads is:</p>
                        <p>P(Heads) = 1/2</p>

                        <h4>Probability Values</h4>
                        <ul>
                            <li>0: Impossible event.</li>
                            <li>0.5: Equal chance.</li>
                            <li>1: Certain event.</li>
                        </ul>
                    `
                }
            ]
        },

        calculus: {
            title: "Calculus",
            description: "Explore limits, derivatives and integration.",
            topics: [
                {
                    title: "Introduction to Calculus",
                    content: `
                        <h4>What is Calculus?</h4>
                        <p>Calculus is a branch of mathematics that studies change and accumulation.</p>

                        <h4>Main Branches</h4>
                        <ul>
                            <li>Differential Calculus: Studies rates of change and derivatives.</li>
                            <li>Integral Calculus: Studies accumulation and areas under curves.</li>
                        </ul>

                        <h4>Applications</h4>
                        <ul>
                            <li>Physics and engineering.</li>
                            <li>Economics and business.</li>
                            <li>Computer science and machine learning.</li>
                            <li>Motion and optimization problems.</li>
                        </ul>
                    `
                },
                {
                    title: "Limits",
                    content: `
                        <h4>What is a Limit?</h4>
                        <p>A limit describes the value that a function approaches as its input gets closer to a particular number.</p>

                        <h4>Example</h4>
                        <p>Consider f(x) = x + 2.</p>
                        <p>As x approaches 3, f(x) approaches 5.</p>

                        <h4>Importance of Limits</h4>
                        <ul>
                            <li>Help define derivatives.</li>
                            <li>Help understand continuity.</li>
                            <li>Form the foundation of calculus.</li>
                        </ul>
                    `
                },
                {
                    title: "Derivatives",
                    content: `
                        <h4>What is a Derivative?</h4>
                        <p>A derivative measures the instantaneous rate of change of a function with respect to a variable.</p>

                        <h4>Power Rule</h4>
                        <p>If f(x) = xⁿ, then f'(x) = n × xⁿ⁻¹.</p>

                        <h4>Example</h4>
                        <p>f(x) = x³</p>
                        <p>f'(x) = 3x²</p>

                        <h4>Applications</h4>
                        <ul>
                            <li>Calculating speed and acceleration.</li>
                            <li>Finding maximum and minimum values.</li>
                            <li>Optimization problems.</li>
                        </ul>
                    `
                },
                {
                    title: "Integration",
                    content: `
                        <h4>What is Integration?</h4>
                        <p>Integration is a mathematical process used to calculate accumulation, areas under curves and antiderivatives.</p>

                        <h4>Basic Power Rule</h4>
                        <p>∫ xⁿ dx = xⁿ⁺¹ / (n + 1) + C, where n is not equal to -1.</p>

                        <h4>Example</h4>
                        <p>∫ x² dx = x³/3 + C</p>

                        <h4>Applications</h4>
                        <ul>
                            <li>Finding areas under curves.</li>
                            <li>Calculating distance from velocity.</li>
                            <li>Measuring accumulated quantities.</li>
                        </ul>
                    `
                }
            ]
        },

        grammar: {
            title: "English Grammar",
            description: "Improve your English grammar and sentence structure.",
            topics: [
                {
                    title: "Parts of Speech",
                    content: `
                        <h4>What are Parts of Speech?</h4>
                        <p>Parts of speech are categories of words based on their roles in a sentence.</p>

                        <h4>Eight Parts of Speech</h4>
                        <ol>
                            <li>Noun: Names a person, place, thing or idea.</li>
                            <li>Pronoun: Replaces a noun.</li>
                            <li>Verb: Shows an action or state.</li>
                            <li>Adjective: Describes a noun or pronoun.</li>
                            <li>Adverb: Modifies a verb, adjective or another adverb.</li>
                            <li>Preposition: Shows relationships between words.</li>
                            <li>Conjunction: Connects words or sentences.</li>
                            <li>Interjection: Expresses sudden feelings.</li>
                        </ol>

                        <h4>Example</h4>
                        <p>Ali quickly opened the small door.</p>
                        <ul>
                            <li>Ali: Noun</li>
                            <li>Quickly: Adverb</li>
                            <li>Opened: Verb</li>
                            <li>Small: Adjective</li>
                            <li>The: Article</li>
                            <li>Door: Noun</li>
                        </ul>
                    `
                },
                {
                    title: "Tenses",
                    content: `
                        <h4>What are Tenses?</h4>
                        <p>Tenses show the time of an action or event.</p>

                        <h4>Three Main Tenses</h4>
                        <ul>
                            <li>Present Tense: Describes current actions or general facts.</li>
                            <li>Past Tense: Describes completed actions in the past.</li>
                            <li>Future Tense: Describes actions that will happen later.</li>
                        </ul>

                        <h4>Examples</h4>
                        <ul>
                            <li>Present: I study English.</li>
                            <li>Past: I studied English.</li>
                            <li>Future: I will study English.</li>
                        </ul>

                        <h4>Four Forms</h4>
                        <p>Each main tense has four forms: Simple, Continuous, Perfect and Perfect Continuous.</p>
                    `
                },
                {
                    title: "Sentence Structure",
                    content: `
                        <h4>What is a Sentence?</h4>
                        <p>A sentence is a group of words that expresses a complete thought.</p>

                        <h4>Basic Sentence Structure</h4>
                        <p>Subject + Verb + Object</p>

                        <h4>Example</h4>
                        <p>Ali reads a book.</p>
                        <ul>
                            <li>Subject: Ali</li>
                            <li>Verb: Reads</li>
                            <li>Object: A book</li>
                        </ul>

                        <h4>Types of Sentences</h4>
                        <ul>
                            <li>Declarative: Makes a statement.</li>
                            <li>Interrogative: Asks a question.</li>
                            <li>Imperative: Gives a command or request.</li>
                            <li>Exclamatory: Expresses strong emotion.</li>
                        </ul>
                    `
                },
                {
                    title: "Articles",
                    content: `
                        <h4>What are Articles?</h4>
                        <p>Articles are words used before nouns to identify whether something is specific or general.</p>

                        <h4>Types of Articles</h4>
                        <ul>
                            <li>A: Used before a singular countable noun beginning with a consonant sound.</li>
                            <li>An: Used before a singular countable noun beginning with a vowel sound.</li>
                            <li>The: Used for a specific person, place or thing.</li>
                        </ul>

                        <h4>Examples</h4>
                        <ul>
                            <li>A book</li>
                            <li>An apple</li>
                            <li>The sun</li>
                            <li>The teacher</li>
                        </ul>
                    `
                }
            ]
        },

        vocabulary: {
            title: "English Vocabulary",
            description: "Build a stronger vocabulary with useful English words.",
            topics: [
                {
                    title: "Introduction to Vocabulary",
                    content: `
                        <h4>What is Vocabulary?</h4>
                        <p>Vocabulary is the collection of words a person knows and uses in a language.</p>

                        <h4>Why is Vocabulary Important?</h4>
                        <ul>
                            <li>Improves speaking skills.</li>
                            <li>Helps understand written texts.</li>
                            <li>Improves writing and communication.</li>
                            <li>Builds confidence in English.</li>
                        </ul>

                        <h4>Ways to Improve Vocabulary</h4>
                        <ul>
                            <li>Read books and articles.</li>
                            <li>Learn a few new words daily.</li>
                            <li>Use new words in sentences.</li>
                            <li>Review words regularly.</li>
                        </ul>
                    `
                },
                {
                    title: "Synonyms",
                    content: `
                        <h4>What are Synonyms?</h4>
                        <p>Synonyms are words that have the same or nearly the same meaning.</p>

                        <h4>Examples</h4>
                        <ul>
                            <li>Happy - Joyful</li>
                            <li>Big - Large</li>
                            <li>Small - Tiny</li>
                            <li>Fast - Quick</li>
                            <li>Begin - Start</li>
                            <li>Beautiful - Attractive</li>
                        </ul>

                        <h4>Use in Sentences</h4>
                        <p>She is happy.</p>
                        <p>She is joyful.</p>
                    `
                },
                {
                    title: "Antonyms",
                    content: `
                        <h4>What are Antonyms?</h4>
                        <p>Antonyms are words that have opposite meanings.</p>

                        <h4>Examples</h4>
                        <ul>
                            <li>Hot - Cold</li>
                            <li>Big - Small</li>
                            <li>Happy - Sad</li>
                            <li>Fast - Slow</li>
                            <li>Early - Late</li>
                            <li>Strong - Weak</li>
                        </ul>

                        <h4>Use in Sentences</h4>
                        <p>The weather is hot today.</p>
                        <p>The weather is cold today.</p>
                    `
                },
                {
                    title: "Common English Words",
                    content: `
                        <h4>Useful Daily Words</h4>
                        <ul>
                            <li>Improve: To make something better.</li>
                            <li>Achieve: To successfully reach a goal.</li>
                            <li>Develop: To grow or create something.</li>
                            <li>Important: Having great value or meaning.</li>
                            <li>Opportunity: A chance to do something.</li>
                            <li>Confident: Feeling sure about yourself.</li>
                            <li>Knowledge: Information and understanding.</li>
                            <li>Success: Achieving a desired result.</li>
                        </ul>

                        <h4>Practice</h4>
                        <p>Try using each new word in your own sentence to remember its meaning.</p>
                    `
                }
            ]
        },

        writing: {
            title: "English Writing Skills",
            description: "Develop paragraph, essay and formal writing skills.",
            topics: [
                {
                    title: "Introduction to Writing",
                    content: `
                        <h4>What is Writing?</h4>
                        <p>Writing is the process of expressing thoughts, ideas and information through written language.</p>

                        <h4>Importance of Writing</h4>
                        <ul>
                            <li>Helps communicate ideas clearly.</li>
                            <li>Improves language skills.</li>
                            <li>Supports academic and professional work.</li>
                            <li>Develops critical thinking.</li>
                        </ul>

                        <h4>Good Writing Principles</h4>
                        <ul>
                            <li>Clarity</li>
                            <li>Correct grammar</li>
                            <li>Proper organization</li>
                            <li>Appropriate vocabulary</li>
                        </ul>
                    `
                },
                {
                    title: "Paragraph Writing",
                    content: `
                        <h4>What is a Paragraph?</h4>
                        <p>A paragraph is a group of related sentences that develop one main idea.</p>

                        <h4>Parts of a Paragraph</h4>
                        <ul>
                            <li>Topic Sentence: Introduces the main idea.</li>
                            <li>Supporting Sentences: Explain and support the idea.</li>
                            <li>Concluding Sentence: Brings the paragraph to a close.</li>
                        </ul>

                        <h4>Example Topic: My University</h4>
                        <p>My university is an important place for learning and personal development. It provides students with opportunities to gain knowledge, improve their skills and build friendships. Teachers guide students and help them prepare for their future careers. I enjoy learning new things at my university.</p>
                    `
                },
                {
                    title: "Essay Writing",
                    content: `
                        <h4>What is an Essay?</h4>
                        <p>An essay is a structured piece of writing that discusses a particular topic or presents an argument.</p>

                        <h4>Basic Structure</h4>
                        <ul>
                            <li>Introduction: Introduces the topic and main idea.</li>
                            <li>Body Paragraphs: Explain ideas with details and examples.</li>
                            <li>Conclusion: Summarizes the discussion.</li>
                        </ul>

                        <h4>Tips for Writing an Essay</h4>
                        <ul>
                            <li>Understand the topic.</li>
                            <li>Plan your main points.</li>
                            <li>Use clear and relevant examples.</li>
                            <li>Check grammar and spelling.</li>
                        </ul>
                    `
                },
                {
                    title: "Formal Letter Writing",
                    content: `
                        <h4>What is a Formal Letter?</h4>
                        <p>A formal letter is written for official, academic or professional communication.</p>

                        <h4>Basic Format</h4>
                        <ol>
                            <li>Sender's Address</li>
                            <li>Date</li>
                            <li>Receiver's Address</li>
                            <li>Subject</li>
                            <li>Salutation</li>
                            <li>Body of the Letter</li>
                            <li>Closing</li>
                            <li>Name and Signature</li>
                        </ol>

                        <h4>Common Uses</h4>
                        <ul>
                            <li>Job applications.</li>
                            <li>Official requests.</li>
                            <li>Complaints.</li>
                            <li>Academic applications.</li>
                        </ul>
                    `
                }
            ]
        },

        communication: {
            title: "English Communication Skills",
            description: "Improve speaking, listening and communication skills.",
            topics: [
                {
                    title: "Introduction to Communication",
                    content: `
                        <h4>What is Communication?</h4>
                        <p>Communication is the process of sharing information, thoughts and ideas between people.</p>

                        <h4>Main Elements</h4>
                        <ul>
                            <li>Sender: The person who sends the message.</li>
                            <li>Message: The information being shared.</li>
                            <li>Channel: The method used to communicate.</li>
                            <li>Receiver: The person who receives the message.</li>
                            <li>Feedback: The response to the message.</li>
                        </ul>

                        <h4>Types of Communication</h4>
                        <ul>
                            <li>Verbal Communication</li>
                            <li>Non-Verbal Communication</li>
                            <li>Written Communication</li>
                            <li>Visual Communication</li>
                        </ul>
                    `
                },
                {
                    title: "Verbal Communication",
                    content: `
                        <h4>What is Verbal Communication?</h4>
                        <p>Verbal communication involves sharing information through spoken words.</p>

                        <h4>Examples</h4>
                        <ul>
                            <li>Face-to-face conversations.</li>
                            <li>Telephone calls.</li>
                            <li>Meetings and presentations.</li>
                            <li>Classroom discussions.</li>
                        </ul>

                        <h4>Tips for Effective Speaking</h4>
                        <ul>
                            <li>Speak clearly.</li>
                            <li>Use appropriate language.</li>
                            <li>Maintain a suitable speaking pace.</li>
                            <li>Organize your ideas.</li>
                            <li>Respect the listener.</li>
                        </ul>
                    `
                },
                {
                    title: "Non-Verbal Communication",
                    content: `
                        <h4>What is Non-Verbal Communication?</h4>
                        <p>Non-verbal communication involves sending messages without using spoken words.</p>

                        <h4>Examples</h4>
                        <ul>
                            <li>Facial expressions.</li>
                            <li>Eye contact.</li>
                            <li>Body posture.</li>
                            <li>Hand gestures.</li>
                            <li>Personal space.</li>
                        </ul>

                        <h4>Importance</h4>
                        <p>Non-verbal communication helps express emotions, support spoken messages and improve understanding.</p>
                    `
                },
                {
                    title: "Listening Skills",
                    content: `
                        <h4>What is Listening?</h4>
                        <p>Listening is the process of receiving, understanding and interpreting spoken information.</p>

                        <h4>Active Listening</h4>
                        <p>Active listening means giving full attention to the speaker and responding thoughtfully.</p>

                        <h4>Ways to Improve Listening</h4>
                        <ul>
                            <li>Pay attention to the speaker.</li>
                            <li>Avoid unnecessary interruptions.</li>
                            <li>Ask relevant questions.</li>
                            <li>Do not judge before understanding.</li>
                            <li>Summarize important points.</li>
                        </ul>
                    `
                              }
            ]
        },

                dsStatistics: {
            title: "Statistics for Data Science",
            description: "Learn statistical concepts, probability and distributions used in data science.",
            topics: [
                {
                    title: "Introduction to Statistics",
                    content: `
                        <h4>What is Statistics?</h4>
                        <p>Statistics is the branch of mathematics concerned with collecting, organizing, analyzing and interpreting data.</p>

                        <h4>Importance in Data Science</h4>
                        <ul>
                            <li>Helps understand large datasets.</li>
                            <li>Identifies patterns and trends.</li>
                            <li>Supports data-driven decisions.</li>
                            <li>Helps evaluate machine learning models.</li>
                        </ul>

                        <h4>Branches of Statistics</h4>
                        <ul>
                            <li>Descriptive Statistics: Summarizes and describes data.</li>
                            <li>Inferential Statistics: Uses sample data to draw conclusions about a population.</li>
                        </ul>
                    `
                },
                {
                    title: "Mean, Median and Mode",
                    content: `
                        <h4>Measures of Central Tendency</h4>
                        <p>These measures describe the center or typical value of a dataset.</p>

                        <h4>Mean</h4>
                        <p>Mean is the average of all values.</p>
                        <p><strong>Formula:</strong> Mean = Sum of Values / Number of Values</p>
                        <p>Example: 2, 4, 6, 8</p>
                        <p>Mean = 20 / 4 = 5</p>

                        <h4>Median</h4>
                        <p>Median is the middle value after arranging data in order.</p>

                        <h4>Mode</h4>
                        <p>Mode is the value that occurs most frequently.</p>

                        <h4>Example</h4>
                        <p>Dataset: 2, 3, 3, 5, 7</p>
                        <ul>
                            <li>Mean = 4</li>
                            <li>Median = 3</li>
                            <li>Mode = 3</li>
                        </ul>
                    `
                },
                {
                    title: "Probability and Distributions",
                    content: `
                        <h4>What is Probability?</h4>
                        <p>Probability measures how likely an event is to happen.</p>

                        <h4>Probability Formula</h4>
                        <p>Probability = Favorable Outcomes / Total Possible Outcomes</p>

                        <h4>Example</h4>
                        <p>When a fair coin is tossed, the probability of getting heads is 1/2 or 0.5.</p>

                        <h4>Probability Distribution</h4>
                        <p>A probability distribution describes the possible values of a random variable and their probabilities.</p>

                        <h4>Common Distributions</h4>
                        <ul>
                            <li>Normal Distribution: A bell-shaped distribution.</li>
                            <li>Binomial Distribution: Models the number of successes in fixed independent trials.</li>
                            <li>Poisson Distribution: Models the number of events in a fixed interval.</li>
                        </ul>
                    `
                },
                {
                    title: "Variance, Standard Deviation and Correlation",
                    content: `
                        <h4>Variance</h4>
                        <p>Variance measures how spread out data values are from the mean.</p>

                        <h4>Standard Deviation</h4>
                        <p>Standard deviation is the square root of variance and measures the typical spread of data.</p>

                        <h4>Correlation</h4>
                        <p>Correlation measures the strength and direction of a relationship between two variables.</p>

                        <h4>Types of Correlation</h4>
                        <ul>
                            <li>Positive Correlation: Variables tend to increase or decrease together.</li>
                            <li>Negative Correlation: One variable tends to increase when the other decreases.</li>
                            <li>Zero Correlation: No linear relationship is observed.</li>
                        </ul>

                        <h4>Correlation Coefficient</h4>
                        <p>Its value ranges from -1 to +1.</p>
                        <ul>
                            <li>+1: Perfect positive correlation.</li>
                            <li>-1: Perfect negative correlation.</li>
                            <li>0: No linear correlation.</li>
                        </ul>
                    `
                }
            ]
        },
                dsAnalysis: {
            title: "Data Analysis",
            description: "Learn data collection, cleaning, exploration and interpretation.",
            topics: [
                {
                    title: "Introduction to Data Analysis",
                    content: `
                        <h4>What is Data Analysis?</h4>
                        <p>Data analysis is the process of inspecting, cleaning, transforming and interpreting data to discover useful information.</p>

                        <h4>Objectives of Data Analysis</h4>
                        <ul>
                            <li>Discover patterns and trends.</li>
                            <li>Identify problems and opportunities.</li>
                            <li>Support better decisions.</li>
                            <li>Understand research and business questions.</li>
                        </ul>

                        <h4>Types of Data Analysis</h4>
                        <ul>
                            <li>Descriptive: What happened?</li>
                            <li>Diagnostic: Why did it happen?</li>
                            <li>Predictive: What might happen?</li>
                            <li>Prescriptive: What action should be taken?</li>
                        </ul>
                    `
                },
                {
                    title: "Data Collection and Data Types",
                    content: `
                        <h4>What is Data Collection?</h4>
                        <p>Data collection is the process of gathering information from different sources for analysis.</p>

                        <h4>Sources of Data</h4>
                        <ul>
                            <li>Surveys and questionnaires.</li>
                            <li>Interviews and observations.</li>
                            <li>Databases and spreadsheets.</li>
                            <li>Websites and APIs.</li>
                            <li>Sensors and experiments.</li>
                        </ul>

                        <h4>Types of Data</h4>
                        <ul>
                            <li>Structured Data: Organized in rows and columns.</li>
                            <li>Unstructured Data: Images, videos, audio and text without a fixed tabular structure.</li>
                            <li>Semi-Structured Data: Data with some organization, such as JSON and XML.</li>
                        </ul>

                        <h4>Numerical and Categorical Data</h4>
                        <ul>
                            <li>Numerical Data: Values expressed as numbers.</li>
                            <li>Categorical Data: Values representing groups or categories.</li>
                        </ul>
                    `
                },
                {
                    title: "Data Cleaning and Preprocessing",
                    content: `
                        <h4>What is Data Cleaning?</h4>
                        <p>Data cleaning is the process of identifying and correcting inaccurate, incomplete, duplicate or inconsistent data.</p>

                        <h4>Common Data Problems</h4>
                        <ul>
                            <li>Missing values.</li>
                            <li>Duplicate records.</li>
                            <li>Incorrect data types.</li>
                            <li>Inconsistent formatting.</li>
                            <li>Outliers and invalid values.</li>
                        </ul>

                        <h4>Data Preprocessing Steps</h4>
                        <ol>
                            <li>Inspect the dataset.</li>
                            <li>Handle missing values.</li>
                            <li>Remove duplicate records.</li>
                            <li>Correct inconsistent values.</li>
                            <li>Convert data types when necessary.</li>
                            <li>Prepare data for analysis.</li>
                        </ol>

                        <h4>Importance</h4>
                        <p>Clean data improves the reliability of analysis and helps produce more accurate results.</p>
                    `
                },
                {
                    title: "Exploratory Data Analysis (EDA)",
                    content: `
                        <h4>What is EDA?</h4>
                        <p>Exploratory Data Analysis is the process of examining and visualizing a dataset to understand its main characteristics.</p>

                        <h4>Objectives of EDA</h4>
                        <ul>
                            <li>Understand dataset structure.</li>
                            <li>Find patterns and relationships.</li>
                            <li>Identify missing values and outliers.</li>
                            <li>Discover trends and unusual observations.</li>
                        </ul>

                        <h4>Common EDA Techniques</h4>
                        <ul>
                            <li>Summary Statistics.</li>
                            <li>Histograms.</li>
                            <li>Box Plots.</li>
                            <li>Scatter Plots.</li>
                            <li>Correlation Analysis.</li>
                        </ul>

                        <h4>Example</h4>
                        <p>A student performance dataset can be explored to understand average marks, highest scores and relationships between study hours and exam results.</p>
                    `
                }
            ]
        },
                machineLearning: {
            title: "Machine Learning",
            description: "Learn machine learning fundamentals, algorithms and model evaluation.",
            topics: [
                {
                    title: "Introduction to Machine Learning",
                    content: `
                        <h4>What is Machine Learning?</h4>
                        <p>Machine Learning is a branch of Artificial Intelligence that enables computers to learn patterns from data and make predictions or decisions.</p>

                        <h4>How Machine Learning Works</h4>
                        <ol>
                            <li>Collect relevant data.</li>
                            <li>Prepare and clean the data.</li>
                            <li>Select a suitable algorithm.</li>
                            <li>Train the model using data.</li>
                            <li>Evaluate model performance.</li>
                            <li>Use the model for predictions.</li>
                        </ol>

                        <h4>Applications</h4>
                        <ul>
                            <li>Email spam detection.</li>
                            <li>Product recommendations.</li>
                            <li>Fraud detection.</li>
                            <li>Image recognition.</li>
                            <li>Weather forecasting.</li>
                        </ul>
                    `
                },
                {
                    title: "Types of Machine Learning",
                    content: `
                        <h4>1. Supervised Learning</h4>
                        <p>Supervised learning uses labeled data where the correct output is already known during training.</p>
                        <p><strong>Examples:</strong> House price prediction and email spam classification.</p>

                        <h4>2. Unsupervised Learning</h4>
                        <p>Unsupervised learning uses unlabeled data to discover hidden patterns and groups.</p>
                        <p><strong>Examples:</strong> Customer segmentation and grouping similar documents.</p>

                        <h4>3. Reinforcement Learning</h4>
                        <p>Reinforcement learning involves an agent learning through interaction with an environment using rewards and penalties.</p>
                        <p><strong>Examples:</strong> Game-playing systems and robot navigation.</p>
                    `
                },
                {
                    title: "Common Machine Learning Algorithms",
                    content: `
                        <h4>What is an Algorithm?</h4>
                        <p>An algorithm is a method used by a machine learning system to learn patterns from data.</p>

                        <h4>Common Algorithms</h4>
                        <ul>
                            <li>Linear Regression: Predicts numerical values.</li>
                            <li>Logistic Regression: Commonly used for classification.</li>
                            <li>Decision Tree: Makes decisions using a tree-like structure.</li>
                            <li>Random Forest: Combines multiple decision trees.</li>
                            <li>K-Nearest Neighbors (KNN): Predicts using nearby data points.</li>
                            <li>K-Means Clustering: Groups similar data points into clusters.</li>
                        </ul>

                        <h4>Choosing an Algorithm</h4>
                        <p>Selection depends on the problem, dataset, required accuracy and available computational resources.</p>
                    `
                },
                {
                    title: "Model Training and Evaluation",
                    content: `
                        <h4>What is Model Training?</h4>
                        <p>Model training is the process in which an algorithm learns patterns from a training dataset.</p>

                        <h4>Dataset Splitting</h4>
                        <ul>
                            <li>Training Set: Used to train the model.</li>
                            <li>Validation Set: Used to tune model settings.</li>
                            <li>Testing Set: Used to evaluate performance on unseen data.</li>
                        </ul>

                        <h4>Common Evaluation Metrics</h4>
                        <ul>
                            <li>Accuracy: Proportion of correct predictions.</li>
                            <li>Precision: Proportion of predicted positive cases that are actually positive.</li>
                            <li>Recall: Proportion of actual positive cases correctly identified.</li>
                            <li>F1-Score: Harmonic mean of precision and recall.</li>
                            <li>Mean Squared Error (MSE): Average squared prediction error for regression.</li>
                        </ul>

                        <h4>Overfitting and Underfitting</h4>
                        <ul>
                            <li>Overfitting: Model learns training data too closely and performs poorly on new data.</li>
                            <li>Underfitting: Model fails to learn important patterns from the data.</li>
                        </ul>
                    `
                }
            ]
        },
              
pythonDS: {
    title: "Python for Data Science",
    description: "Learn Python fundamentals and essential libraries used in data science.",
    topics: [
        {
            title: "Introduction to Python for Data Science",
            content: `
                <h4>What is Python?</h4>
                <p>Python is a high-level, general-purpose programming language known for its simple syntax and wide range of applications.</p>

                <h4>Why Python is Used in Data Science</h4>
                <ul>
                    <li>Easy to read and write.</li>
                    <li>Large collection of libraries.</li>
                    <li>Useful for data analysis and visualization.</li>
                    <li>Supports machine learning and automation.</li>
                </ul>

                <h4>Basic Python Example</h4>
                <pre><code>name = "Ali"
age = 20

print(name)
print(age)</code></pre>

                <h4>Common Data Science Libraries</h4>
                <ul>
                    <li>NumPy: Numerical calculations.</li>
                    <li>Pandas: Data manipulation and analysis.</li>
                    <li>Matplotlib: Data visualization.</li>
                    <li>Scikit-learn: Machine learning.</li>
                </ul>
            `
        },
        {
            title: "NumPy for Numerical Computing",
            content: `
                <h4>What is NumPy?</h4>
                <p>NumPy is a Python library used for numerical computing and working with multidimensional arrays.</p>

                <h4>Main Features</h4>
                <ul>
                    <li>Fast array operations.</li>
                    <li>Mathematical functions.</li>
                    <li>Multidimensional arrays.</li>
                    <li>Statistical calculations.</li>
                </ul>

                <h4>Example</h4>
                <pre><code>import numpy as np

numbers = np.array([10, 20, 30, 40])

print(numbers)
print(np.mean(numbers))
print(np.max(numbers))
print(np.min(numbers))</code></pre>

                <h4>Common NumPy Functions</h4>
                <ul>
                    <li>np.array(): Creates an array.</li>
                    <li>np.mean(): Calculates the average.</li>
                    <li>np.sum(): Calculates the total.</li>
                    <li>np.max(): Finds the maximum value.</li>
                    <li>np.min(): Finds the minimum value.</li>
                </ul>
            `
        },
        {
            title: "Pandas for Data Analysis",
            content: `
                <h4>What is Pandas?</h4>
                <p>Pandas is a Python library used for data manipulation, cleaning and analysis.</p>

                <h4>Main Data Structures</h4>
                <ul>
                    <li>Series: A one-dimensional labeled data structure.</li>
                    <li>DataFrame: A two-dimensional table with rows and columns.</li>
                </ul>

                <h4>Example</h4>
                <pre><code>import pandas as pd

data = {
    "Name": ["Ali", "Sara", "Ahmed"],
    "Marks": [85, 90, 78]
}

df = pd.DataFrame(data)

print(df)
print(df.head())
print(df.describe())</code></pre>

                <h4>Common Pandas Functions</h4>
                <ul>
                    <li>read_csv(): Reads a CSV file.</li>
                    <li>head(): Displays the first rows.</li>
                    <li>info(): Shows dataset information.</li>
                    <li>describe(): Generates summary statistics.</li>
                    <li>dropna(): Removes missing values.</li>
                    <li>fillna(): Fills missing values.</li>
                </ul>
            `
        },
        {
            title: "Data Visualization with Matplotlib",
            content: `
                <h4>What is Data Visualization?</h4>
                <p>Data visualization is the graphical representation of information using charts, graphs and plots.</p>

                <h4>What is Matplotlib?</h4>
                <p>Matplotlib is a Python library used to create charts and visualizations.</p>

                <h4>Common Types of Charts</h4>
                <ul>
                    <li>Line Chart: Shows trends over time.</li>
                    <li>Bar Chart: Compares categories.</li>
                    <li>Histogram: Displays the distribution of numerical data.</li>
                    <li>Scatter Plot: Shows relationships between two numerical variables.</li>
                    <li>Pie Chart: Shows proportions of a whole.</li>
                </ul>

                <h4>Example</h4>
                <pre><code>import matplotlib.pyplot as plt

subjects = ["Math", "English", "Science"]
marks = [85, 75, 90]

plt.bar(subjects, marks)
plt.title("Student Marks")
plt.xlabel("Subjects")
plt.ylabel("Marks")
plt.show()</code></pre>

                <h4>Importance</h4>
                <p>Visualization makes complex data easier to understand and helps communicate findings clearly.</p>
            `
        }
    ]
},

dbConcepts: {
    title: "Database Concepts",
    description: "Understand databases, DBMS, data models and fundamental database concepts.",
    topics: [
        {
            title: "Introduction to Database",
            content: `
                <h4>What is a Database?</h4>
                <p>A database is an organized collection of related data that can be stored, accessed, managed and updated easily.</p>

                <h4>Examples of Databases</h4>
                <ul>
                    <li>Student records in a university.</li>
                    <li>Customer information in a bank.</li>
                    <li>Products and orders in an online store.</li>
                    <li>Employee records in an organization.</li>
                </ul>

                <h4>Characteristics of a Database</h4>
                <ul>
                    <li>Organized storage of data.</li>
                    <li>Easy data retrieval.</li>
                    <li>Data sharing among users.</li>
                    <li>Reduced data duplication.</li>
                    <li>Improved data security.</li>
                </ul>

                <h4>Database Example</h4>
                <pre><code>Student_ID | Name  | Age
-----------|-------|----
1          | Ali   | 20
2          | Sara  | 21
3          | Ahmed | 19</code></pre>
            `
        },
        {
            title: "What is DBMS?",
            content: `
                <h4>Definition of DBMS</h4>
                <p>A Database Management System (DBMS) is software that allows users to create, store, manage, retrieve and update data in a database.</p>

                <h4>Functions of DBMS</h4>
                <ul>
                    <li>Data storage and retrieval.</li>
                    <li>Data insertion, updating and deletion.</li>
                    <li>Database security and access control.</li>
                    <li>Backup and recovery.</li>
                    <li>Data integrity management.</li>
                    <li>Transaction management.</li>
                </ul>

                <h4>Examples of DBMS</h4>
                <ul>
                    <li>MySQL</li>
                    <li>PostgreSQL</li>
                    <li>Oracle Database</li>
                    <li>Microsoft SQL Server</li>
                    <li>SQLite</li>
                </ul>

                <h4>Advantages of DBMS</h4>
                <ul>
                    <li>Reduces data redundancy.</li>
                    <li>Improves data consistency.</li>
                    <li>Provides better data security.</li>
                    <li>Allows multiple users to access data.</li>
                </ul>
            `
        },
        {
            title: "Types of Databases",
            content: `
                <h4>1. Relational Database</h4>
                <p>Stores data in tables consisting of rows and columns. Tables can be connected through relationships.</p>
                <p>Examples: MySQL, PostgreSQL and Oracle.</p>

                <h4>2. Hierarchical Database</h4>
                <p>Organizes data in a tree-like structure where each child record generally has one parent.</p>

                <h4>3. Network Database</h4>
                <p>Organizes data through interconnected records and supports multiple relationships.</p>

                <h4>4. NoSQL Database</h4>
                <p>Stores data using flexible structures such as documents, key-value pairs and graphs.</p>
                <p>Example: MongoDB.</p>

                <h4>Database Comparison</h4>
                <ul>
                    <li>Relational: Tables and relationships.</li>
                    <li>Hierarchical: Tree structure.</li>
                    <li>Network: Connected records.</li>
                    <li>NoSQL: Flexible data structures.</li>
                </ul>
            `
        },
        {
            title: "Database Models and Three-Schema Architecture",
            content: `
                <h4>What is a Data Model?</h4>
                <p>A data model describes how data is organized, stored and related within a database.</p>

                <h4>Common Data Models</h4>
                <ul>
                    <li>Relational Model: Organizes data into tables.</li>
                    <li>Hierarchical Model: Organizes data in a tree structure.</li>
                    <li>Network Model: Represents data through interconnected records.</li>
                    <li>Entity-Relationship Model: Represents entities, attributes and relationships.</li>
                </ul>

                <h4>Three-Schema Architecture</h4>
                <p>The three-schema architecture separates a database into three levels.</p>
                <ul>
                    <li>External Level: Describes how individual users view the data.</li>
                    <li>Conceptual Level: Describes the overall logical structure of the database.</li>
                    <li>Internal Level: Describes how data is physically stored.</li>
                </ul>

                <h4>Data Independence</h4>
                <p>Data independence means changing one level of database architecture without requiring major changes to the next higher level.</p>
                <ul>
                    <li>Physical Data Independence: Changes in physical storage do not affect the conceptual schema.</li>
                    <li>Logical Data Independence: Changes in the conceptual schema do not significantly affect external views.</li>
                </ul>
            `
        }
    ]
},

sqlQueries: {
    title: "SQL Queries",
    description: "Learn SQL commands, database operations and practical SQL queries.",
    topics: [
        {
            title: "Introduction to SQL",
            content: `
                <h4>What is SQL?</h4>
                <p>SQL stands for Structured Query Language. It is used to communicate with relational databases to store, retrieve and manage data.</p>

                <h4>Uses of SQL</h4>
                <ul>
                    <li>Creating database tables.</li>
                    <li>Retrieving information from tables.</li>
                    <li>Inserting new records.</li>
                    <li>Updating existing records.</li>
                    <li>Deleting records.</li>
                </ul>

                <h4>Basic SQL Example</h4>
                <pre><code>SELECT * FROM Students;</code></pre>
                <p>This query retrieves all columns and records from the Students table.</p>

                <h4>Types of SQL Commands</h4>
                <ul>
                    <li>DDL: Data Definition Language.</li>
                    <li>DML: Data Manipulation Language.</li>
                    <li>DQL: Data Query Language.</li>
                    <li>DCL: Data Control Language.</li>
                    <li>TCL: Transaction Control Language.</li>
                </ul>
            `
        },
        {
            title: "DDL Commands",
            content: `
                <h4>What is DDL?</h4>
                <p>DDL stands for Data Definition Language. It is used to define and modify database structures such as tables.</p>

                <h4>1. CREATE Command</h4>
                <p>Creates a new database table.</p>
                <pre><code>CREATE TABLE Students (
    Student_ID INT,
    Name VARCHAR(50),
    Age INT
);</code></pre>

                <h4>2. ALTER Command</h4>
                <p>Modifies the structure of an existing table.</p>
                <pre><code>ALTER TABLE Students
ADD Email VARCHAR(100);</code></pre>

                <h4>3. DROP Command</h4>
                <p>Deletes a table and its structure.</p>
                <pre><code>DROP TABLE Students;</code></pre>

                <h4>4. TRUNCATE Command</h4>
                <p>Removes all records from a table while keeping its structure.</p>
                <pre><code>TRUNCATE TABLE Students;</code></pre>
            `
        },
        {
            title: "DML and DQL Commands",
            content: `
                <h4>What is DML?</h4>
                <p>DML stands for Data Manipulation Language. It is used to insert, update and delete records in database tables.</p>

                <h4>1. INSERT Command</h4>
                <p>Adds a new record to a table.</p>
                <pre><code>INSERT INTO Students
(Student_ID, Name, Age)
VALUES (1, 'Ali', 20);</code></pre>

                <h4>2. UPDATE Command</h4>
                <p>Changes existing records in a table.</p>
                <pre><code>UPDATE Students
SET Age = 21
WHERE Student_ID = 1;</code></pre>

                <h4>3. DELETE Command</h4>
                <p>Removes selected records from a table.</p>
                <pre><code>DELETE FROM Students
WHERE Student_ID = 1;</code></pre>

                <h4>What is DQL?</h4>
                <p>DQL stands for Data Query Language. It is used to retrieve data from database tables.</p>

                <h4>4. SELECT Command</h4>
                <pre><code>SELECT * FROM Students;

SELECT Name, Age
FROM Students;</code></pre>
            `
        },
        {
            title: "SQL Clauses and Operators",
            content: `
                <h4>1. WHERE Clause</h4>
                <p>Filters records according to a specified condition.</p>
                <pre><code>SELECT * FROM Students
WHERE Age > 18;</code></pre>

                <h4>2. ORDER BY Clause</h4>
                <p>Sorts records in ascending or descending order.</p>
                <pre><code>SELECT * FROM Students
ORDER BY Name ASC;</code></pre>

                <h4>3. GROUP BY Clause</h4>
                <p>Groups records that have the same values in selected columns.</p>
                <pre><code>SELECT Age, COUNT(*)
FROM Students
GROUP BY Age;</code></pre>

                <h4>4. HAVING Clause</h4>
                <p>Filters grouped records according to a condition.</p>
                <pre><code>SELECT Age, COUNT(*)
FROM Students
GROUP BY Age
HAVING COUNT(*) > 1;</code></pre>

                <h4>5. Common SQL Operators</h4>
                <ul>
                    <li>= Equal to</li>
                    <li>&gt; Greater than</li>
                    <li>&lt; Less than</li>
                    <li>&gt;= Greater than or equal to</li>
                    <li>&lt;= Less than or equal to</li>
                    <li>AND: Both conditions must be true.</li>
                    <li>OR: At least one condition must be true.</li>
                    <li>LIKE: Searches for a matching pattern.</li>
                    <li>IN: Matches values in a specified list.</li>
                </ul>

                <h4>Example Using LIKE</h4>
                <pre><code>SELECT * FROM Students
WHERE Name LIKE 'A%';</code></pre>
            `
        }
    ]
},

erDiagrams: {
    title: "ER Diagrams",
    description: "Understand entities, attributes, relationships and database design using ER diagrams.",
    topics: [
        {
            title: "Introduction to ER Model",
            content: `
                <h4>What is an ER Model?</h4>
                <p>An Entity-Relationship (ER) Model is a conceptual database design model used to represent entities, their attributes and relationships.</p>

                <h4>What is an ER Diagram?</h4>
                <p>An ER Diagram is a visual representation of the structure of a database. It helps designers understand how data is organized and connected.</p>

                <h4>Main Components</h4>
                <ul>
                    <li>Entity: A real-world object, such as Student or Teacher.</li>
                    <li>Attribute: A property of an entity, such as Name or Age.</li>
                    <li>Relationship: An association between two or more entities.</li>
                </ul>

                <h4>Example</h4>
                <p>A university database may contain Student and Course entities. Students enroll in courses through an Enrolls relationship.</p>

                <h4>Importance of ER Diagrams</h4>
                <ul>
                    <li>Helps plan database structure.</li>
                    <li>Makes relationships easier to understand.</li>
                    <li>Reduces design errors.</li>
                    <li>Provides a blueprint for database implementation.</li>
                </ul>
            `
        },
        {
            title: "Entities and Attributes",
            content: `
                <h4>What is an Entity?</h4>
                <p>An entity is a distinguishable real-world object about which data is stored.</p>

                <h4>Types of Entities</h4>
                <ul>
                    <li>Strong Entity: Has its own primary key and exists independently.</li>
                    <li>Weak Entity: Depends on another entity for identification.</li>
                </ul>

                <h4>What is an Attribute?</h4>
                <p>An attribute describes a property or characteristic of an entity.</p>

                <h4>Types of Attributes</h4>
                <ul>
                    <li>Simple Attribute: Cannot be divided further, such as Age.</li>
                    <li>Composite Attribute: Can be divided into smaller parts, such as Address.</li>
                    <li>Single-valued Attribute: Contains one value, such as Date of Birth.</li>
                    <li>Multi-valued Attribute: Can contain multiple values, such as Phone Numbers.</li>
                    <li>Derived Attribute: Calculated from another attribute, such as Age from Date of Birth.</li>
                    <li>Key Attribute: Uniquely identifies an entity.</li>
                </ul>

                <h4>Example: Student Entity</h4>
                <pre><code>Student
----------------
Student_ID
Name
Age
Email
Phone_Number</code></pre>
            `
        },
        {
            title: "Relationships and Cardinality",
            content: `
                <h4>What is a Relationship?</h4>
                <p>A relationship represents an association between entities in a database.</p>

                <h4>Types of Relationships</h4>
                <ul>
                    <li>One-to-One (1:1): One record is related to one record.</li>
                    <li>One-to-Many (1:M): One record is related to many records.</li>
                    <li>Many-to-One (M:1): Many records are related to one record.</li>
                    <li>Many-to-Many (M:N): Many records are related to many records.</li>
                </ul>

                <h4>Examples</h4>
                <ul>
                    <li>One-to-One: One person has one passport.</li>
                    <li>One-to-Many: One department has many employees.</li>
                    <li>Many-to-Many: Many students enroll in many courses.</li>
                </ul>

                <h4>Participation Constraints</h4>
                <ul>
                    <li>Total Participation: Every entity instance must participate in the relationship.</li>
                    <li>Partial Participation: Participation is optional for some entity instances.</li>
                </ul>

                <h4>Why Cardinality Matters</h4>
                <p>Cardinality defines how many instances of one entity can be associated with instances of another entity.</p>
            `
        },
        {
            title: "ER Diagram Symbols and Conversion",
            content: `
                <h4>Common ER Diagram Symbols</h4>
                <ul>
                    <li>Rectangle: Represents an entity.</li>
                    <li>Oval: Represents an attribute.</li>
                    <li>Diamond: Represents a relationship.</li>
                    <li>Underlined Attribute: Represents a key attribute.</li>
                    <li>Double Rectangle: Represents a weak entity.</li>
                    <li>Double Oval: Represents a multi-valued attribute.</li>
                </ul>

                <h4>Example: University Database</h4>
                <pre><code>STUDENT
- Student_ID (Primary Key)
- Name
- Email

COURSE
- Course_ID (Primary Key)
- Course_Name

ENROLLMENT
- Student_ID (Foreign Key)
- Course_ID (Foreign Key)
- Enrollment_Date</code></pre>

                <h4>Converting ER Model into Tables</h4>
                <ul>
                    <li>Convert each strong entity into a table.</li>
                    <li>Convert attributes into table columns.</li>
                    <li>Choose a primary key for each table.</li>
                    <li>Represent one-to-many relationships using a foreign key on the many side.</li>
                    <li>Represent many-to-many relationships using a separate junction table.</li>
                </ul>

                <h4>Importance</h4>
                <p>ER diagrams provide a clear database blueprint before creating actual tables and relationships.</p>
            `
        }
    ]
},

normalization: {
    title: "Database Normalization",
    description: "Learn database normalization, functional dependencies and normal forms.",
    topics: [
        {
            title: "Introduction to Normalization",
            content: `
                <h4>What is Normalization?</h4>
                <p>Normalization is the process of organizing data in database tables to reduce data redundancy and improve data integrity.</p>

                <h4>Objectives of Normalization</h4>
                <ul>
                    <li>Reduce duplicate data.</li>
                    <li>Prevent data anomalies.</li>
                    <li>Improve data consistency.</li>
                    <li>Organize database tables efficiently.</li>
                </ul>

                <h4>Database Anomalies</h4>
                <ul>
                    <li>Insertion Anomaly: Difficulty inserting data without unrelated information.</li>
                    <li>Update Anomaly: The same information must be updated in multiple places.</li>
                    <li>Deletion Anomaly: Deleting one record may accidentally remove other useful information.</li>
                </ul>

                <h4>Example of Redundancy</h4>
                <pre><code>Student_ID | Student_Name | Course
-----------|--------------|--------
1          | Ali          | Database
1          | Ali          | Python
2          | Sara         | Database</code></pre>
                <p>Ali's name is repeated. Normalization helps organize such data into related tables.</p>
            `
        },
        {
            title: "Functional Dependencies and Keys",
            content: `
                <h4>What is Functional Dependency?</h4>
                <p>A functional dependency describes a relationship between attributes in a table. If attribute A determines attribute B, it is written as A → B.</p>

                <h4>Example</h4>
                <pre><code>Student_ID → Student_Name</code></pre>
                <p>This means each Student_ID determines one Student_Name, assuming Student_ID is unique.</p>

                <h4>Types of Keys</h4>
                <ul>
                    <li>Super Key: Any attribute set that uniquely identifies a record.</li>
                    <li>Candidate Key: A minimal super key.</li>
                    <li>Primary Key: The candidate key selected to identify records.</li>
                    <li>Foreign Key: An attribute that references a key in another table.</li>
                    <li>Composite Key: A key consisting of two or more attributes.</li>
                </ul>

                <h4>Why Functional Dependencies Matter</h4>
                <p>Functional dependencies help identify suitable keys and determine whether a table satisfies different normal forms.</p>
            `
        },
        {
            title: "First, Second and Third Normal Forms",
            content: `
                <h4>First Normal Form (1NF)</h4>
                <p>A table is in 1NF when each cell contains a single atomic value and there are no repeating groups.</p>

                <h4>1NF Example</h4>
                <p>Instead of storing multiple phone numbers in one cell, store each phone number as a separate value in an appropriately designed table.</p>

                <h4>Second Normal Form (2NF)</h4>
                <p>A table is in 2NF when it is in 1NF and every non-key attribute is fully dependent on the whole candidate key, not just part of a composite candidate key.</p>

                <h4>Third Normal Form (3NF)</h4>
                <p>A table is in 3NF when it is in 2NF and has no transitive dependency of non-key attributes on candidate keys.</p>

                <h4>Simple Example</h4>
                <pre><code>Student_ID | Student_Name
-----------|-------------
1          | Ali
2          | Sara

Course_ID | Course_Name
----------|------------
101       | Database
102       | Python</code></pre>

                <p>Separating student and course information can reduce unnecessary repetition.</p>
            `
        },
        {
            title: "BCNF and Higher Normal Forms",
            content: `
                <h4>Boyce-Codd Normal Form (BCNF)</h4>
                <p>BCNF is a stronger version of 3NF. A relation is in BCNF if every determinant of a non-trivial functional dependency is a super key.</p>

                <h4>Fourth Normal Form (4NF)</h4>
                <p>A table is in 4NF when it is in BCNF and has no non-trivial multivalued dependencies unless their determinants are super keys.</p>

                <h4>Fifth Normal Form (5NF)</h4>
                <p>A table is in 5NF when every non-trivial join dependency is implied by its candidate keys. It helps prevent redundancy caused by complex join dependencies.</p>

                <h4>Summary of Normal Forms</h4>
                <ul>
                    <li>1NF: Atomic values and no repeating groups.</li>
                    <li>2NF: No partial dependency of non-key attributes on a candidate key.</li>
                    <li>3NF: No transitive dependency of non-key attributes on candidate keys.</li>
                    <li>BCNF: Every determinant is a super key.</li>
                    <li>4NF: No problematic multivalued dependencies.</li>
                    <li>5NF: No problematic join dependencies.</li>
                </ul>

                <h4>Importance</h4>
                <p>Higher normal forms help create well-structured databases and reduce complex forms of data redundancy.</p>
            `
        }
   
    ]
},

htmlFundamentals: {
    title: "HTML Fundamentals",
    description: "Learn HTML structure, elements, forms and semantic markup.",
    topics: [
        {
            title: "Introduction to HTML",
            content: `
                <h4>What is HTML?</h4>
                <p>HTML stands for HyperText Markup Language. It is the standard markup language used to create the structure of web pages.</p>

                <h4>Basic HTML Document</h4>
                <pre><code>&lt;!DOCTYPE html&gt;
&lt;html lang="en"&gt;
&lt;head&gt;
    &lt;title&gt;My First Website&lt;/title&gt;
&lt;/head&gt;
&lt;body&gt;
    &lt;h1&gt;Hello World&lt;/h1&gt;
    &lt;p&gt;Welcome to my website.&lt;/p&gt;
&lt;/body&gt;
&lt;/html&gt;</code></pre>

                <h4>HTML Document Structure</h4>
                <ul>
                    <li>DOCTYPE: Declares the HTML document type.</li>
                    <li>html: Root element of the page.</li>
                    <li>head: Contains page information and metadata.</li>
                    <li>title: Defines the browser tab title.</li>
                    <li>body: Contains visible page content.</li>
                </ul>
            `
        },
        {
            title: "HTML Elements and Tags",
            content: `
                <h4>What are HTML Tags?</h4>
                <p>HTML tags are keywords enclosed in angle brackets that define elements on a web page.</p>

                <h4>Common HTML Elements</h4>
                <ul>
                    <li>Heading: &lt;h1&gt; to &lt;h6&gt;</li>
                    <li>Paragraph: &lt;p&gt;</li>
                    <li>Link: &lt;a&gt;</li>
                    <li>Image: &lt;img&gt;</li>
                    <li>List: &lt;ul&gt;, &lt;ol&gt;, &lt;li&gt;</li>
                    <li>Division: &lt;div&gt;</li>
                    <li>Span: &lt;span&gt;</li>
                </ul>

                <h4>Example</h4>
                <pre><code>&lt;h1&gt;My Website&lt;/h1&gt;
&lt;p&gt;This is a paragraph.&lt;/p&gt;
&lt;a href="https://example.com"&gt;Visit Website&lt;/a&gt;</code></pre>

                <h4>Attributes</h4>
                <p>Attributes provide additional information about HTML elements. Examples include href, src, alt, id and class.</p>
            `
        },
        {
            title: "HTML Forms and Input Elements",
            content: `
                <h4>What is an HTML Form?</h4>
                <p>An HTML form collects information from users, such as names, email addresses and passwords.</p>

                <h4>Common Form Elements</h4>
                <ul>
                    <li>form: Creates a form.</li>
                    <li>input: Accepts user input.</li>
                    <li>label: Provides a description for an input.</li>
                    <li>textarea: Accepts multiple lines of text.</li>
                    <li>select: Creates a dropdown list.</li>
                    <li>button: Creates a clickable button.</li>
                </ul>

                <h4>Example Form</h4>
                <pre><code>&lt;form&gt;
    &lt;label&gt;Name:&lt;/label&gt;
    &lt;input type="text" name="name"&gt;

    &lt;label&gt;Email:&lt;/label&gt;
    &lt;input type="email" name="email"&gt;

    &lt;button type="submit"&gt;Submit&lt;/button&gt;
&lt;/form&gt;</code></pre>

                <h4>Input Types</h4>
                <p>Common input types include text, email, password, number, date, radio, checkbox and submit.</p>
            `
        },
        {
            title: "Semantic HTML",
            content: `
                <h4>What is Semantic HTML?</h4>
                <p>Semantic HTML uses meaningful elements that describe the purpose of different parts of a web page.</p>

                <h4>Common Semantic Elements</h4>
                <ul>
                    <li>header: Introductory content or page header.</li>
                    <li>nav: Navigation links.</li>
                    <li>main: Main page content.</li>
                    <li>section: A thematic section.</li>
                    <li>article: Independent content.</li>
                    <li>aside: Related side content.</li>
                    <li>footer: Footer information.</li>
                </ul>

                <h4>Example</h4>
                <pre><code>&lt;header&gt;
    &lt;h1&gt;My Website&lt;/h1&gt;
&lt;/header&gt;

&lt;nav&gt;Home | About&lt;/nav&gt;

&lt;main&gt;
    &lt;section&gt;
        &lt;h2&gt;About Us&lt;/h2&gt;
        &lt;p&gt;Welcome to our website.&lt;/p&gt;
    &lt;/section&gt;
&lt;/main&gt;

&lt;footer&gt;Copyright 2026&lt;/footer&gt;</code></pre>

                <h4>Benefits</h4>
                <ul>
                    <li>Improves accessibility.</li>
                    <li>Makes code easier to understand.</li>
                    <li>Helps search engines understand page structure.</li>
                </ul>
            `
        }
    ]
},

cssStyling: {
    title: "CSS Styling",
    description: "Learn CSS selectors, properties, layouts and visual styling.",
    topics: [
        {
            title: "Introduction to CSS",
            content: `
                <h4>What is CSS?</h4>
                <p>CSS stands for Cascading Style Sheets. It is used to control the appearance and layout of HTML web pages.</p>

                <h4>CSS Syntax</h4>
                <pre><code>selector {
    property: value;
}</code></pre>

                <h4>Example</h4>
                <pre><code>h1 {
    color: blue;
    font-size: 30px;
}</code></pre>

                <h4>Types of CSS</h4>
                <ul>
                    <li>Inline CSS: Written inside an HTML element.</li>
                    <li>Internal CSS: Written inside a style element.</li>
                    <li>External CSS: Written in a separate .css file.</li>
                </ul>

                <h4>Why Use CSS?</h4>
                <p>CSS improves design, readability, consistency and user experience.</p>
            `
        },
        {
            title: "CSS Selectors and Properties",
            content: `
                <h4>What are CSS Selectors?</h4>
                <p>Selectors identify the HTML elements that CSS rules will style.</p>

                <h4>Common Selectors</h4>
                <ul>
                    <li>Element Selector: p</li>
                    <li>Class Selector: .box</li>
                    <li>ID Selector: #header</li>
                    <li>Universal Selector: *</li>
                    <li>Grouping Selector: h1, p</li>
                </ul>

                <h4>Example</h4>
                <pre><code>p {
    color: gray;
}

.box {
    background-color: lightblue;
}

#header {
    font-size: 32px;
}</code></pre>

                <h4>Common CSS Properties</h4>
                <ul>
                    <li>color: Text color.</li>
                    <li>background-color: Background color.</li>
                    <li>font-size: Text size.</li>
                    <li>margin: Outer spacing.</li>
                    <li>padding: Inner spacing.</li>
                    <li>border: Element border.</li>
                </ul>
            `
        },
        {
            title: "CSS Box Model and Layout",
            content: `
                <h4>What is the CSS Box Model?</h4>
                <p>The CSS Box Model describes how space is arranged around every HTML element.</p>

                <h4>Four Parts of the Box Model</h4>
                <ul>
                    <li>Content: Actual text or image.</li>
                    <li>Padding: Space around the content.</li>
                    <li>Border: Line surrounding padding and content.</li>
                    <li>Margin: Space outside the border.</li>
                </ul>

                <h4>Example</h4>
                <pre><code>.card {
    width: 300px;
    padding: 20px;
    border: 2px solid black;
    margin: 15px;
}</code></pre>

                <h4>CSS Layout Techniques</h4>
                <ul>
                    <li>Block and Inline Layout.</li>
                    <li>Flexbox: One-dimensional layout.</li>
                    <li>CSS Grid: Two-dimensional layout.</li>
                    <li>Positioning: Controls element placement.</li>
                </ul>
            `
        },
        {
            title: "Colors, Fonts and Styling",
            content: `
                <h4>CSS Colors</h4>
                <p>CSS supports named colors, HEX, RGB, RGBA and HSL color formats.</p>

                <h4>Color Examples</h4>
                <pre><code>h1 {
    color: red;
}

body {
    background-color: #f0f0f0;
}

p {
    color: rgb(50, 50, 50);
}</code></pre>

                <h4>Font Properties</h4>
                <ul>
                    <li>font-family: Sets the font type.</li>
                    <li>font-size: Sets text size.</li>
                    <li>font-weight: Controls text thickness.</li>
                    <li>font-style: Sets normal or italic style.</li>
                    <li>line-height: Controls line spacing.</li>
                </ul>

                <h4>Styling Example</h4>
                <pre><code>.heading {
    font-family: Arial, sans-serif;
    font-size: 28px;
    font-weight: bold;
    text-align: center;
}</code></pre>
            `
        }
    ]
},

jsBasics: {
    title: "JavaScript Basics",
    description: "Learn JavaScript variables, conditions, loops, functions and DOM.",
    topics: [
        {
            title: "Introduction to JavaScript",
            content: `
                <h4>What is JavaScript?</h4>
                <p>JavaScript is a programming language used to make web pages interactive and dynamic.</p>

                <h4>What Can JavaScript Do?</h4>
                <ul>
                    <li>Respond to button clicks.</li>
                    <li>Validate form input.</li>
                    <li>Update HTML content.</li>
                    <li>Change CSS styles.</li>
                    <li>Display dynamic information.</li>
                </ul>

                <h4>Adding JavaScript to HTML</h4>
                <pre><code>&lt;script&gt;
    alert("Hello World!");
&lt;/script&gt;</code></pre>

                <h4>External JavaScript</h4>
                <pre><code>&lt;script src="script.js"&gt;&lt;/script&gt;</code></pre>
            `
        },
        {
            title: "Variables and Data Types",
            content: `
                <h4>What are Variables?</h4>
                <p>Variables store data that can be used and changed in a program.</p>

                <h4>Variable Declarations</h4>
                <ul>
                    <li>let: Declares a variable that can be reassigned.</li>
                    <li>const: Declares a variable that cannot be reassigned.</li>
                    <li>var: Older way to declare variables.</li>
                </ul>

                <h4>Example</h4>
                <pre><code>let studentName = "Ali";
const age = 20;
let marks = 85;</code></pre>

                <h4>Common Data Types</h4>
                <ul>
                    <li>String: Text data.</li>
                    <li>Number: Numeric values.</li>
                    <li>Boolean: true or false.</li>
                    <li>Undefined: A variable without an assigned value.</li>
                    <li>Null: An intentional absence of value.</li>
                    <li>Object: A collection of related data.</li>
                </ul>
            `
        },
        {
            title: "Conditions, Loops and Functions",
            content: `
                <h4>Conditional Statements</h4>
                <p>Conditions allow a program to make decisions based on whether an expression is true or false.</p>

                <h4>Example: if and else</h4>
                <pre><code>let marks = 75;

if (marks >= 50) {
    console.log("Pass");
} else {
    console.log("Fail");
}</code></pre>

                <h4>Loops</h4>
                <p>Loops repeat a block of code. Common loops include for, while and do...while.</p>

                <h4>For Loop Example</h4>
                <pre><code>for (let i = 1; i <= 5; i++) {
    console.log(i);
}</code></pre>

                <h4>Functions</h4>
                <p>Functions are reusable blocks of code that perform specific tasks.</p>

                <h4>Function Example</h4>
                <pre><code>function greet(name) {
    return "Hello " + name;
}

console.log(greet("Ali"));</code></pre>
            `
        },
        {
            title: "DOM and JavaScript Events",
            content: `
                <h4>What is the DOM?</h4>
                <p>DOM stands for Document Object Model. It represents an HTML document as a tree of objects that JavaScript can access and modify.</p>

                <h4>Selecting HTML Elements</h4>
                <pre><code>document.getElementById("title");
document.querySelector(".box");</code></pre>

                <h4>Changing Content</h4>
                <pre><code>document.getElementById("title").textContent = "Welcome";</code></pre>

                <h4>What are Events?</h4>
                <p>Events are actions or occurrences such as clicks, typing and form submission.</p>

                <h4>Click Event Example</h4>
                <pre><code>document.getElementById("myButton")
    .addEventListener("click", function() {
        alert("Button clicked!");
    });</code></pre>
            `
        }
    ]
},

responsiveDesign: {
    title: "Responsive Web Design",
    description: "Learn how to create websites that work on mobiles, tablets and desktops.",
    topics: [
        {
            title: "Introduction to Responsive Design",
            content: `
                <h4>What is Responsive Web Design?</h4>
                <p>Responsive Web Design is an approach that makes websites adapt to different screen sizes and devices.</p>

                <h4>Why is it Important?</h4>
                <ul>
                    <li>Improves mobile user experience.</li>
                    <li>Makes websites usable on tablets and desktops.</li>
                    <li>Reduces unnecessary horizontal scrolling.</li>
                    <li>Supports different screen sizes.</li>
                </ul>

                <h4>Viewport Meta Tag</h4>
                <pre><code>&lt;meta name="viewport" content="width=device-width, initial-scale=1.0"&gt;</code></pre>

                <p>This tag helps browsers display pages at the device's actual width.</p>
            `
        },
        {
            title: "Media Queries",
            content: `
                <h4>What are Media Queries?</h4>
                <p>Media queries apply CSS rules based on device or viewport characteristics, such as screen width.</p>

                <h4>Example</h4>
                <pre><code>/* Default desktop style */
.container {
    width: 80%;
}

/* Smaller screens */
@media (max-width: 768px) {
    .container {
        width: 95%;
    }
}</code></pre>

                <h4>Common Breakpoints</h4>
                <ul>
                    <li>Mobile: Around 480px and below.</li>
                    <li>Tablet: Around 768px.</li>
                    <li>Laptop: Around 1024px.</li>
                    <li>Desktop: Larger screens.</li>
                </ul>

                <p>Breakpoints should be selected according to the design, not treated as fixed rules for every website.</p>
            `
        },
        {
            title: "Flexible Layouts and Images",
            content: `
                <h4>Flexible Layouts</h4>
                <p>Flexible layouts use relative units and modern layout systems so content can adjust to available space.</p>

                <h4>Relative Units</h4>
                <ul>
                    <li>%: Percentage of a containing dimension.</li>
                    <li>rem: Relative to the root font size.</li>
                    <li>em: Relative to the relevant font size.</li>
                    <li>vw: Relative to viewport width.</li>
                </ul>

                <h4>Responsive Image Example</h4>
                <pre><code>img {
    max-width: 100%;
    height: auto;
}</code></pre>

                <h4>Flexible Grid Example</h4>
                <pre><code>.container {
    display: grid;
    grid-template-columns:
        repeat(auto-fit, minmax(220px, 1fr));
    gap: 20px;
}</code></pre>
            `
        },
        {
            title: "Mobile-Friendly Design Best Practices",
            content: `
                <h4>Mobile-Friendly Design</h4>
                <p>A mobile-friendly website is easy to read, navigate and use on smaller screens.</p>

                <h4>Best Practices</h4>
                <ul>
                    <li>Use readable font sizes.</li>
                    <li>Make buttons large enough to tap.</li>
                    <li>Keep navigation simple.</li>
                    <li>Use responsive images.</li>
                    <li>Avoid fixed-width layouts.</li>
                    <li>Maintain sufficient spacing.</li>
                    <li>Test pages on different screen sizes.</li>
                </ul>

                <h4>Example</h4>
                <pre><code>button {
    padding: 12px 20px;
    font-size: 16px;
}

@media (max-width: 600px) {
    .navigation {
        flex-direction: column;
    }
}</code></pre>

                <h4>Testing</h4>
                <p>Use browser developer tools to preview your website at different screen widths and check its layout.</p>
            `
        }
    ]
},
};


    // GET SELECTED TOPIC FROM URL

    const selectedTopic = new URLSearchParams(window.location.search).get("topic");
    const selectedNotes = notesData[selectedTopic];


    // DISPLAY SELECTED NOTES

    if (selectedNotes) {

        noteTitle.textContent = selectedNotes.title;
        noteDescription.textContent = selectedNotes.description;

        noteContent.innerHTML = selectedNotes.topics.map(function(topic, index) {
            return `
                <div class="note-card">
                    <div class="note-icon">📖</div>
                    <div class="note-details">
                        <h3>${index + 1}. ${topic.title}</h3>
                        <div class="note-text">
                            ${topic.content}
                        </div>
                    </div>
                </div>
            `;
        }).join("");

    } else {

        noteTitle.textContent = "Study Notes";
        noteDescription.textContent = "Please select a valid study topic.";
        noteContent.innerHTML = "";
    }


   
// DYNAMIC BACK BUTTON ROUTING

let backLink = "computer-science-notes.html";
let backButtonText = "← Back to Computer Science Notes";

// Mathematics Topics
const mathematicsTopics = [
    "algebra",
    "geometry",
    "statistics",
    "calculus"
];

// English Topics
const englishTopics = [
    "grammar",
    "vocabulary",
    "writing",
    "communication"
];

// Data Science Topics
const dataScienceTopics = [
    "dsStatistics",
    "dsAnalysis",
    "machineLearning",
    "pythonDS"
];

// Database Topics
const databaseTopics = [
    "dbConcepts",
    "sqlQueries",
    "erDiagrams",
    "normalization"
];

// Web Development Topics
const webDevelopmentTopics = [
    "htmlFundamentals",
    "cssStyling",
    "jsBasics",
    "responsiveDesign"
];

// Computer Science Topics
const computerScienceTopics = [
    "programming",
    "computer",
    "dataStructures",
    "networks"
];

// Set Back Button Destination
if (mathematicsTopics.includes(selectedTopic)) {

    backLink = "mathematics-notes.html";
    backButtonText = "← Back to Mathematics Notes";

} else if (englishTopics.includes(selectedTopic)) {

    backLink = "english-notes.html";
    backButtonText = "← Back to English Notes";

} else if (dataScienceTopics.includes(selectedTopic)) {

    backLink = "data-science-notes.html";
    backButtonText = "← Back to Data Science Notes";

} else if (databaseTopics.includes(selectedTopic)) {

    backLink = "database-notes.html";
    backButtonText = "← Back to Database Notes";

} else if (webDevelopmentTopics.includes(selectedTopic)) {

    backLink = "web-development-notes.html";
    backButtonText = "← Back to Web Development Notes";

} else if (computerScienceTopics.includes(selectedTopic)) {

    backLink = "computer-science-notes.html";
    backButtonText = "← Back to Computer Science Notes";

}


    // UPDATE BOTH BACK LINKS

    const backNotesLink = document.getElementById("backNotesLink");
    const backNotesButton = document.getElementById("backNotesButton");

    if (backNotesLink) {
        backNotesLink.href = backLink;
        backNotesLink.textContent = backButtonText;
    }

    if (backNotesButton) {
        backNotesButton.href = backLink;
        backNotesButton.textContent = backButtonText;
    }

}


