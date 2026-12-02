
import os
from dotenv import load_dotenv
from groq import Groq

# Step 1: Load environment variables
load_dotenv()

# Step 2: Check that the API key is available
api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY was not found in .env")

# Step 3: Initialize the Groq client
client = Groq(api_key=api_key)

# Step 4: Send a simple test request
response = client.chat.completions.create(
    model="openai/gpt-oss-20b",
    messages=[
        {
            "role": "user",
            "content": (
                "Reply with exactly these words: "
                "Groq API connection successful."
            )
        }
    ],
    max_completion_tokens=100
)

# Step 5: Display the result
print("Model:", response.model)
print("Response:", response.choices[0].message.content)
