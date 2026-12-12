from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_gitignore_protects_secrets_and_distributed_files() -> None:
    text = (ROOT / ".gitignore").read_text(encoding="utf-8")
    lines = {ln.strip() for ln in text.splitlines()}
    for required in (".env", "*.pptx", "output/", "data/cache/"):
        assert required in lines, f"{required} が .gitignore にありません"


def test_env_example_has_no_secret_values() -> None:
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    for line in text.splitlines():
        if "=" in line and line.split("=", 1)[0].endswith("_KEY"):
            assert line.split("=", 1)[1].strip() == ""
            