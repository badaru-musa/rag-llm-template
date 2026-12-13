import os

from openai import OpenAI

# Read the key from the environment. App code reads it through
# config.settings, which also reads .env. This script does not import the
# app, so it runs without the app configuration.
api_key = os.environ.get("OPENAI_API_KEY")
if not api_key:
    raise SystemExit("Set the OPENAI_API_KEY environment variable first.")

client = OpenAI(api_key=api_key)

response = client.responses.create(
  model="gpt-4.1-nano",
  input="write a haiku about ai",
  store=True,
)

print(response.output_text)
