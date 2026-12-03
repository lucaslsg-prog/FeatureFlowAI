import os
import json
import subprocess
from pathlib import Path
from openai import OpenAI

client = OpenAI(
    api_key=os.environ["OPENAI_API_KEY"]
)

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

response = client.chat.completions.create(
    model="gpt-5",
    messages=[
        {
            "role": "user",
            "content": prompt
        }
    ],
    temperature=0
)

result = response.choices[0].message.content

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