# Análise de impacto do Pull Request

Este diretório contém o script [`analyze_pr.py`](./analyze_pr.py), responsável por comparar as alterações de código de um Pull Request com os cenários de teste gerados a partir dos documentos de requisitos.

## Objetivo

O fluxo responde à seguinte pergunta:

> As alterações realizadas no Pull Request estão cobertas pelos cenários de teste derivados dos requisitos?

A comparação é feita entre:

- o diff do código alterado no Pull Request;
- os cenários de teste Gherkin gerados a partir dos documentos de requisitos;
- os testes existentes no repositório que parecem relacionados aos arquivos alterados.

O documento enviado ao Fit Insight é o `.docx` criado a partir dos cenários `.feature`. Portanto, a análise compara o código alterado com os cenários de teste derivados dos requisitos, e não diretamente com o documento original de requisitos.

## Fluxo completo

### 1. Geração dos cenários de teste

O workflow executa o pipeline `all`:

```bash
python -m app.main --pipeline all
```

Esse pipeline:

1. lê os documentos presentes na pasta `requirements`;
2. envia os requisitos para o Fit Insight;
3. gera arquivos `.feature` contendo cenários Gherkin;
4. converte cada `.feature` em um arquivo `.docx`;
5. salva os arquivos gerados no diretório `featureflow-gherkin`.

O `.docx` é necessário porque a API do Fit Insight não aceita o upload de arquivos `.feature`.

### 2. Criação do diff do Pull Request

O workflow executa:

```bash
git diff origin/main...HEAD
```

O resultado é salvo em `pr.diff`. Esse arquivo contém as alterações realizadas no código do Pull Request.

O conteúdo de `pr.diff` é incluído diretamente no prompt enviado ao Fit Insight. Ele não é o arquivo enviado pela rota de upload.

### 3. Busca dos testes relacionados

O script identifica os arquivos alterados pelo Pull Request com:

```bash
git diff --name-only origin/main...HEAD
```

Para cada arquivo alterado, ele procura no repositório arquivos de teste, especificação ou feature cujo nome contenha o nome do arquivo alterado. O conteúdo desses arquivos é limitado a 15.000 caracteres por arquivo e incluído no prompt.

### 4. Montagem do prompt

O prompt instrui o Fit Insight a atuar como um arquiteto senior de QA e avaliar:

- o diff do Pull Request;
- os testes relacionados encontrados no repositório;
- os cenários de teste presentes no documento `.docx`.

O resultado esperado deve ser exclusivamente um JSON com:

```json
{
  "status": "PASS|FAIL",
  "issues": [
    {
      "file": "",
      "severity": "",
      "description": "",
      "recommendation": ""
    }
  ]
}
```

As análises procuram identificar, entre outros pontos:

- novas regras sem cobertura;
- alterações que invalidam testes existentes;
- regras novas não refletidas nos cenários;
- possíveis regressões.

### 5. Upload do documento `.docx`

Antes de chamar a rota de chat, o script localiza o documento gerado no diretório informado pela variável `OUTPUT_DIR`.

Ele exige exatamente um arquivo `.docx`:

```python
test_documents = sorted(output_dir.glob("*.docx"))
```

Se nenhum arquivo ou mais de um arquivo for encontrado, o fluxo termina com um erro explícito.

O upload é realizado pelo `FitInsightClient`:

```python
fit_insight_client.upload_file(test_document, test_filename)
```

Essa chamada utiliza `UPLOAD_ROUTE` e envia o documento como multipart/form-data. O nome do arquivo é enviado como `filename`.

O upload precisa terminar com sucesso antes que o chat seja iniciado.

### 6. Chamada da rota de chat

Após o upload, o script chama:

```python
fit_insight_client.send_chat_single_file(
    prompt=prompt,
    filename=test_filename,
)
```

Essa chamada utiliza `CHAT_ROUTE` e envia:

- o prompt com o diff do PR;
- o nome do arquivo `.docx` em `file_list`;
- o identificador do modelo;
- o timestamp;
- o tópico da solicitação.

O nome enviado em `file_list` deve ser o mesmo nome utilizado no upload. É essa associação que permite à API usar o documento enviado como contexto da análise.

### 7. Processamento da resposta

O script valida a resposta da API:

- o status HTTP deve ser `200`;
- o corpo da resposta não pode estar vazio;
- o corpo deve ser um JSON válido;
- o resultado deve ser uma string contendo o JSON esperado.

Em seguida, o resultado é salvo em `analysis-result.md`.

Se o status informado pelo Fit Insight for `FAIL`, o script:

- imprime cada problema como erro anotado no GitHub Actions;
- encerra o fluxo com uma exceção;
- faz o job da pipeline falhar.

Se o status for `PASS`, o script informa que nenhuma inconsistência foi detectada.

## Variáveis de ambiente

O fluxo utiliza:

| Variável | Finalidade |
| --- | --- |
| `FIT_INSIGHT_API_KEY` | Autenticação nas rotas do Fit Insight |
| `UPLOAD_ROUTE` | Rota usada para enviar o `.docx` |
| `CHAT_ROUTE` | Rota usada para enviar o prompt e solicitar a análise |
| `OUTPUT_DIR` | Diretório onde os arquivos `.feature`, `.docx` e `.steps.ts` são gerados |
| `DOCS_PATH` | Diretório contendo os documentos de requisitos |

## Resumo da sequência

```text
Documentos de requisitos
        |
        v
Pipeline all
        |
        +--> arquivos .feature
        |
        +--> arquivos .docx
                 |
                 v
          Upload do .docx
                 |
                 v
          CHAT_ROUTE com file_list
                 |
                 v
     Análise do diff + cenários
                 |
                 v
          Resultado PASS/FAIL
```

Em resumo, o Fit Insight recebe o documento `.docx` contendo os cenários de teste gerados a partir dos requisitos e compara esse conteúdo com o código alterado no Pull Request.
