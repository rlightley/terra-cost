from pathlib import Path

from terra_cost.terraform.loader import extract_resources, load_hcl_documents


def test_extract_resources_returns_provider_type_and_name(tmp_path: Path) -> None:
    file_path = tmp_path / "main.tf"
    file_path.write_text(
        'resource "aws_s3_bucket" "logs" {\n  bucket = "company-logs"\n}\n',
        encoding="utf-8",
    )

    documents = load_hcl_documents([file_path])
    resources = extract_resources(documents)

    assert len(resources) == 1
    assert resources[0].provider == "aws"
    assert resources[0].resource_type == "aws_s3_bucket"
    assert resources[0].name == "logs"
    assert resources[0].values["bucket"] == "company-logs"