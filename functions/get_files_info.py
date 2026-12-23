import os
from google.genai import types #Imports specific data structures from google gemini api, this is used for formatting the tool to make AI
#understand how to use it
def get_files_info(working_directory:str,directory:str = ".") -> str: #working_directory takes in string, directory is an optional parameter which takes in string with default value of '.' which means present folder
    #function also outputs string
    try:
        working_dir_abs = os.path.abspath(working_directory)#calculates the absolute path of a relative path(like folder/file.py to c:/localdisk/folder/file.py)
        #This is the absolute main directory of the sample project which we wish to debug and we tell the AI this using --dir flag in CLI input
        # its the sandbox boundary the AI should not go outside this.
        #whereas directory is the sub-folder within this main folder which AI will access at different times
        target_dir = os.path.normpath(os.path.join(working_dir_abs,directory))#Joins both the directories into one path and .normpath sanitizes the resultant path
        #clearing out extra slashes dots etc. Because directory can be a relative path so its necessary to join the relative sub-folder path with the absolute main folder path
        #to get a complete path of the file AI is dealing with.
        
        # Guardrail 1: Ensure target falls within permitted working directory
        valid_target_dir = os.path.commonpath([working_dir_abs,target_dir]) == working_dir_abs#commonpath finds the longest common directory so working_dir_abs = c:\localdisk\newfolder
        #target_dir = c:\localdisk\newfolder\a.py So the common path is c:\localdisk\newfolder which is equal to working_dir_abs and is thus legal. This is important because working_dir_abs is 
        #beyond reach of AI it is sandboxed BUT, target_dir is used by AI for getting each and every file and directory within the parent working_dir_abs, it is possible AI by mistake choose a target_dir directory 
        #which is outside of working_dir_abs and is not legal and must be prevented.
        if not valid_target_dir:    
            return f" Error: Cannot list {directory} as it is outside permitted working directory."
        # Guardrail 2: Ensure target is actually a directory
        if not os.path.isdir(target_dir):#isdir checks if it exists and is a directory(not a file)
            return f"Error: {directory} is not a directory"
        final_response = []
        contents = os.listdir(target_dir)#finds names of all files and folders in our directory.
        #Build the final string
        for content in contents:
            content_path = os.path.join(target_dir,content)
            is_dir = os.path.isdir(content_path)
            size = os.path.getsize(content_path)
            final_response.append(f"- {content}: file_size={size} bytes, is_dir={is_dir}")
        return "\n".join(final_response)#convert it into a huge string later fed into AI
    except Exception as e:
        return f"Error: {str(e)}"
schema_get_files_info = types.FunctionDeclaration(#creates a new variable called schema_get_files_info, uses types.FunctionDeclaration from Google GenAI Library To create an instruction manual to teach AI how to interact with code. 
    name = "get_files_info",#Sets the exact name AI must utter to trigger this tool.When AI requests to run get_files_info, call_function.py looks for this exact string to connect to actual python function. 
    description="Lists files in a specified directory relative to the working directory, providing file size and directory status",#The AI reads this english language line to choose when and why it should choose to use this tool to solve a problem.
    parameters={
            "type": "OBJECT",
            "properties": {
                "directory": {
                    "type": "STRING",
                    "description": "Directory path to list files from, relative to the working directory (default is the working directory itself)",
                },
            },
        },
    
)    
            
            

