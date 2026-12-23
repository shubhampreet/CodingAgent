import os
import sys
import subprocess
from google.genai import types
def run_python_file(working_directory:str,file_path:str,args:list[str] | None = None)-> str:#args takes in a list of string or None and is given a default value of None meaning its optional
    try:
        working_dir_abs = os.path.abspath(working_directory)
        target_path = os.path.normpath(os.path.join(working_dir_abs,file_path))
        #Guardrail 1: Ensure target falls within permitted working directory
        valid_target_path = os.path.commonpath([working_dir_abs,target_path]) == working_dir_abs
        if not valid_target_path:
            return f"Error: cannot execute {file_path} because it is outside permitted working directory."
        #Guardrail 2:Ensure target exists and is a regular file.    
        if not os.path.isfile(target_path):
            return f"Error: {file_path} doesnt exists or not a regular file"
        #Guardrail 3: Ensure the file is a python file.    
        if not target_path.endswith(".py"):
            return f"Error: {file_path} is not a python file"
        #Build the command execution list
        command = [sys.executable, target_path]#This creates a list of instructions terminal will eventually run. sys.executable is a built-in python tool which finds the exact
        #path of python interpreter on our device. target_path is path of our file which we want to run so its kind of like python script.py
        if args: #If AI runs wants to run a file which requires args then this will be used, it has nothing to do with main.py --verbose --dir args
            command.extend(args)#add the list of args to end of command so its like python script.py --verbose --port=8000
        #Execute the process with timeout and strict cwd(current working directory)
        result = subprocess.run(command,cwd=working_dir_abs,capture_output=True,text=True,timeout=30)#subprocess opens a brand new invisible terminal window and run commands we gave in
        #command list, cwd is always root of the project, text = True will convert default binary output to text and timeout is for the sample python file which we are running it has 30 sec 
        #to execute and show results otherwise it will be killed.
        #Build the output response
        output_parts = []
        if result.returncode!=0:#.returncode is an attribute used in the subprocess module to retrieve the exit status code of a child process. if its 0 then it ran successfully.
            output_parts.append(f"Process exited with code {result.returncode}")
        if not result.stdout and not result.stderr:#This checks if the script we ran was completely silent. stdout(Standard Output) holds any text the script might have printed    
            #stderr(Standard Error) holds any error message or crash logs, if none of them are there this means the script was silent.
            output_parts.append("The script produced no output")#This is done to clarify the AI agent its not that tool broke or some other error happened it is just that our python script was silent.
        else:    
            if result.stdout:#The script did print something
                output_parts.append(f"STDOUT:\n{result.stdout.strip()}")
            if result.stderr:#The script printed some error or warning, this is kept separately from result.returncode!=0 because both are different, a script can crash and give out no error or warning thats when    
                #result.returncode!=0 will be applicable, but if some error or even some non-fatal warning is printed it will be accepted by stderr
                output_parts.append(f"STDERR:\n{result.stderr.strip()}")
        return "\n".join(output_parts)#convert our list into a giant python string.                
    except Exception as e:    
        return f"Error: executing python file: {e}"
schema_run_python_file = types.FunctionDeclaration(
    name = "run_python_file",
    description = "Executes a Python file with optional command-line arguements.",
    parameters = {
        "type":"OBJECT",
        "properties":{
            "file_path":{
                "type":"STRING",
                "description":"Path to the python file to execute, relative to the working directory.",
            },
            "args":{
                "type":"ARRAY",#args are list[str], in JSON we call list as ARRAY.
                "items":{
                    "type":"STRING",#items in args list(array) are of type string
                },
                "description":"Optional list of command-line arguements to pass to the script",
            },
        },
        "required":["file_path"],
    },
)