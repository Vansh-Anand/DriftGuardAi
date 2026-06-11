import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from app.services.evaluation_service import evaluate_benchmarks
res = evaluate_benchmarks()
print("Result:", res)
