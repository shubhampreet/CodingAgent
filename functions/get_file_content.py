import os
import sys#sys deals with python iterpreter directly
from google.genai import types
# Ensure Python can find config.py at the project root
sys.path.append(os.path.dirname(os.path.dirname((os.path.abspath(__file__)))))#__file__extracts name of current file get_file_content.py, os.path.abspath gets the full exact path of the file
#os.path.dirname gets the directory containing the file, doing it once again gets us to its parent directory which is main folder of the program. Appending this to sys.path tells python interpreter 
#to actively search for something when we ask it to import something
try:
    from config import MAX_CHARS
except ImportError:    
    MAX_CHARS = 10000 #Fallback if import fails
def get_file_content(working_directory:str, file_path:str) -> str:    
    try:
        working_dir_abs = os.path.abspath(working_directory)
        target_path = os.path.normpath(os.path.join(working_dir_abs,file_path))
        #Guardrail 1: Ensure target falls within permitted working directory
        valid_target_path = os.path.commonpath([working_dir_abs,target_path]) == working_dir_abs
        if not valid_target_path:
            return f"Error: Cannot read {file_path} as it is outside the permitted working directory"
        #Guardrail 2: Ensure target is a regular file
        if not os.path.isfile(target_path):
            return f"Error:File not found or is not a file {file_path}"
        #Read the file upto MAX_CHARS
        with open(target_path,"r",encoding="utf-8") as f:
            content = f.read(MAX_CHARS)
            #Check if there is more data left in the file
            if f.read(1):#Tries to read excatly 1 character after max_chars if they exist. If they exist meaning there was more data.
                content+=f"\n[...File {file_path} truncated at {MAX_CHARS} characters to save context window and tokens.]"
        return content
    except Exception as e:        
        return f"Error: {str(e)}"
schema_get_file_content = types.FunctionDeclaration(
    name = "get_file_content",
    description="Reads the contents of a specific file",
    parameters={
        "type":"OBJECT",
        "properties":{
            "file_path":{
                "type":"STRING",
                "description":"Path to the file to read, relative to the working directory.",
            },
        },"required" : ["file_path"],
    },
)    
