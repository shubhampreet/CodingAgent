# CodingAgent
This is a CLI based claude code like tool, which uses gemini AI and uses 4 tools get_files_info,get_file_content,write_file and run_python_file. It fixes bugs in python programs by fetching details of files, reading them, writing onto them and running to see output. It uses agentic tool-use loop, sandboxed file operations, and human-in-the-loop approval for writes.
HOW TO RUN..
After download add a .env file in the main folder with content GEMINI_API_KEY = 
pip install -r requirements.txt
run using python "D:\Local Disk\main.py" --dir "D:\Local Disk\folder"
run "D:\Local Disk\main.py" --verbose --dir "D:\Local Disk\folder" for printing detailed logs
