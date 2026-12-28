"""Windows launcher workflow and path-script contracts.

These checks read the repository scripts. They do not run Windows, Docker
Desktop, or Niagara.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github" / "workflows" / "windows-launchers.yml").read_text(encoding="utf-8")
INVOKE = (ROOT / "toolchain" / "windows" / "Invoke-PyBog.ps1").read_text(encoding="utf-8")
PATHS = (ROOT / "toolchain" / "windows" / "Test-PyBogPaths.ps1").read_text(encoding="utf-8")


def test_accepted_diagnostic_exit_codes_do_not_fail_the_actions_step():
    """GitHub Actions reports a PowerShell step exit other than 1 as 1.

    A script that exits 2 after writing its report must be accepted, and the
    step must then exit 0. Otherwise the runner fails the job.
    """
    assert "exit 2" in (ROOT / "toolchain" / "windows" / "Test-PyBogEnvironment.ps1").read_text(
        encoding="utf-8"
    )
    blocks = WORKFLOW.split("      - name: ")
    checked = 0
    for block in blocks[1:]:
        if "$LASTEXITCODE" not in block and "$code" not in block:
            continue
        checked += 1
        body = block.strip().splitlines()
        assert body[-1].strip() == "exit 0", block.splitlines()[0]
    assert checked >= 4


def test_launcher_does_not_treat_a_leading_slash_as_an_inside_path():
    assert 'StartsWith("/")' not in INVOKE
    assert "/work" in INVOKE


def test_path_checks_cover_backslash_relative_paths_and_outside_inputs():
    assert r"models\Fan Enable.mo" in PATHS
    assert "outside" in PATHS.lower()
