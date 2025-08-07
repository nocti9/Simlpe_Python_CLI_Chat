#imports
import json
from openai import OpenAI
import os
from dotenv import load_dotenv
load_dotenv()
#connecting to api
api_key = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=api_key,
        base_url="https://litellm.aks-hs-prod.int.hyperskill.org")

exit_status = {
    'exit conversation': 'exit conversation',
}

def should_stop(exit_code):
    status = exit_status.get(exit_code, 'Can not stop the loop')
    if status == "exit conversation":
        return "Exiting"
    else:
        return "Not exiting"

functions_list = [
    {
        "type": "function",
        "function": {
            "name": "should_stop",
            "description": "Break a while loop of conversation with LLM",
            "parameters": {
                "type": "object",
                "properties": {
                    "exit_code": {"type": "string", "description": "user's input that exits a conversation"}
                },
                "required": ["exit_code"],
            },
        },
    }
]

while True:
    User_input = input("Enter a message: > ")

    messages = [
        {
            "role": "system",
            "content": "You are an helpful assistant for a simple CLI chat. Only respond with text messages. Get creative with the answers!",
        },
        {
            "role": "system",
            "content": "Don't make assumptions about what values to plug into functions. Ask for clarification if a user request is ambiguous.",
        },
        {"role": "user", "content": User_input},
    ]

    def get_chat_completion(messages, tools=None, tool_choice="auto"):
        return client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0.7,
            messages=messages,
            tools=tools,
            tool_choice=tool_choice,
        )


    chat_response = get_chat_completion(messages, tools=functions_list)
    assistant_message = chat_response.choices[0].message
    messages.append(assistant_message)

    print("You:", User_input)
    gpt_response = chat_response.choices[0].message.content
    print("Assistant: ", gpt_response)

    # Calculating cost
    def calculate_tokens_costs():
        completion_tokens = chat_response.usage.prompt_tokens
        completion_cost = (0.60 / 1000000)
        prompt_tokens = chat_response.usage.completion_tokens
        prompt_cost = (0.15 / 1000000)
        return completion_tokens * completion_cost + prompt_tokens * prompt_cost

    print("Cost: $" + str(calculate_tokens_costs()))

    # First create a dictionary to map the function name string to actual function
    function_list = {
        "should_stop":should_stop
    }

    # Extract the tool_calls content
    if assistant_message.tool_calls:
        tool_call = assistant_message.tool_calls[0]

        # Extract the function name and the arguments
        function_name = tool_call.function.name
        function_args = json.loads(tool_call.function.arguments)

        # Get the actual function
        function_to_call = function_list[function_name]

        # Call the function with the parameter(s) and store the function response
        function_response = function_to_call(exit_code = function_args.get("exit_code"))

        messages.append({"tool_call_id": tool_call.id,
                         "role": "tool",
                         "name": function_name,
                         "content": function_response,
                        })

        chat_response = get_chat_completion(messages, tools=functions_list)
        assistant_message_2 = chat_response.choices[0].message
        messages.append(assistant_message_2)

        if "exit" in function_response.lower():
            tool_call_id = assistant_message.tool_calls[0].id
            print(tool_call_id)
            break
