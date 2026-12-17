"""Static checks of .github/workflows/build-installer.yml (Pass C: install
smoke job, release notes with the source commits, manual-test sign-off)."""
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "build-installer.yml"
SMOKE = ROOT / "tools" / "ci_install_smoke.ps1"


@pytest.fixture(scope="module")
def wf():
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def steps_text(job):
    return "\n".join(str(s.get("run", "")) + str(s.get("uses", "")) + str(s.get("name", ""))
                     for s in job["steps"])


def test_every_action_is_pinned_to_a_commit(wf):
    for name, job in wf["jobs"].items():
        for step in job["steps"]:
            if "uses" in step:
                assert re.fullmatch(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}", step["uses"]), (name, step["uses"])


def test_only_release_can_write(wf):
    assert wf["permissions"] == {"contents": "read"}
    for name, job in wf["jobs"].items():
        want = "write" if name == "release" else "read"
        assert job["permissions"] == {"contents": want}, name


def test_install_smoke_job(wf):
    job = wf["jobs"]["install-smoke"]
    assert job["needs"] == "build"
    runners = job["strategy"]["matrix"]["runner"]
    assert "windows-2022" in runners
    assert job["runs-on"] == "${{ matrix.runner }}"
    assert job["strategy"]["fail-fast"] is False
    assert "environment" not in job and "secrets" not in steps_text(job)
    uses = [s.get("uses", "") for s in job["steps"]]
    assert any(u.startswith("actions/download-artifact@") for u in uses)
    download = next(s for s in job["steps"] if s.get("uses", "").startswith("actions/download-artifact@"))
    assert download["with"]["name"] == "kaoke-typing-installer"
    checkout = next(s for s in job["steps"] if s.get("uses", "").startswith("actions/checkout@"))
    assert checkout["with"]["persist-credentials"] is False
    run = next(s["run"] for s in job["steps"] if "ci_install_smoke.ps1" in str(s.get("run", "")))
    assert "-ArtifactDir dist" in run
    # Logs are kept even when a check fails.
    up = next(s for s in job["steps"] if s.get("uses", "").startswith("actions/upload-artifact@"))
    assert up["if"] == "always()"


def test_release_needs_the_smoke_test_and_the_signoff(wf):
    rel = wf["jobs"]["release"]
    assert set(rel["needs"]) == {"build", "install-smoke"}
    names = [s.get("name", "") for s in rel["steps"]]
    signoff = names.index("Require the manual-test sign-off")
    for later in ("Sign the installer (EdDSA)", "Publish the release"):
        assert signoff < names.index(later)
    step = rel["steps"][signoff]
    assert "python tools/check_signoff.py --version $env:KAOKE_VERSION" in step["run"]
    assert "throw" in step["run"]
    # The build job also refuses a tag without one, before building.
    build = wf["jobs"]["build"]
    early = next(s for s in build["steps"] if "check_signoff.py" in str(s.get("run", "")))
    assert early["if"] == "github.ref_type == 'tag'"
    bnames = [s.get("name", "") for s in build["steps"]]
    assert bnames.index(early["name"]) < bnames.index("Build x86, x64, ARM and ARM64")


def test_release_notes_name_both_source_commits(wf):
    """L3: the notes come from make_release_notes.py with the tagged commit and
    the weasel submodule commit, and gh release create uses them."""
    rel = wf["jobs"]["release"]
    names = [s.get("name", "") for s in rel["steps"]]
    notes = rel["steps"][names.index("Release notes")]
    assert notes["env"]["COMMIT"] == "${{ github.sha }}"
    assert "git -C weasel rev-parse HEAD" in notes["run"]
    assert "tools/make_release_notes.py" in notes["run"]
    for arg in ("--commit $env:COMMIT", "--fork-commit $fork", "--librime-tag $env:LIBRIME_TAG"):
        assert arg in notes["run"]
    publish = rel["steps"][names.index("Publish the release")]
    assert names.index("Release notes") < names.index("Publish the release")
    assert '--notes-file "$env:RUNNER_TEMP\\release-notes.md"' in publish["run"]
    assert "--notes " not in publish["run"]
    checkout = next(s for s in rel["steps"] if s.get("uses", "").startswith("actions/checkout@"))
    assert checkout["with"]["submodules"] is True


def test_smoke_script_checks_what_the_risks_ask_for():
    """B4/T6/I2/T9/I5: the assertions are in the script (it runs on the runner)."""
    s = SMOKE.read_text(encoding="utf-8")
    for needle in (
        "{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}",            # TSF CLSID
        "{3B20938B-F624-47A1-B56B-490C9ADEAEB4}",            # Lao profile
        "0x00000454", "0x04090409",                          # LANGID, US substitute
        "GetSubstituteKeyboardLayout", "GetProfile",         # read through TSF
        "InprocServer32", "PendingFileRenameOperations",
        "kaoke*.dll.old.*", "SHA256SUMS", "InstallId",
        "New-ScheduledTaskPrincipal -UserId 'NT AUTHORITY\\SYSTEM'",
        "ci-smoke-marker.txt", "_?=",
        "Start-DllHolder", "0x04090454", "upgrade with kaoke.dll in use exits 3010 (I5)",
        "uninstall with kaoke.dll in use exits 3010 (I5)",
    ):
        assert needle in s, needle
    # Both accounts, and install + upgrade + uninstall in each round.
    assert "Invoke-Round 'admin'" in s and "Invoke-Round 'system'" in s
    for phase in ('"$Who/install"', '"$Who/upgrade"', '"$Who/uninstall"'):
        assert phase in s
    # No download, no PsExec.
    assert not re.search(r"Invoke-WebRequest|Invoke-RestMethod|WebClient|\bcurl\s|psexec|DownloadFile", s, re.I)
    # Runs in Windows PowerShell 5.1 too (the SYSTEM task): no 7-only operators.
    code = re.sub(r"(?m)#.*$", "", s)
    assert "??" not in code and "?." not in code.replace("'?.'", "")


def _function(script, name):
    """The PowerShell function `name`: from its header to the next one."""
    m = re.search(r"^function " + re.escape(name) + r"\b.*?(?=^function |\Z)", script, re.M | re.S)
    assert m, name
    return m.group(0)


def test_smoke_script_checks_one_server_per_session():
    """FIELD-4: concurrent plain starts leave exactly one serving server, and
    /restart replaces it. Runs after the admin install on both runners."""
    s = SMOKE.read_text(encoding="utf-8")
    assert re.search(r"\$id = Test-Installed \$Who \$code \$null\s+"
                     r"if \(\$Who -eq 'admin'\) \{ Test-SingleServer \}", s)
    single = _function(s, "Test-SingleServer")
    # Five start_service.bat at once, then 15 s, then exactly one server
    # (the same pid), the pipe exists and answers.
    launch = single.index("1..5 | ForEach-Object { Start-Process -FilePath $bat")
    wait = single.index("Start-Sleep -Seconds 15", launch)
    count = single.index("'exactly one KaokeServer 15 s after 5 concurrent start_service.bat'", wait)
    assert launch < wait < count
    assert "$after.Count -eq 1" in single
    assert "$after[0].Pid -eq $server.Pid" in single
    assert "Assert-That (Test-PipeExists $pipe) 'the pipe exists'" in single
    assert "'the pipe answers ECHO'" in single
    # /restart: one server afterwards, with a new pid.
    restart = single.index("-ArgumentList '/restart'")
    assert restart > count
    assert "Wait-OneServingServer 60 $server.Pid" in single[restart:]
    assert "$settled.Count -eq 1 -and $settled[0].Pid -eq $new.Pid" in single
    assert "Write-ServerDiagnostics" in single
    # Only this account's servers in this session count; the pipe name is
    # weasel::GetPipeName's.
    assert "$_.User -ieq $me -and $_.Session -eq $session" in _function(s, "Get-MyKaokeServers")
    assert 'KaokeTypingNamedPipe_${sid}_' in _function(s, "Get-KaokePipeName")
    echo = _function(s, "Test-PipeAnswers")
    assert "[uint32]0x8001" in echo  # WEASEL_IPC_ECHO = WM_APP + 1
    assert "New-Object byte[] 12" in echo  # sizeof(PipeMessage)
    assert "KaokeServer.log" in _function(s, "Write-ServerDiagnostics")
