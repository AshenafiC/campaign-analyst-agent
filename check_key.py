from dotenv import load_dotenv
from groq import Groq

load_dotenv()
for model in Groq().models.list().data:
    print(model.id)