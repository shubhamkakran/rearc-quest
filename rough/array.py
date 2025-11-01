A = ["John", "Alice", "Bob", "Carol", "David"]
D = ["HR", "Sales", "HR", "Sales", "Finance"]
T = [10, 20, 15, 25, 30]

# Step 1: Group data by department
dept_data = {}

for name, dept, tasks in zip(A, D, T):
    if dept not in dept_data:
        dept_data[dept] = {
            "employees": [],
            "tasks": []
        }
    dept_data[dept]["employees"].append(name)
    dept_data[dept]["tasks"].append(tasks)

# Step 2: Compute summary
print(f"{'Department':<10} {'Total':<10} {'Average':<10} {'Top Performer'}")
for dept, info in dept_data.items():
    total = len(info["employees"])
    avg = sum(info["tasks"]) / total
    top_index = info["tasks"].index(max(info["tasks"]))
    top_employee = info["employees"][top_index]
    print(f"{dept:<10} {total:<10} {avg:<10.2f} {top_employee}")
