import sys
print("Importing langchain_google_vertexai")
import langchain_google_vertexai
sys.modules['langchain_community.chat_models'] = type('dummy', (), {})()
sys.modules['langchain_community.chat_models.vertexai'] = langchain_google_vertexai
print("Importing ragas evaluate")
from ragas import evaluate
print("Done!")
