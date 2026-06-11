import glob

def process_file(filepath):
    with open(filepath, 'r') as f:
        content = f.read()

    # Modify judge signature
    content = content.replace('def judge(self, prompt: str) -> str:', 'def judge(self, prompt: str, model: str = None) -> str:')

    if 'anthropic_provider' in filepath:
        content = content.replace('"claude-3-5-sonnet-latest"', 'model or "claude-3-5-sonnet-latest"')
    elif 'gemini_provider' in filepath:
        content = content.replace('"gemini-1.5-flash"', 'model or "gemini-1.5-flash"')
    elif 'groq_provider' in filepath:
        content = content.replace('"llama-3.1-8b-instant"', 'model or "llama-3.1-8b-instant"')
    elif 'openai_provider' in filepath:
        content = content.replace('"gpt-4o-mini"', 'model or "gpt-4o-mini"')

    with open(filepath, 'w') as f:
        f.write(content)

for filepath in glob.glob('app/providers/*.py'):
    process_file(filepath)
