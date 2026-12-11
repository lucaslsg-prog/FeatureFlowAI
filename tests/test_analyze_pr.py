import json
import runpy
from pathlib import Path


def test_analyze_pr_uploads_generated_docx_before_chat(
    mocker,
    monkeypatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("FIT_INSIGHT_API_KEY", "api-key")
    monkeypatch.setenv("UPLOAD_ROUTE", "https://example.com/upload")
    monkeypatch.setenv("CHAT_ROUTE", "https://example.com/chat")

    (tmp_path / "pr.diff").write_text("diff --git a/file.py b/file.py", encoding="utf-8")
    output_dir = tmp_path / "generated"
    output_dir.mkdir()
    test_document = output_dir / "requirements.docx"
    test_document.write_bytes(b"generated test document")
    monkeypatch.setenv("OUTPUT_DIR", str(output_dir))

    mocker.patch(
        "subprocess.check_output",
        return_value=b"file.py\n",
    )

    response = mocker.Mock(status_code=200, text='{"status":"PASS","issues":[]}')
    response.json.return_value = '{"status":"PASS","issues":[]}'

    fit_client = mocker.Mock()
    fit_client.upload_file.return_value = {"filename": "requirements.docx"}
    fit_client.send_chat_single_file.return_value = response

    client_class = mocker.patch(
        "integrations.fit_insight_client.FitInsightClient",
        return_value=fit_client,
    )

    runpy.run_path(
        str(Path(__file__).parents[1] / "scripts" / "analyze_pr.py"),
        run_name="__main__",
    )

    client_class.assert_called_once_with(
        api_key="api-key",
        upload_url="https://example.com/upload",
        chat_url="https://example.com/chat",
    )
    fit_client.upload_file.assert_called_once_with(
        test_document,
        "requirements.docx",
    )
    fit_client.send_chat_single_file.assert_called_once()

    chat_call = fit_client.send_chat_single_file.call_args
    assert chat_call.kwargs["filename"] == "requirements.docx"
    assert "DIFF:" in chat_call.kwargs["prompt"]

    result = json.loads((tmp_path / "analysis-result.md").read_text(encoding="utf-8"))
    assert result == {"status": "PASS", "issues": []}
