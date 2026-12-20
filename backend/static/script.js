
// LOAD SAVED TASKS AND NOTES

let tasks = JSON.parse(localStorage.getItem("tasks")) || [];
let notes = JSON.parse(localStorage.getItem("notes")) || [];


// DISPLAY TASKS

function displayTasks() {

    let taskList = document.getElementById("taskList");

    taskList.innerHTML = "";

    tasks.forEach(function(task, index) {

        let li = document.createElement("li");

        let checkbox = document.createElement("input");

        checkbox.type = "checkbox";
        checkbox.checked = task.completed;
        checkbox.style.display = "inline";
        checkbox.style.width = "auto";

        checkbox.onchange = function() {
            tasks[index].completed = checkbox.checked;
            saveTasks();
            displayTasks();
        };

        let span = document.createElement("span");

        span.textContent = task.text;

        if (task.completed) {
            span.style.textDecoration = "line-through";
        }

        let deleteBtn = document.createElement("button");

        deleteBtn.textContent = "Delete";

        deleteBtn.onclick = function() {
            tasks.splice(index, 1);
            saveTasks();
            displayTasks();
        };

        li.appendChild(checkbox);
        li.appendChild(span);
        li.appendChild(deleteBtn);

        taskList.appendChild(li);

    });

}


// SAVE TASKS

function saveTasks() {
    localStorage.setItem("tasks", JSON.stringify(tasks));
}


// ADD TASK

function addTask() {

    let input = document.getElementById("taskInput");

    if (input.value.trim() === "") {
        alert("Enter a task!");
        return;
    }

    tasks.push({
        text: input.value.trim(),
        completed: false
    });

    saveTasks();
    displayTasks();

    input.value = "";

}


// DISPLAY NOTES

function displayNotes() {

    let savedNotes = document.getElementById("savedNotes");

    savedNotes.innerHTML = "";

    notes.forEach(function(note) {

        let div = document.createElement("div");

        div.className = "note-item";
        div.textContent = note;

        savedNotes.appendChild(div);

    });

}


// SAVE NOTE

function saveNote() {

    let input = document.getElementById("noteInput");

    if (input.value.trim() === "") {
        alert("Write a note!");
        return;
    }

    notes.push(input.value.trim());

    localStorage.setItem("notes", JSON.stringify(notes));

    displayNotes();

    input.value = "";

}


// INITIAL DISPLAY

displayTasks();
displayNotes();
