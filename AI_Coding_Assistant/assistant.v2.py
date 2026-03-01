import os
import subprocess
from openai import OpenAI
import re

# Testing GITssss
# Initialize OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(SCRIPT_DIR, "ai_projects")



def create_project_structure(title):
    project_number = len(os.listdir(BASE_DIR)) + 1 if os.path.exists(BASE_DIR) else 1

    project_name = f"Project_{project_number}_{title.replace(' ', '_')}"
    project_path = os.path.join(BASE_DIR, project_name)

    os.makedirs(os.path.join(project_path, "versions"), exist_ok=True)
    os.makedirs(os.path.join(project_path, "logs"), exist_ok=True)

    return project_path


def extract_python_code(text):
    code_blocks = re.findall(r"```python(.*?)```", text, re.DOTALL)
    return code_blocks[0].strip() if code_blocks else None


def generate_code(objective):
    prompt = f"""
You are a professional Python developer.

IMPORTANT RULES:
- Do NOT use input().
- The script must be non-interactive.
- If file input is required, define a function that accepts file_path as argument.
- In __main__, call the function using placeholder string "REPLACE_WITH_PATH".
- Do NOT hardcode real file paths.

Objective:
{objective}

Return:
1. Short explanation.
2. Then full Python code inside ```python ``` tags.
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content


def save_version(project_path, code):
    versions_path = os.path.join(project_path, "versions")
    version_number = len(os.listdir(versions_path)) + 1
    file_path = os.path.join(versions_path, f"v{version_number}.py")

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(code)

    return file_path




def execute_file(file_path, project_path):
    try:
        relative_path = os.path.relpath(file_path, project_path)

        result = subprocess.run(
            ["python", relative_path],
            capture_output=True,
            text=True,
            timeout=10,
            cwd=project_path
        )
        return result.stdout, result.stderr
    except Exception as e:
        return "", str(e)

def fix_code(objective, previous_code, error_message):
    prompt = f"""
You are a professional Python developer.

The following code was generated:

{previous_code}

It produced this error:

{error_message}

Fix the code.

IMPORTANT:
- Do NOT use input().
- Return explanation first.
- Then return full corrected Python code inside ```python ``` tags.
- Do NOT fabricate missing input files.
- If a required file is missing, clearly report that the user must supply it.
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content
def analyze_failure(objective, previous_code, error_message):
    prompt = f"""
You are a senior software engineer performing failure analysis.

OBJECTIVE:
{objective}

CURRENT CODE:
{previous_code}

FINAL ERROR MESSAGE:
{error_message}

Your task:
1. Classify the root cause as one of:
   - USER_INPUT_ERROR
   - CODE_LOGIC_ERROR
   - ENVIRONMENT_ERROR
2. Explain clearly in simple language.
3. Provide clear action steps.

Do NOT rewrite the code.
Do NOT attempt to fix.
This is diagnostic mode only.
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content

def main():
    os.makedirs(BASE_DIR, exist_ok=True)

    print("===== AI Coding Assistant =====")
    title = input("Enter project title: ")
    objective = input("Describe what you want to build: ")
    if not title.strip():
        print("Project title cannot be empty.")
        return

    if not objective.strip():
        print("Objective cannot be empty.")
        return
    project_path = create_project_structure(title)
    print(f"\nProject created at: {project_path}")

    ai_output = generate_code(objective)

    print("\n--- AI Explanation ---\n")
    print(ai_output)

    code = extract_python_code(ai_output)

    if not code:
        print("No Python code found.")
        return

    file_path = save_version(project_path, code)
    print(f"\nCode saved at: {file_path}")

    run_choice = input("\nExecute this file? (y/n): ")
    file_input = input("Provide file path if required (or press Enter to skip): ")

    if file_input.strip():
        with open(file_path, "r", encoding="utf-8") as f:
            code_content = f.read()

        code_content = code_content.replace("REPLACE_WITH_PATH", file_input)

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(code_content)
    
    
    if run_choice.lower() == "y":
        attempts = 0
        current_code = code

        while attempts < 3:
            stdout, stderr = execute_file(file_path, project_path)

            print("\n--- Execution Output ---\n")
            print(stdout)

            if not stderr and "No such file" not in stdout:
                print("\nExecution successful.")
                break
            else:
                print("\nObjective not achieved or dependency missing.")
            if attempts < 2:
                print("\n--- Errors ---\n")
                print(stderr)

                print("\nAttempting automatic fix...\n")
                ai_fix_output = fix_code(objective, current_code, stderr)

                print("\n--- AI Fix Explanation ---\n")
                print(ai_fix_output)

                fixed_code = extract_python_code(ai_fix_output)

                if not fixed_code:
                    print("No valid Python code found in fix.")
                    break

                file_path = save_version(project_path, fixed_code)
                current_code = fixed_code
            attempts += 1 
                # If loop ended without success, enter diagnostic mode
        if attempts == 3:
            print("\nMax fix attempts reached.")
            print("\nSwitching to diagnostic mode...\n")

            diagnostic_report = analyze_failure(objective, current_code, stderr)

            print("===== DIAGNOSTIC REPORT =====\n")
            print(diagnostic_report)

if __name__ == "__main__":
    try:
        main()
        end_Code = input("Exit Assistant? (y/n): ")
        if end_Code.lower() == "n":
            main()
    except Exception as e:
        print("Unexpected error:", e)
        input("Press Enter to exit...")