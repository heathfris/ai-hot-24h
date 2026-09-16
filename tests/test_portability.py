from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_generator_is_inside_the_skill_and_has_no_original_machine_path():
    generator = ROOT / "scripts" / "generate_daily.py"
    assert generator.is_file()
    assert "SKILL_ROOT = pathlib.Path(__file__).resolve().parents[1]" in generator.read_text(encoding="utf-8")


def test_runner_resolves_generator_from_its_own_directory():
    runner = (ROOT / "scripts" / "run_daily.ps1").read_text(encoding="utf-8")
    assert r'$generator = Join-Path $skillRoot "scripts\generate_daily.py"' in runner
