from pathlib import Path

from terra_cost.terraform.evaluator import evaluate_terraform_project
from terra_cost.terraform.loader import load_hcl_documents


def test_evaluator_resolves_vars_locals_modules_and_provider_config(tmp_path: Path) -> None:
    root = tmp_path
    module_dir = root / "modules" / "web"
    module_dir.mkdir(parents=True)

    (root / "main.tf").write_text(
        '''
provider "aws" {
  region = var.region
}

variable "region" {
  default = "us-east-1"
}

locals {
  env = "prod"
  name = "${local.env}-app"
}

module "web" {
  source = "./modules/web"
  instance_type = "t3.micro"
  location = var.region
}

resource "aws_instance" "app" {
  ami = "ami-123"
  instance_type = module.web.instance_type
  tags = { Name = local.name }
  availability_zone = "${var.region}a"
}
''',
        encoding="utf-8",
    )

    (module_dir / "main.tf").write_text(
        '''
variable "instance_type" {}
variable "location" {}

resource "aws_instance" "mod" {
  ami = "ami-456"
  instance_type = var.instance_type
  availability_zone = "${var.location}b"
}

output "instance_type" {
  value = var.instance_type
}
''',
        encoding="utf-8",
    )

    documents = load_hcl_documents([root / "main.tf", module_dir / "main.tf"])
    result = evaluate_terraform_project(root, documents)

    assert len(result.resources) == 2
    root_resource = next(resource for resource in result.resources if resource.name == "app")
    module_resource = next(resource for resource in result.resources if resource.name == "mod")
    assert root_resource.values["instance_type"] == "t3.micro"
    assert root_resource.values["tags"]["Name"] == "prod-app"
    assert root_resource.provider_config["region"] == "us-east-1"
    assert module_resource.values["availability_zone"] == "us-east-1b"
    assert module_resource.provider_config["region"] == "us-east-1"