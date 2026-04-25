from pathlib import Path

from terra_cost.terraform.discovery import discover_terraform_files


def test_discover_terraform_files_ignores_hidden_tooling(tmp_path: Path) -> None:
    (tmp_path / "main.tf").write_text('resource "aws_s3_bucket" "logs" {}', encoding="utf-8")
    (tmp_path / ".terraform").mkdir()
    (tmp_path / ".terraform" / "generated.tf").write_text("", encoding="utf-8")

    paths = discover_terraform_files(tmp_path)

    assert paths == [tmp_path / "main.tf"]