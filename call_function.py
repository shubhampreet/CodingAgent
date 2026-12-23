from google.genai import types
#Import schema(importing variables and functions is done this way if we are in main folder and files we are importing are in subfolders, whereas for importing from parent directory requires sys.path.append)
from functions.get_files_info import schema_get_files_info, get_files_info
from functions.get_file_content import schema_get_file_content,get_file_content
from functions.write_file import schema_write_file,write_file
from functions.run_python_file import schema_run_python_file, run_python_file

#Define Tools and aggregate all functions into one tool which can be used by AI
file_operations_tool = types.Tool(
    function_declarations=[
        schema_get_files_info,
        schema_get_file_content,
        schema_write_file,
        schema_run_python_file
    ]
)
available_functions = [file_operations_tool,]#google requires a toolbelt a list of tools

#Define the function map

function_map = {#mapping function names string with actual functions, AI will output string names we will match it with actual functions
    "get_files_info":get_files_info,
    "get_file_content":get_file_content,
    "write_file":write_file,
    "run_python_file":run_python_file,
}
#Implement the execution handler
def call_function(tool_call,working_directory:str,verbose: bool = False) -> dict: #Function called call_function taking in tool_call which is what gemini sends when it wants to run a tool,
    #verbose default value false, if true will print extra highly detailed logs.
    function_name = tool_call.name#extract the exact name of the tool which gemini sent
    function_args = tool_call.args or {}#Extracts the inputs which AI sent as arguements for functions, just in case some tool doesnt requires arguements AI will send {} 
    if verbose:
        print(f"Calling function: {function_name}({function_args})")#({function_args}) the 2 parenthesis are there to show it like a functions arguement while printing.
    else:
        print(f"Calling function: {function_name}")
    if function_name not in function_map:#if key in dictionary searches for keys in a dictionary.Now sometimes AI might hallcunate and ask for tools which dont exist
        #So rather than error we return message to AI as if a tool is responding.
        return {
            "role":"tool",#A tool is responding,
            "name":function_name,#The fake name which AI just sent us
            "content": f"Error: Unknown function:{function_name}",#The hallicunated function responded to AI telling it is wrong.
        }
    # Inject the working directory (the LLM doesn't know about this)
    function_args["working_directory"] = working_directory #Adding a new key-value pair to function_args dictionary.It was already a dictionary when we received it from AI our or {}    
    #ensures it is a legal dictionary even when there are no args(preventing it from becoming none)
    #Ask Human before modifying a file
    if function_name == "write_file":
        target_file = function_args.get("file_path","unknown")#This will look for key called "file_path" in function_args dictionary and if it doenst get by default return unknown, 
        #basicallt getting file which is getting modified
        print(f"\n The agent wants to write/overwrite :{target_file}")
        confirm = input("Allow this change?(y/n):").strip().lower()#removing whitespaces and lowercasing user input
        if confirm !='y':
            print("ACTION REJECTED.")
            return {
                "role":"tool",
                "name":function_name,
                "content": f"Error: User rejected the change to {target_file}.Please ask the user how would they like to proceed.",
            }
    try:        
        result = function_map[function_name](**function_args)#function_map is the dictionary, function_name will be the key, and we will execute the function which is value of the key function_name
    #(function_args) is a dictionary which was sent by AI, it is like this {"file_path": "test.py", "content": "hello"}) remember our functions take in strings of different values like file_path ="",
    #working_directory="" not a full fledged dictionary so we do dictionary unpacking using **kwargs. Example result = function_map["write_file"](**{"file_path": "test.py", "content": "hello"})
    #result = write_file(file_path="test.py", content="hello")
    except Exception as e:
        result = f"Error:calling {function_name} failed:{e}"
    return{
        "role":"tool",
        "name":function_name,
        "content":result,
    }


