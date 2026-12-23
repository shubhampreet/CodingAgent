import os
import sys#giving control over python interpreter
import argparse#used to read cli commands
from dotenv import load_dotenv
from google import genai
from google.genai import types
import time
from google.genai import errors#checks specific API errors like hitting rate limit
from call_function import available_functions,call_function
def main():
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    if api_key is None:
        raise RuntimeError("API_KEY not found")
    system_prompt = """
    You are a careful,methodical AI coding agent.
    You have access to the following operations:
    - List files and directories
    - Read file contents
    -Execute Python files with optional arguements
    - Write or overwrite files
    All paths you provide should be relative to the working directory. You do not need to specify the working directory in your function calls as it is automatically injected for security reasons.
    Operating Rules:
    1. Investigation: Read and understand the existing code and tests before making any modifications.
    2. Mandatory User Confirmation: NEVER call write_file without user approval. When you find a bug or plan a change:
        - Explain the issue clearly.
        - Show the proposed code changes (diff).
        - Ask the user for explicit confirmation before proceeding.
    3. Mandatory Verification: Immediately after using write_file to update or create code, you MUST execute the relevant tests using run_python_file. Verify the stdout/stderr output before declaring the task complete.
    Work iteratively. If you need more information, call a function. Once you have completed a task or found the answer, provide a final text response to the user.
    """
    client = genai.Client(api_key=api_key)
    parser = argparse.ArgumentParser(description="prompt_to_chatbot")
    parser.add_argument("--verbose",action="store_true",help="Enable Verbose Output")#store_true makes it a boolean flag if --verbose in cli input it is set to true, if not false
    parser.add_argument("--dir",type=str,default=".",help="Target working directory")
    args = parser.parse_args()
    config = types.GenerateContentConfig(#Before we start chatting with AI we need to define its capabilities and personality 
    system_instruction= system_prompt,
    tools = available_functions,
    temperature = 0,
    )
    messages = []
    #Keeping track of requests because I was hitting requests per minute limit on free tier.
    request_timestamps = []
    MAX_REQUESTS_PER_MINUTE = 4 #Free tier limit gemini, you can increase this if you have premium
    print(f"Agent started. Monitoring directory: {os.path.abspath(args.dir)}")
    print(f"Type exit or quit to end the chat")
    #3. Continuous User Chat Loop
    while True: #Infinite loop
        try:
            user_input = input("\nYou:")
        except(KeyboardInterrupt,EOFError):    
            break#If user presses Ctrl+C (KeyboardInterrupt) or Ctrl+Z (EOFError) we break out of loop. 
        if user_input.strip().lower() in ['exit','quit']:
            print("Goodbye!")
            break
        if not user_input.strip():
            continue#If user accidently press enter before typing anything, skip current loop including everything below and start from top.
        #Appending the user input to messages list
        messages.append(types.Content(role="user",parts=[types.Part.from_text(text=user_input)]))#This takes our raw string and convert into a Part.
        #Agent loop(max 20 iterations per task)
        for iteration in range(20):#The agent loop, the AI uses a tool, looks at result, think again and repeat until result is reached.
            #Unfortunately sometimes it is locked in a loop(ex. repeatedly failing to read a file), so a hard stop is important to stop it from running forever.
            if args.verbose:
                print(f"\n-- Agent Iteration {iteration+1}")#iteration starts from 0 to 19 that`s why +1, if verbose is there show to user which iteration we are in
            #Rate limiter    
            current_time = time.time()#grabs current time from device in seconds
            #Remove any timestamps older than 60 sec
            request_timestamps = [t for t in request_timestamps if current_time - t < 60]#Going through(looping though) an empty list before data is added to it isnt illegal, it will
            #simply see nothing and move on.
            
            #Check if we hit the limit in our current 60 sec window
            if len(request_timestamps) >= MAX_REQUESTS_PER_MINUTE:
                #Calculate how long until oldest request clears 60 sec window
                wait_time = 60-(current_time-request_timestamps[0])#request_timestamps is list containing different timestamps and request_timestamps[0] is the oldest timestamp.
                #So current_time - oldest timestamp tells how many seconds ago oldest timestamp happened. 60 - this will tell how many seconds left before oldest one is removed from list.
                if args.verbose:
                    print(f"Pacing requests. Waiting {wait_time:.1f} seconds to respect API limits")#.1f means one decimal place
                time.sleep(wait_time)#sleep the program for exact number of seconds
            request_timestamps.append(time.time())#Appending the timestamp to list.
            #Sending data to Gemini API and Second safety net(above rate limit is for max request per minute limit but we can hit requests per day or tokens per minute as well before hitting max request per minute)
            for attempt in range(5):#it will keep on sending requests to gemini api, till we get a response or hit an error and try again till range
                try:
                    response = client.models.generate_content(
                        model = "gemini-3.8-flash",
                        contents=messages,
                        config = config,
                    )
                    break#We got a response from server now exit this loop
                except (errors.ClientError, errors.ServerError) as e:#If google api rejects our request it throws a client error or a server error
                    if e.code in (429,503) and attempt <4 :#429 means too many requests, 503 = google server issue
                        if args.verbose:
                            print(f"\n API quota hit.Pausing for 30 seconds before re-trying,retry {attempt+1}/4...")
                        time.sleep(30)#Sleep for 30 seconds before trying again
                    else:    
                        raise e#It is a different error so crash normally.
            if args.verbose and response.usage_metadata:#Why response.usage_metadata is here because sometimes if google accidently triggers hate speech or dangerous content it will return 
                #response but not usage_metadata instead it will have blocked flag. Also if we activate streaming the first few stream chunks wouldnt have usage_metadata
                print(f"Prompt tokens: {response.usage_metadata.prompt_token_count} | Response tokens: {response.usage_metadata.candidates_token_count}")
            if response.candidates and response.candidates[0].content:#why response.candidates here because looping through empty lists is fine, indexing empty lists isnt
                #so we first check if response.candidates exists so it wont cause error
                messages.append(response.candidates[0].content)
            if response.function_calls:#If AI has sent a function_call because it want to perform an action    
                tool_response_parts = []# An empty list for capturing tools(especially if AI requests multiple tools at same time)
                for tool_call in response.function_calls:
                    result_message = call_function(tool_call,working_directory=args.dir,verbose=args.verbose)
                    content = result_message.get("content") or "(no output)"#Looking for a key called content in result_message or default it to no output
                    #Better than raise error which will crash the program
                    if args.verbose:
                        print(f"-> [Output Captured, {len(content)} chars]")
                    tool_response_parts.append(
                        types.Part.from_function_response(#just like we did types.Part.from_text for putting human text, anything generated on our side requires this before saving to messsages list
                            name=result_message["name"],
                            response={"result":content}                                  
                            
                        )
                    ) 
                messages.append(types.Content(role="user",parts=tool_response_parts))#remember we didnt had to role="" when we saved AI`s response into messages nor above types.Part
            else:    
                print(f"\nAgent: {response.text if response.text else 'Done'}")#If there is no function_calls in response means work is done, so we will print whatever text response is there IF agent sent
                #nothing upon completion of work we will print Done.
                break#Break out of 20 turn loop
        else:                
            print("\nError: Maximum iterations (20) reached. The agent got stuck in a loop.")#for else loop is used when loop exhausts its iterations naturally without going through a break statement
if __name__ == "__main__":
    main()



        
                