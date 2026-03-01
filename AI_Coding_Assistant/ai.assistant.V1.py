from openai import OpenAI
import os

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

messages = [
    {"role": "system", "content": "You are a helpful engineering assistant."}
]
# in branch 2
while True:
    question = input("\nYou: ")

    if question.lower() == "exit":
        break

    messages.append({"role": "user", "content": question})

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages
    )

    reply = response.choices[0].message.content
    print("\nAI:", reply)

    messages.append({"role": "assistant", "content": reply})