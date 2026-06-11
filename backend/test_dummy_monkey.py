import sys

class DummyChatVertexAI:
    pass

dummy_module = type('dummy_module', (), {'ChatVertexAI': DummyChatVertexAI})()

sys.modules['langchain_community'] = type('dummy', (), {})()
sys.modules['langchain_community.chat_models'] = type('dummy', (), {})()
sys.modules['langchain_community.chat_models.vertexai'] = dummy_module

print("Importing ragas evaluate")
try:
    from ragas import evaluate
    print("Success!")
except Exception as e:
    print("Failed:", e)
