import os
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

api_key = os.environ["FIT_INSIGHT_API_KEY"]
chat_url = os.environ["CHAT_ROUTE"]

# --------------------------------------------------
# Ler Diff
# --------------------------------------------------

with open("pr.diff", encoding="utf-8") as f:
    diff_content = f.read()

# --------------------------------------------------
# Arquivos alterados
# --------------------------------------------------

files = subprocess.check_output(
    [
        "git",
        "diff",
        "--name-only",
        "origin/main...HEAD"
    ]
).decode()

changed_files = files.splitlines()

# --------------------------------------------------
# Buscar testes relacionados
# --------------------------------------------------

test_content = []

for changed_file in changed_files:

    filename = Path(changed_file).stem

    for test_file in Path(".").rglob("*"):

        if not test_file.is_file():
            continue

        name = test_file.name.lower()

        if (
            filename.lower() in name
            and (
                "test" in name
                or "spec" in name
                or "feature" in name
            )
        ):
            try:
                content = test_file.read_text(
                    encoding="utf-8"
                )

                test_content.append({
                    "file": str(test_file),
                    "content": content[:15000]
                })

            except:
                pass

# --------------------------------------------------
# Prompt
# --------------------------------------------------

prompt = f"""
Você é um Senior QA Architect.

Sua missão é verificar se as alterações de código
estão cobertas pelos testes existentes.

Analise:

1. Diff do Pull Request
2. Casos de teste relacionados

Identifique:

- Novas regras sem cobertura
- Alterações que invalidam testes
- Regras novas não refletidas nos cenários
- Possíveis regressões

Retorne APENAS JSON:

{{
  "status": "PASS|FAIL",
  "issues": [
    {{
      "file": "",
      "severity": "",
      "description": "",
      "recommendation": ""
    }}
  ]
}}

DIFF:

{diff_content}

TESTS:

{json.dumps(test_content, ensure_ascii=False)}
"""

# --------------------------------------------------
# Chamada LLM
# --------------------------------------------------

body = {
    "model_id": 9,
    "user_input": prompt,
    "file_list": [],
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "topic": "Creating test cases",
}

response = requests.post(
    chat_url,
    json=body,
    headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    },
    timeout=120,
)

if response.status_code != 200:
    error_detail = response.text.strip() or "(empty response body)"
    raise RuntimeError(
        f"Fit Insight chat failed (status {response.status_code}): {error_detail}"
    )

if not response.text.strip():
    raise ValueError("Empty response from Fit Insight")

try:
    result = response.json()
except ValueError as exc:
    raise ValueError("Fit Insight response is not valid JSON") from exc

if not isinstance(result, str):
    raise TypeError(f"Fit Insight response must be a string, got {type(result)}")

print(result)

with open(
    "analysis-result.md",
    "w",
    encoding="utf8"
) as f:
    f.write(result)

analysis = json.loads(result)

# --------------------------------------------------
# Mostrar no GitHub Actions
# --------------------------------------------------

if analysis["status"] == "FAIL":

    for issue in analysis["issues"]:

        print(
            f"::error "
            f"file={issue['file']}::"
            f"{issue['description']}"
        )

    raise Exception(
        "Test coverage inconsistency found"
    )

print("No inconsistencies detected")