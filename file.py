import os
import json
from datetime import datetime
from flask import Flask, request, render_template_string, redirect, url_for, jsonify

# Initialize the Flask app
app = Flask(__name__)

# --- Data Storage (Simplified Global) ---

# Use a single file for all tasks
DB_FILE = 'tasks.json'

# Global in-memory data structures
tasks = {"Work": [], "Learn": []}
task_id_counter = 1

def load_tasks():
    """Load tasks from the global JSON file if it exists."""
    global tasks, task_id_counter
    if os.path.exists(DB_FILE):
        with open(DB_FILE, 'r') as f:
            try:
                data = json.load(f)
                # Ensure structure is loaded correctly, default if keys are missing
                tasks = data.get('tasks', {"Work": [], "Learn": []})
                task_id_counter = data.get('task_id_counter', 1)
            except json.JSONDecodeError:
                # Handle case where file is empty or corrupt, keep defaults
                print(f"Warning: Could not decode {DB_FILE}. Starting with empty tasks.")
                pass
    # Load tasks immediately on startup
    print(f"Loaded tasks. Current ID counter: {task_id_counter}")

def save_tasks():
    """Save the current tasks to the global JSON file."""
    global tasks, task_id_counter
    data = {'tasks': tasks, 'task_id_counter': task_id_counter}
    with open(DB_FILE, 'w') as f:
        json.dump(data, f, indent=4)

# --- HTML Template with Embedded CSS ---
# Removed Login/Logout links and current_user reference from the original template
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <script src="https://cdn.jsdelivr.net/npm/sortablejs@latest/Sortable.min.js"></script>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Task Stack</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            margin: 0;
            padding: 20px;
            /* Gradient background with inclination */
            background: linear-gradient(135deg, pink, yellow, purple);
            min-height: 100vh;
            color: #333;
        }

        .container {
            max-width: 600px;
            margin: 20px auto;
            background: rgba(255, 255, 255, 0.9); /* Slightly transparent white */
            padding: 25px;
            border-radius: 10px;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
        }

        h1 {
            text-align: center;
            color: #444;
        }

        /* --- Top Bar Form --- */
        .top-bar {
            display: flex; /* Use flexbox for layout */
            flex-wrap: wrap; /* Allow items to wrap to the next line */
            gap: 10px; /* Space between items */
            margin-bottom: 25px;
        }

        .top-bar input[type="text"] {
            flex-basis: 100%; /* Make the text input take the full width */
            padding: 10px;
            border: 1px solid #ccc;
            border-radius: 5px;
            font-size: 1rem;
        }

        .top-bar select {
            flex-grow: 2; /* Let the dropdown take more space than the button */
            padding: 10px;
            border: 1px solid #ccc;
            border-radius: 5px;
            background: #fff;
            font-size: 1rem;
        }

        .top-bar button {
            flex-grow: 1; /* Let the button take the remaining space */
            padding: 10px;
            background: #6a0dad; /* Purple */
            color: white;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 1rem;
            font-weight: bold;
        }

        .top-bar button:hover {
            background: #5a0b94;
        }

        /* --- Task Stack (Tower) --- */
        .task-stack {
            position: relative; /* Container for the pole */
            margin-top: 30px;
            padding-top: 20px; /* Space for the top of the pole */
            padding-bottom: 20px;
            display: flex;
            flex-direction: column;
            align-items: center;
        }

        /* Hide pole when the stack is empty */
        .task-stack.is-empty::before {
            display: none;
        }

        .task-stack::before {
            content: '';
            position: absolute;
            top: 0;
            left: 50%;
            transform: translateX(-50%);
            width: 25px; /* Pole width */
            height: 100%;
            background: linear-gradient(to right, #d3c2a8, #bcae96, #d3c2a8); /* Wood-like gradient */
            border-radius: 5px;
            box-shadow: inset 0 0 5px rgba(0,0,0,0.2);
            z-index: 1;
        }

        .task-item {
            position: relative; /* To stack above the pole */
            z-index: 2;
            width: 280px; /* Ring width */
            height: 45px; /* Ring thickness */
            background: #6a0dad;
            border-radius: 15px;
            margin-bottom: -10px; /* Reduce overlap */
            box-shadow: 0 5px 8px rgba(0,0,0,0.2), inset 0 3px 5px rgba(255,255,255,0.3);
            border: 2px solid #5a0b94;
            display: flex;
            justify-content: center;
            align-items: center;
            color: white;
            text-shadow: 1px 1px 2px rgba(0,0,0,0.4);
            animation: fadeIn 0.3s ease-out;
            cursor: grab;
        }

        .task-item:last-child {
            margin-bottom: 0;
        }

        /* Different colors for different stacks */
        .stack-container:nth-of-type(2) .task-item {
            background: #0077b6; /* Blue for Learn */
            border-color: #005f92;
        }

        /* Style for the item being dragged */
        .sortable-ghost {
            opacity: 0.4;
        }

        .task-item .task-content {
            display: flex;
            justify-content: space-between;
            align-items: center;
            width: 90%; /* Use most of the space, leaving some padding */
        }

        .task-item .task-date {
            font-size: 0.85em;
            color: #e0e0e0; /* Lighter color for readability on dark background */
            white-space: nowrap; /* Prevents date from wrapping */
        }        
        
        .task-item .task-type {
            font-weight: bold;
            color: #333;
        }
        
        .empty-message {
            text-align: center;
            color: #777;
            padding: 20px;
        }

        @keyframes fadeIn {
            from {
                opacity: 0.5;
                transform: translateY(-20px) scale(1.1);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        .stack-container {
            margin-bottom: 30px;
        }
        .stack-title {
            color: #555;
            border-bottom: 2px solid #eee;
            padding-bottom: 5px;        
        }
    </style>
</head>
<body>

    <div class="container">
        <h1>My Task Stack</h1>

        <form action="/add" method="POST" class="top-bar">
            <input type="text" name="task_text" placeholder="Enter a new task..." required>
            <select name="task_type">
                <option value="Work">Work</option>
                <option value="Learn">Learn</option>
            </select>
            <button type="submit">Add to Stack</button>
        </form>
        
        <div class="stack-container">
            <h2 class="stack-title">Work</h2>
            <div id="work-stack" class="task-stack {% if not tasks['Work'] %}is-empty{% endif %}" data-stack-type="Work">
                {% for task in tasks['Work'] %}
                    <div class="task-item" data-id="{{ task.id }}" ondblclick="deleteTask('{{ task.type }}', {{ task.id }})" title="Double-click to delete">
                        <div class="task-content">
                            <span>{{ task.text }}</span>
                            <span class="task-date">{{ task.date.split(' ')[0] }}</span>
                        </div>
                    </div>
                {% else %}
                    <p class="empty-message">Work stack is empty!</p>
                {% endfor %}
            </div>
        </div>

        <div class="stack-container">
            <h2 class="stack-title">Learn</h2>
            <div id="learn-stack" class="task-stack {% if not tasks['Learn'] %}is-empty{% endif %}" data-stack-type="Learn">
                {% for task in tasks['Learn'] %}
                    <div class="task-item" data-id="{{ task.id }}" ondblclick="deleteTask('{{ task.type }}', {{ task.id }})" title="Double-click to delete">
                        <div class="task-content">
                            <span>{{ task.text }}</span>
                            <span class="task-date">{{ task.date.split(' ')[0] }}</span>
                        </div>
                    </div>
                {% else %}
                    <p class="empty-message">Learn stack is empty!</p>
                {% endfor %}
            </div>
        </div>
    </div>

    <script>
        function deleteTask(taskType, taskId) {
            // Add a confirmation dialog before deleting
            if (confirm('Are you sure you want to delete this task?')) {
                window.location.href = `/delete/${taskType}/${taskId}`;
            }
        }

        document.addEventListener('DOMContentLoaded', function () {
            const stacks = document.querySelectorAll('.task-stack');
            stacks.forEach(stack => {
                new Sortable(stack, {
                    animation: 150,
                    ghostClass: 'sortable-ghost', // Class for the drop placeholder
                    onEnd: function (evt) {
                        const stackType = evt.to.dataset.stackType;
                        const newOrder = Array.from(evt.to.children)
                                            .map(item => parseInt(item.dataset.id))
                                            .filter(id => !isNaN(id)); // Get only IDs
                        
                        // Send the full new order to the server
                        fetch('/reorder', {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/json',
                            },
                            body: JSON.stringify({
                                stack_type: stackType,
                                new_order: newOrder
                            }),
                        })
                        .then(response => response.json())
                        .then(data => console.log('Reorder successful:', data));
                    },
                });
            });
        });
    </script>
</body>
</html>
"""

# --- Flask Routes ---

@app.route('/')
def index():
    """
    Main route: Loads and displays the HTML page with all current tasks.
    """
    # Load tasks from file before rendering
    load_tasks() 
    
    # Renders the HTML template string, passing the current global tasks to it.
    return render_template_string(HTML_TEMPLATE, tasks=tasks)


@app.route('/add', methods=['POST'])
def add_task():
    """
    Handles adding a new task from the form.
    """
    global task_id_counter, tasks
    
    # Get data from the form
    task_text = request.form.get('task_text')
    task_type = request.form.get('task_type')
    
    if task_text and task_type in tasks:
        # Get current date and time, formatted nicely
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M")
        
        # Create the new task dictionary
        new_task = {
            'id': task_id_counter,
            'text': task_text,
            'type': task_type,
            'date': current_time
        }
        
        # --- LIFO Stack Behavior ---
        # Insert the new task at the *beginning* (index 0) of the list
        tasks[task_type].insert(0, new_task)
        
        task_id_counter += 1

        save_tasks() # Save changes to the file
        
    # Redirect back to the main page
    return redirect(url_for('index'))


@app.route('/delete/<string:task_type>/<int:task_id>')
def delete_task(task_type, task_id):
    """
    Handles deleting a task by its ID.
    """
    global tasks
    
    # Rebuild the specific task list (Work or Learn) without the deleted task.
    if task_type in tasks:
        # Use a list comprehension to filter out the task with the matching ID
        tasks[task_type] = [task for task in tasks[task_type] if task['id'] != task_id]
    
    save_tasks() # Save changes to the file
    
    # Redirect back to the main page
    return redirect(url_for('index'))


@app.route('/reorder', methods=['POST'])
def reorder_tasks():
    """
    Handles reordering tasks within a stack via drag-and-drop.
    This version receives the full new order (list of IDs).
    """
    global tasks
    data = request.get_json()
    
    stack_type = data.get('stack_type')
    new_order_ids = data.get('new_order') # e.g., [3, 1, 2]

    if stack_type in tasks and new_order_ids:
        current_tasks = tasks[stack_type]
        
        # Create a dictionary for quick lookup: {task_id: task_object}
        task_map = {task['id']: task for task in current_tasks}
        
        # Rebuild the list in the new order using the task map
        reordered_tasks = []
        for task_id in new_order_ids:
            if task_id in task_map:
                reordered_tasks.append(task_map[task_id])
                
        tasks[stack_type] = reordered_tasks
        
        save_tasks() # Save changes to the file

        return jsonify({"status": "success", "message": f"Tasks reordered in {stack_type} stack."})

    return jsonify({"status": "error", "message": "Invalid reorder request."}), 400


# --- Run the App ---
if __name__ == '__main__':
    # Load tasks initially before running the server
    load_tasks() 
    app.run(host='0.0.0.0', debug=True)