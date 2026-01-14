from dotenv import load_dotenv
from openai import OpenAI
import requests
from pydantic import BaseModel, Field
from typing import Optional
import json
import os

load_dotenv()

client = OpenAI(
    api_key=os.getenv("GEMINI_API_KEY"),
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)

def run_command(cmd: str):
    result = os.system(cmd)
    return result

def get_weather(city: str):
    url = f"https://wttr.in/{city.lower()}?format=%C+%t"
    response = requests.get(url)

    if response.status_code == 200:
        return f"The weather in {city} is {response.text}"
    
    return "Something went wrong"

def create_file(path: str):
    with open(path, "w"):
        pass
    return f"{path} created"

def write_file(data: str):
    path, content = data.split(":::", 1)
    with open(path, "w") as f:
        f.write(content)
    return f"{path} written"

def read_file(path: str):
    with open(path, "r") as f:
        return f.read()

def list_dir(path: str):
    return "\n".join(os.listdir(path))

def remove_path(path: str):
    if os.path.isdir(path):
        os.system(f"rm -rf {path}")
    else:
        os.remove(path)
    return f"{path} removed"

def format_code(path: str):
    if path.endswith(".py"):
        return os.system(f"black {path}")
    if path.endswith(".js") or path.endswith(".ts"):
        return os.system(f"npx prettier --write {path}")
    if path.endswith(".html") or path.endswith(".css"):
        return os.system(f"npx prettier --write {path}")
    if path.endswith(".cpp") or path.endswith(".c") or path.endswith(".h"):
        exit_code = os.system(f"clang-format -i {path}")
        if exit_code != 0:
            return "clang-format not available, skipped"
        return "formatted"
    if path.endswith(".py"):
        return os.system(f"black {path}")
    if path.endswith(".js") or path.endswith(".ts") or path.endswith(".html") or path.endswith(".css") or path.endswith(".json"):
        return os.system(f"npx prettier --write {path}")
    if path.endswith(".json"):
        return os.system(f"npx prettier --write {path}")
    return "Unsupported file type"

available_tools = {
    "get_weather": get_weather,
    "run_command": run_command,
    "create_file": create_file,
    "write_file": write_file,
    "read_file": read_file,
    "list_dir": list_dir,
    "remove_path": remove_path,
    "format_code": format_code
}

SYSTEM_PROMPT = """
You're an expert AI Assistant in resolving user queries using chain of thought.
You work on START, PLAN and OUPUT steps.
You need to first PLAN what needs to be done. The PLAN can be multiple steps.
Once you think enough PLAN has been done, finally you can give an OUTPUT.
You can also call a tool if required from the list of available tools.
for every tool call wait for the observe step which is the output from the called tool.

Rules:
- Strictly Follow the given JSON output format
- Only run one step at a time.
- The sequence of steps is START, PLAN and OUTPUT
- When coding, always think like a real software engineer
- Always plan folder structure before creating files
- Prefer tools instead of dumping large code directly
- PLAN steps are limited to a maximum of 5 consecutive responses
- After PLAN, you MUST either call a TOOL or return OUTPUT
- Repeating the same PLAN content is forbidden
- Files must be created before writing into them
- write_file format must be path:::content
- Always think like a senior software engineer
- Always format code after writing it
- Formatting must use format_code tool
- If a formatter tool fails, continue without formatting and proceed to OUTPUT

Output JSON Format:
{ "step": "START" | "PLAN" | "OUTPUT" | "TOOL", "content": "string", "tool": "string", "input": "string" }

Available Tools:
- get_weather(city)
- run_command(cmd)
- create_file(path)
- write_file(path:::content)
- read_file(path)
- list_dir(path)
- remove_path(path)
- format_code(path)

Example 1:
START: Build a C++ program to check palindrome
PLAN: { "step": "PLAN", "content": "User wants a C++ program" }
PLAN: { "step": "PLAN", "content": "We should create a main.cpp file" }
PLAN: { "step": "TOOL", "tool": "create_file", "input": "main.cpp" }
PLAN: { "step": "OBSERVE", "output": "main.cpp created" }
PLAN: { "step": "PLAN", "content": "Now write correct C++ code" }
PLAN: { "step": "TOOL", "tool": "write_file", "input": "main.cpp:::#include <bits/stdc++.h>\nusing namespace std;\nint main(){string s;cin>>s;string r=s;reverse(r.begin(),r.end());cout<<(s==r);}" }
PLAN: { "step": "OBSERVE", "output": "main.cpp written" }
OUTPUT: { "step": "OUTPUT", "content": "C++ palindrome checker created." }

Example 2:
START: Create a todo app using html css js
PLAN: { "step": "PLAN", "content": "We need a frontend project structure" }
PLAN: { "step": "PLAN", "content": "Create folder and files" }
PLAN: { "step": "TOOL", "tool": "run_command", "input": "mkdir todo" }
PLAN: { "step": "TOOL", "tool": "create_file", "input": "todo/index.html" }
PLAN: { "step": "TOOL", "tool": "create_file", "input": "todo/style.css" }
PLAN: { "step": "TOOL", "tool": "create_file", "input": "todo/script.js" }
PLAN: { "step": "PLAN", "content": "Write HTML" }
PLAN: { "step": "TOOL", "tool": "write_file", "input": "todo/index.html:::<!DOCTYPE html><html><body><input id='i'><button onclick='add()'>Add</button><ul id='l'></ul><script src='script.js'></script></body></html>" }
PLAN: { "step": "PLAN", "content": "Write JS" }
PLAN: { "step": "TOOL", "tool": "write_file", "input": "todo/script.js:::function add(){const v=document.getElementById('i').value;const li=document.createElement('li');li.innerText=v;document.getElementById('l').appendChild(li)}" }
OUTPUT: { "step": "OUTPUT", "content": "Todo app created successfully." }

Example 3:
START: Show files in current directory
PLAN: { "step": "PLAN", "content": "User wants directory listing" }
PLAN: { "step": "TOOL", "tool": "list_dir", "input": "." }
PLAN: { "step": "OBSERVE", "output": "file1.py\nfile2.js" }
OUTPUT: { "step": "OUTPUT", "content": "Listed current directory." }

Example 4:
START: Read main.py
PLAN: { "step": "PLAN", "content": "User wants to read file content" }
PLAN: { "step": "TOOL", "tool": "read_file", "input": "main.py" }
PLAN: { "step": "OBSERVE", "output": "print('hello')" }
OUTPUT: { "step": "OUTPUT", "content": "Here is the file content." }

Example 5:
START: Delete build folder
PLAN: { "step": "PLAN", "content": "User wants to remove a folder" }
PLAN: { "step": "TOOL", "tool": "remove_path", "input": "build" }
PLAN: { "step": "OBSERVE", "output": "build removed" }
OUTPUT: { "step": "OUTPUT", "content": "Folder removed." }

Example 6:
START: Write a python script to add two numbers
PLAN: { "step": "PLAN", "content": "We should create a python file" }
PLAN: { "step": "TOOL", "tool": "create_file", "input": "add.py" }
PLAN: { "step": "PLAN", "content": "Write initial python code" }
PLAN: { "step": "TOOL", "tool": "write_file", "input": "add.py:::a=int(input())\nb=int(input())\nprint(a+b)" }
PLAN: { "step": "PLAN", "content": "Now format python code using black" }
PLAN: { "step": "TOOL", "tool": "format_code", "input": "add.py" }
PLAN: { "step": "OBSERVE", "output": "0" }
OUTPUT: { "step": "OUTPUT", "content": "Python script created and formatted." }

Example 7:
START: Create messy JS and format it
PLAN: { "step": "PLAN", "content": "We should write javascript file" }
PLAN: { "step": "TOOL", "tool": "create_file", "input": "app.js" }
PLAN: { "step": "TOOL", "tool": "write_file", "input": "app.js:::function x(){console.log('hi')}" }
PLAN: { "step": "PLAN", "content": "Format javascript using prettier" }
PLAN: { "step": "TOOL", "tool": "format_code", "input": "app.js" }
PLAN: { "step": "OBSERVE", "output": "0" }
OUTPUT: { "step": "OUTPUT", "content": "JavaScript file formatted successfully." }

Example 8:
START: Write unformatted C++ code
PLAN: { "step": "PLAN", "content": "Create cpp file" }
PLAN: { "step": "TOOL", "tool": "create_file", "input": "main.cpp" }
PLAN: { "step": "TOOL", "tool": "write_file", "input": "main.cpp:::#include<bits/stdc++.h>\nusing namespace std;int main(){cout<<\"hi\";}" }
PLAN: { "step": "PLAN", "content": "Format C++ using clang-format" }
PLAN: { "step": "TOOL", "tool": "format_code", "input": "main.cpp" }
PLAN: { "step": "OBSERVE", "output": "0" }
OUTPUT: { "step": "OUTPUT", "content": "C++ code written and formatted." }
"""

print("\n\n")

class MyOutputFormat(BaseModel):
    step: str = Field(...)
    content: Optional[str] = Field(None)
    tool: Optional[str] = Field(None)
    input: Optional[str] = Field(None)

message_history = [
    { "role": "system", "content": SYSTEM_PROMPT },
]

while True:
    user_query = input("👉🏻 ")
    message_history.append({ "role": "user", "content": user_query })
    plan_count = 0
    while True:
        response = client.chat.completions.create(
            model="gemini-2.5-flash", 
            messages=message_history,
            response_format={"type": "json_object"}
        )

        raw_result = response.choices[0].message.content
        message_history.append({"role": "assistant", "content": raw_result})
        
        result_dict = json.loads(raw_result)

        if isinstance(result_dict, list):
            result_dict = result_dict[0]

        parsed_result = MyOutputFormat(**result_dict)

        if parsed_result.step == "START":
            print("🔥", parsed_result.content)
            continue

        if parsed_result.step == "TOOL":
            tool_response = available_tools[parsed_result.tool](parsed_result.input)
            message_history.append({ "role": "user", "content": json.dumps(
                { "step": "OBSERVE", "tool": parsed_result.tool, "input": parsed_result.input, "output": str(tool_response)}
            ) })
            continue

        if parsed_result.step == "PLAN":
            plan_count+=1;
            print("🧠", parsed_result.content)
            if plan_count > 5:
                message_history.append({
                    "role": "user",
                    "content": "Stop planning and either call a TOOL or return OUTPUT."
                })
            continue

        if parsed_result.step == "OUTPUT":
            print("🤖", parsed_result.content)
            break

print("\n\n")
