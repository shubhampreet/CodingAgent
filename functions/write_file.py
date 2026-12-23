import os
from google.genai import types
def write_file(working_directory:str,file_path:str,content:str)->str:
    try:
        working_directory_abs = os.path.abspath(working_directory)
        target_path = os.path.normpath(os.path.join(working_directory_abs,file_path))
        # Guardrail 1: Ensure target falls within permitted working directory
        valid_target_path = os.path.commonpath([working_directory_abs,target_path]) == working_directory_abs
        if not valid_target_path:
            return f"Error: Cannot write to {file_path} as it is outside permitted working directory"
        #Guardrail 2:  Prevent overwriting a directory
        if os.path.isdir(target_path):
            return f"Error: Cannot write to {file_path} as it is a directory"#Shouldnt use if not os.path.isfile because we could be creating a file from scratch in that case os.path.isfile will return false.
        #Ensure parent directories exist    
        os.makedirs(os.path.dirname(target_path),exist_ok=True)#create all missing parent directories for a given path, if they already exist its fine.
        #This is important because when we write file if file doesnt exist it can create from scratch but if parent folder doesnt it will throw an error.
        #os.path.dirname will throw the directory part of path and os.makedirs will make directories if they dont exist exist_ok=True make it okay if it already exists.
        
        #write the content to file overwriting if it exists already        
        with open(target_path,"w",encoding="utf-8") as f:
            f.write(content)
        return f"Successfully wrote to {file_path}  ({len(content)}) characters written"
    except Exception as e:
        return f"Error:{str(e)}"
schema_write_file = types.FunctionDeclaration(
    name="write_file",
    description="Writes or overwrites a file with provided content.",
    parameters={
        "type":"OBJECT",
        "properties":{
            "file_path":{
                "type":"STRING",
                "description":"Path to the file to write, relative to working directory.",
            },
            "content":{
                "type":"STRING",
                "description":"The text content to write into the file.",
            },
        },
        "required":["file_path","content"],
    },
)        