import os
import sys
import traceback
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

# MONKEY PATCH
import langchain_google_vertexai
# RAGAS specifically looks for `from langchain_community.chat_models.vertexai import ChatVertexAI`
# but wait, `langchain_google_vertexai` doesn't have `chat_models` submodule.
# We just map `langchain_community.chat_models.vertexai` to `langchain_google_vertexai`
sys.modules['langchain_community.chat_models'] = type('dummy', (), {})()
sys.modules['langchain_community.chat_models.vertexai'] = langchain_google_vertexai

from ragas import evaluate
print("RAGAS Imported Successfully!")
