import subprocess
import sys
from pathlib import Path

from check_identity import scan

TOOL = Path(__file__).resolve().parent.parent / "check_identity.py"

CLSID = """// {A3F4CDED-B1E9-41EE-9CA6-7B4D0DE6CB0A}
static const GUID c_clsidTextService = {
    0xa3f4cded,
    0xb1e9,
    0x41ee,
    {0x9c, 0xa6, 0x7b, 0x4d, 0xd, 0xe6, 0xcb, 0xa}};
"""


def put(root, rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def names(findings):
    return sorted({f.pattern_name for f in findings})


def test_detects_legacy_pipe(tmp_path):
    put(tmp_path, "a.h", '#define P L"WeaselNamedPipe"\n')
    assert [f.pattern_name for f in scan(tmp_path, set())] == ["pipe"]


def test_detects_legacy_guid(tmp_path):
    put(tmp_path, "WeaselTSF/Globals.cpp", CLSID)
    found = scan(tmp_path, set())
    assert names(found) == ["clsid"]
    assert any(f.line == 2 for f in found)  # struct form starts on line 2


def test_guid_struct_is_case_and_whitespace_insensitive(tmp_path):
    text = "{0xA3F4CDED,0xB1E9 ,\n0x41EE,{0x9C,0xA6,0x7B,0x4D,0x0D,0xE6,0xCB,0x0A}}"
    put(tmp_path, "g.cpp", text)
    assert names(scan(tmp_path, set())) == ["clsid"]


def test_detects_dashed_guid_in_rc_and_nsi(tmp_path):
    put(tmp_path, "x.nsi", "!define G {3d02cab6-2b8e-4781-ba20-1c9267529467}\n")
    put(tmp_path, "y.rc", 'X "341F9E3A-B8AD-499D-936C-48701E329FB2"\n')
    assert names(scan(tmp_path, set())) == ["guid_langbar", "guid_profile"]


def test_other_weasel_guids_and_windows_guids(tmp_path):
    put(tmp_path, "g.cpp", "// {2AC87E79-3260-4B32-9DEA-F8390976C20B}\n"
                           "// {0BD899FC-A8F7-4B42-A96D-CEC7C50E0EAE}\n"
                           "// {2C77A81E-41CC-4178-A3A7-5F8A987568E6}\n")
    assert names(scan(tmp_path, set())) == ["guid_display_attr", "guid_ime_mode"]


def test_detects_registry_appdata_uninstall_and_name(tmp_path):
    put(tmp_path, "a.cpp", 'L"Software\\\\Rime\\\\Weasel"\n')
    put(tmp_path, "b.nsi", "WriteRegStr HKLM Software\\Rime\\Weasel x y\n"
                           "RMDir /r $APPDATA\\Rime\n"
                           "DeleteRegKey HKLM Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Weasel\n")
    put(tmp_path, "c.cpp", 'L"%AppData%\\\\Rime"\nL"WeaselIPCWindow"\n')
    put(tmp_path, "d.rc", 'VALUE "ProductName", "小狼毫"\n')
    assert names(scan(tmp_path, set())) == [
        "appdata_rime", "chinese_name", "ipc_window", "registry_rime", "uninstall_weasel"]


def test_detects_chinese_langid_only_in_registration_files(tmp_path):
    put(tmp_path, "WeaselSetup/imesetup.cpp", "LANGID l = hant ? 0x0404 : 0x0804;\n")
    put(tmp_path, "WeaselUI/x.cpp", "int a = 0x0804;\n")
    found = scan(tmp_path, set())
    assert {f.path.as_posix() for f in found} == {"WeaselSetup/imesetup.cpp"}
    assert names(found) == ["langid"]


def test_clean_tree_passes(tmp_path):
    put(tmp_path, "a.h", '#define P L"KaokeTypingNamedPipe"\n'
                         '#define W L"KaokeTypingIPCWindow_1.0"\n'
                         'L"Software\\\\KaokeTyping" 0x0454\n')
    put(tmp_path, "WeaselSetup/imesetup.cpp", "LANGID l = 0x0454;\n")
    assert scan(tmp_path, set()) == []


def test_skips_ctffunc_third_party_dirs_and_allowlist(tmp_path):
    bad = '#define P L"WeaselNamedPipe"\n'
    for rel in ["include/ctffunc.h", "librime/a.h", "boost/a.h", "test/a.cpp",
                "sub/test/a.cpp", "ok.h"]:
        put(tmp_path, rel, bad)
    assert [f.path.as_posix() for f in scan(tmp_path, set())] == ["ok.h"]
    assert scan(tmp_path, {"ok.h"}) == []


def test_only_scans_listed_extensions(tmp_path):
    put(tmp_path, "a.txt", "WeaselNamedPipe")
    put(tmp_path, "a.md", "WeaselNamedPipe")
    assert scan(tmp_path, set()) == []


def test_utf16_and_gbk_files_do_not_crash(tmp_path):
    (tmp_path / "u16.rc").write_bytes('X "WeaselNamedPipe"\n'.encode("utf-16"))
    (tmp_path / "gbk.cpp").write_bytes('// 小狼毫 WeaselIPCWindow\n'.encode("gbk"))
    assert "pipe" in names(scan(tmp_path, set()))
    assert "ipc_window" in names(scan(tmp_path, set()))


def test_findings_sorted_and_relative(tmp_path):
    put(tmp_path, "b.h", 'WeaselNamedPipe\nWeaselIPCWindow\n')
    put(tmp_path, "a.h", 'WeaselNamedPipe\n')
    found = scan(tmp_path, set())
    assert [(f.path.as_posix(), f.line, f.pattern_name) for f in found] == [
        ("a.h", 1, "pipe"), ("b.h", 1, "pipe"), ("b.h", 2, "ipc_window")]


def run_cli(*args):
    return subprocess.run([sys.executable, str(TOOL), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8")


def test_cli_exit_code(tmp_path):
    bad = tmp_path / "bad"
    good = tmp_path / "good"
    put(bad, "a.h", 'WeaselNamedPipe\n')
    put(good, "a.h", 'KaokeTypingNamedPipe\n')
    r = run_cli(bad)
    assert r.returncode == 1 and "pipe" in r.stdout and "a.h" in r.stdout
    assert run_cli(good).returncode == 0
    assert run_cli(bad, "--allow", "a.h").returncode == 0


def test_cli_skips_missing_root(tmp_path):
    good = tmp_path / "good"
    put(good, "a.h", "x\n")
    r = run_cli(good, tmp_path / "installer")
    assert r.returncode == 0
    assert "skip" in (r.stdout + r.stderr).lower()


def test_langid_profile_string_form(tmp_path):
    put(tmp_path, "WeaselSetup/imesetup.cpp", 'L"0804:{AAAA}"\n')
    assert names(scan(tmp_path, set())) == ["langid"]


def test_langid_makelangid_chinese_forms(tmp_path):
    # Globals.h / LanguageBar.cpp spelled the Chinese profiles with MAKELANGID,
    # which the hex-only pattern could not see (Task 3 review).
    put(tmp_path, "WeaselTSF/Globals.h",
        "#define TEXTSERVICE_LANGID_HANS \\\n"
        "  MAKELANGID(LANG_CHINESE, SUBLANG_CHINESE_SIMPLIFIED)\n")
    put(tmp_path, "WeaselTSF/LanguageBar.cpp",
        "return MAKELANGID(LANG_CHINESE,SUBLANG_CHINESE_HONGKONG);\n")
    put(tmp_path, "WeaselTSF/Register.cpp", "LANGID l = SUBLANG_CHINESE_MACAU;\n")
    found = scan(tmp_path, set())
    assert names(found) == ["langid"]
    assert sorted((f.path.as_posix(), f.line) for f in found) == [
        ("WeaselTSF/Globals.h", 2), ("WeaselTSF/LanguageBar.cpp", 1),
        ("WeaselTSF/Register.cpp", 1)]


def test_langid_other_chinese_hex_forms(tmp_path):
    put(tmp_path, "WeaselSetup/imesetup.cpp",
        "a = 0x0C04; b = 0x1004; c = 0x1404;\n"
        'L"0c04:{AAAA}" L"1404:{AAAA}"\n')
    found = scan(tmp_path, set())
    assert [f.line for f in found] == [1, 2]
    assert names(found) == ["langid"]


def test_langid_lang_chinese_simplified_traditional_symbols(tmp_path):
    # winnt.h aliases: LANG_CHINESE_SIMPLIFIED / LANG_CHINESE_TRADITIONAL.
    put(tmp_path, "WeaselTSF/Globals.h",
        "#define A MAKELANGID(LANG_CHINESE_SIMPLIFIED, SUBLANG_DEFAULT)\n"
        "#define B MAKELANGID(LANG_CHINESE_TRADITIONAL, SUBLANG_DEFAULT)\n")
    found = scan(tmp_path, set())
    assert names(found) == ["langid"]
    assert [f.line for f in found] == [1, 2]


def test_langid_short_and_long_hex_forms(tmp_path):
    put(tmp_path, "WeaselSetup/imesetup.cpp",
        "a = 0x804;\nb = 0x00000804;\nc = 0x404;\nd = 0xC04;\ne = 0x00001404;\n")
    found = scan(tmp_path, set())
    assert names(found) == ["langid"]
    assert [f.line for f in found] == [1, 2, 3, 4, 5]


def test_langid_decimal_forms(tmp_path):
    put(tmp_path, "WeaselTSF/Register.cpp",
        "a = 2052;\nb = 1028;\nc = 3076;\nd = 4100;\ne = 5124;\n")
    found = scan(tmp_path, set())
    assert names(found) == ["langid"]
    assert [f.line for f in found] == [1, 2, 3, 4, 5]


def test_langid_hkl_strings(tmp_path):
    put(tmp_path, "WeaselSetup/imesetup.cpp",
        'L"00000804"\nL"E0200804"\n"00000404"\n')
    found = scan(tmp_path, set())
    assert names(found) == ["langid"]
    assert [f.line for f in found] == [1, 2, 3]


def test_langid_applies_to_the_installer_script(tmp_path):
    put(tmp_path, "kaoke.nsi", 'VIAddVersionKey /LANG=2052 "ProductName" "x"\n')
    assert names(scan(tmp_path, set())) == ["langid"]


def test_langid_no_false_positives_on_near_misses(tmp_path):
    put(tmp_path, "WeaselSetup/imesetup.cpp",
        "LANGID lang_id = 0x0454;\n"
        'L"00000454" L"0454:{AAAA}"\n'
        "int n = 20520; int m = 10280; x = 0x8040; y = 0x18040;\n"
        "WCHAR buf[1024]; z = 0x0809; w = LANG_CHINESEISH;\n")
    assert scan(tmp_path, set()) == []


def test_langid_lao_registration_passes(tmp_path):
    put(tmp_path, "WeaselTSF/Globals.h",
        "#define TEXTSERVICE_LANGID MAKELANGID(LANG_LAO, SUBLANG_LAO_LAO)\n")
    put(tmp_path, "WeaselSetup/imesetup.cpp",
        "LANGID lang_id = 0x0454;\n"
        'L"0454:{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}"\n')
    put(tmp_path, "WeaselTSF/LanguageBar.cpp", "return TEXTSERVICE_LANGID;\n")
    put(tmp_path, "WeaselTSF/Register.cpp", "register_profile(TEXTSERVICE_LANGID, NULL, TRUE);\n")
    assert scan(tmp_path, set()) == []


def test_langid_chinese_ui_text_elsewhere_is_not_flagged(tmp_path):
    # UI-language selection outside the registration files stays allowed.
    put(tmp_path, "include/WeaselUtility.h",
        "return MAKELANGID(LANG_CHINESE, SUBLANG_CHINESE_SIMPLIFIED);\n")
    put(tmp_path, "WeaselSetup/WeaselSetup.rc",
        "LANGUAGE LANG_CHINESE, SUBLANG_CHINESE_SIMPLIFIED\n")
    assert scan(tmp_path, set()) == []


def test_cli_reports_missing_language_bar_file(tmp_path):
    put(tmp_path, "weasel.sln", "")
    for rel in ("WeaselSetup/imesetup.cpp", "include/KaokeUser.h", "WeaselTSF/Globals.h",
                "WeaselTSF/Register.cpp"):
        put(tmp_path, rel, "\n")
    r = run_cli(tmp_path)
    assert r.returncode == 1
    assert "WeaselTSF/LanguageBar.cpp:0: [missing_file]" in r.stdout


def test_detects_process_wide_names(tmp_path):
    put(tmp_path, "a.cpp",
        'CreateMutex(NULL, TRUE, L"WeaselDeployerMutex");\n'
        'CreateMutex(NULL, TRUE, L"WeaselDeployerExclusiveMutex");\n'
        'std::wstring n = L"(WEASEL)Furandoru-Sukaretto-";\n'
        '#define WEASEL_SERVICE_NAME L"WeaselInputService"\n'
        'return L"WeaselUIClass";\n'
        'return L"Weasel";\n')
    put(tmp_path, "b.h", '#define WEASEL_CODE_NAME "Weasel"\n')
    put(tmp_path, "c.nsi",
        'WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Run" '
        '"WeaselServer" "$INSTDIR\\WeaselServer.exe"\n')
    assert names(scan(tmp_path, set())) == [
        "binary_exe", "code_name", "display_name", "mutex", "run_value", "server_mutex",
        "service_name", "window_class"]


def test_kaoke_process_wide_names_are_clean(tmp_path):
    put(tmp_path, "a.cpp",
        'L"KaokeTypingDeployerMutex" L"(KAOKE)x" L"KaokeTypingInputService" '
        'L"KaokeTypingUIClass" L"Kaoke Typing"\n')
    put(tmp_path, "b.h", '#define WEASEL_CODE_NAME "KaokeTyping"\n')
    put(tmp_path, "c.nsi", 'WriteRegStr HKLM "...\\Run" "KaokeTypingServer" "x"\n')
    assert scan(tmp_path, set()) == []


def test_cli_fails_when_registration_file_missing_in_weasel_tree(tmp_path):
    put(tmp_path, "weasel.sln", "")
    r = run_cli(tmp_path)
    assert r.returncode == 1 and "missing_file" in r.stdout


def test_detects_legacy_binary_names(tmp_path):
    put(tmp_path, "a.cpp", 'L"\\\\..\\\\weasel.dll"\nL"WeaselServer.exe"\n')
    put(tmp_path, "b.nsi", 'File "weaselx64.dll"\nFile "weaselARM64X.dll"\nFile "WeaselDeployer.exe"\n')
    put(tmp_path, "c.bat", "copy WeaselSetup.exe x\ncopy WEASEL.DLL y\n")
    assert names(scan(tmp_path, set())) == ["binary_dll", "binary_exe"]
    assert len([f for f in scan(tmp_path, set()) if f.pattern_name == "binary_dll"]) == 4


def test_detects_wer_key(tmp_path):
    put(tmp_path, "i.cpp", 'L"...\\\\Windows Error Reporting\\\\LocalDumps\\\\WeaselServer.exe"\n')
    assert "wer_key" in names(scan(tmp_path, set()))


def test_detects_msbuild_target_and_project_names(tmp_path):
    put(tmp_path, "W.vcxproj", "<TargetName>weasel$(Platform)</TargetName>\n"
                               "<ProjectName>WeaselSetup</ProjectName>\n"
                               "<OutputFile>$(SolutionDir)output\\weasel$(Platform)$(TargetExt)</OutputFile>\n")
    put(tmp_path, "w.props", "<TargetName>weasel</TargetName>\n")
    found = scan(tmp_path, set())
    assert names(found) == ["binary_dll", "project_name", "target_name"]
    assert {f.path.name for f in found} == {"W.vcxproj", "w.props"}


def test_kaoke_binary_names_are_clean(tmp_path):
    put(tmp_path, "a.cpp", 'L"kaoke.dll" "kaokex64.dll" "kaokeARM64X.dll" '
                           '"KaokeServer.exe" "KaokeDeployer.exe" "KaokeSetup.exe"\n')
    put(tmp_path, "W.vcxproj", "<TargetName>kaoke$(Platform)</TargetName>\n")
    assert scan(tmp_path, set()) == []


def test_run_value_batch_form(tmp_path):
    put(tmp_path, "install.bat", 'reg add "HKLM\\Software\\Microsoft\\Windows\\CurrentVersion\\Run" '
                                 '/v WeaselServer /t REG_SZ /d x /f\n')
    assert names(scan(tmp_path, set())) == ["run_value"]


# --- Plan 2 Task 3 additions -------------------------------------------------

def vcxproj(configs, *, ctype="Application", props="", link=""):
    """Minimal MSBuild project: one Configuration group per config, an
    unconditional `props` group and a `link` OutputFile per config."""
    items = "".join(
        f'<ProjectConfiguration Include="{c}"><Configuration>{c.split("|")[0]}'
        f'</Configuration><Platform>{c.split("|")[1]}</Platform></ProjectConfiguration>'
        for c in configs)
    groups = "".join(
        f"<PropertyGroup Condition=\"'$(Configuration)|$(Platform)'=='{c}'\" "
        f'Label="Configuration"><ConfigurationType>{ctype}</ConfigurationType>'
        f"</PropertyGroup>" for c in configs)
    links = "".join(
        f"<ItemDefinitionGroup Condition=\"'$(Configuration)|$(Platform)'=='{c}'\">"
        f"<Link><OutputFile>{link}</OutputFile></Link></ItemDefinitionGroup>"
        for c in configs) if link else ""
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<Project DefaultTargets="Build" ToolsVersion="17.0" '
            'xmlns="http://schemas.microsoft.com/developer/msbuild/2003">\n'
            f'<ItemGroup Label="ProjectConfigurations">{items}</ItemGroup>\n'
            f"{groups}\n<PropertyGroup>{props}</PropertyGroup>\n{links}\n</Project>\n")


CFGS = ["Release|Win32", "Release|x64"]


def test_build_output_exe_named_after_weasel_project(tmp_path):
    put(tmp_path, "WeaselServer/WeaselServer.vcxproj",
        "﻿" + vcxproj(CFGS, link="$(SolutionDir)\\output\\$(ProjectName).exe"))
    found = scan(tmp_path, set())
    assert names(found) == ["build_output"]
    assert "WeaselServer.exe" in found[0].text


def test_build_output_default_name_without_output_file(tmp_path):
    put(tmp_path, "WeaselDeployer/WeaselDeployer.vcxproj", vcxproj(CFGS))
    found = scan(tmp_path, set())
    assert names(found) == ["build_output"]
    assert "WeaselDeployer.exe" in found[0].text


def test_build_output_target_name_renames_exe(tmp_path):
    put(tmp_path, "WeaselServer/WeaselServer.vcxproj",
        vcxproj(CFGS, props="<TargetName>KaokeServer</TargetName>",
                link="$(SolutionDir)\\output\\$(TargetName).exe"))
    put(tmp_path, "WeaselSetup/WeaselSetup.vcxproj",
        vcxproj(CFGS, props="<ProjectName>KaokeSetup</ProjectName>",
                link="$(SolutionDir)output\\$(ProjectName)$(TargetExt)"))
    assert scan(tmp_path, set()) == []


def test_build_output_output_file_overrides_target_name(tmp_path):
    # TargetName alone is not enough: the linker writes <OutputFile>.
    put(tmp_path, "WeaselServer/WeaselServer.vcxproj",
        vcxproj(CFGS, props="<TargetName>KaokeServer</TargetName>",
                link="$(SolutionDir)\\output\\$(ProjectName).exe"))
    assert names(scan(tmp_path, set())) == ["build_output"]


def test_build_output_target_name_missing_in_one_configuration(tmp_path):
    text = vcxproj(CFGS).replace(
        "<PropertyGroup></PropertyGroup>",
        "<PropertyGroup Condition=\"'$(Configuration)|$(Platform)'=='Release|x64'\">"
        "<TargetName>KaokeDeployer</TargetName></PropertyGroup>")
    put(tmp_path, "WeaselDeployer/WeaselDeployer.vcxproj", text)
    found = scan(tmp_path, set())
    assert names(found) == ["build_output"]
    assert "Release|Win32" in found[0].text and "Release|x64" not in found[0].text


def test_build_output_dll_platform_names_and_static_libs(tmp_path):
    put(tmp_path, "WeaselTSF/WeaselTSF.vcxproj",
        vcxproj(["Release|ARM64"], ctype="DynamicLibrary",
                props="<TargetName>kaoke$(Platform)</TargetName>"))
    put(tmp_path, "WeaselIPC/WeaselIPC.vcxproj", vcxproj(CFGS, ctype="StaticLibrary"))
    assert scan(tmp_path, set()) == []
    put(tmp_path, "WeaselIME/WeaselIME.vcxproj",
        vcxproj(["Release|ARM64"], ctype="DynamicLibrary",
                props="<TargetName>kaoke$(Platform)</TargetName><TargetExt>.ime</TargetExt>",
                link="$(SolutionDir)output\\weasel$(Platform)$(TargetExt)"))
    found = [f for f in scan(tmp_path, set()) if f.pattern_name == "build_output"]
    assert len(found) == 1 and "weaselARM64.ime" in found[0].text


def test_root_namespace(tmp_path):
    put(tmp_path, "a.vcxproj", "<RootNamespace>WeaselServer</RootNamespace>\n"
                               "<RootNamespace>WeaselIME</RootNamespace>\n")
    found = scan(tmp_path, set())
    assert [(f.pattern_name, f.line) for f in found] == [("root_namespace", 1)]


def test_sln_and_def_files_are_scanned(tmp_path):
    put(tmp_path, "w.sln", 'Project("{8BC9}") = "WeaselServer", "WeaselServer.exe"\n')
    put(tmp_path, "arm64x_wrapper/WeaselTSF_x64.def",
        "EXPORTS\n\tDllGetClassObject = weaselx64.dll.DllGetClassObject\n")
    put(tmp_path, "arm64x_wrapper/WeaselTSF_arm64.def",
        "EXPORTS\n\tDllGetClassObject = kaokeARM64.dll.DllGetClassObject\n")
    found = scan(tmp_path, set())
    assert {(f.path.name, f.pattern_name) for f in found} == {
        ("w.sln", "binary_exe"), ("WeaselTSF_x64.def", "binary_dll")}


def test_system32_file_stems_and_arm32_dll(tmp_path):
    put(tmp_path, "imesetup.cpp",
        'std::wstring srcFileName = L"weasel";\n'
        'std::wstring d = std::wstring(path) + L"\\\\weasel" + ext;\n'
        'srcPath = std::wstring(drive) + dir + L"weaselARM64X" + ext;\n'
        '#define FILE_NAME "weaselARM.dll"\n')
    found = scan(tmp_path, set())
    assert [(f.line, f.pattern_name) for f in found] == [
        (1, "binary_stem"), (2, "binary_stem"), (3, "binary_stem"), (4, "binary_dll")]
    put(tmp_path, "imesetup.cpp",
        'L"kaoke" L"\\\\kaoke" L"kaokeARM64X" "kaokeARM.dll" '
        'config_open("weasel") L"Weasel Display"\n')
    assert scan(tmp_path, set()) == []


def test_wow64_registry_and_log_dir(tmp_path):
    put(tmp_path, "a.cpp", 'L"Software\\\\WOW6432Node\\\\Rime\\\\Weasel"\n'
                           'ExpandEnvironmentStringsW(L"%TEMP%\\\\rime.weasel", p, n);\n')
    put(tmp_path, "b.ps1", '$r = "HKLM:\\SOFTWARE\\WOW6432Node\\Rime\\Weasel"\n')
    assert [(f.path.name, f.pattern_name) for f in scan(tmp_path, set())] == [
        ("a.cpp", "registry_rime"), ("a.cpp", "log_dir"), ("b.ps1", "registry_rime")]
    put(tmp_path, "a.cpp", 'L"Software\\\\WOW6432Node\\\\KaokeTyping"\n'
                           'L"%TEMP%\\\\rime.kaoke" app_name = "rime.weasel";\n')
    put(tmp_path, "b.ps1", '"HKLM:\\SOFTWARE\\WOW6432Node\\KaokeTyping"\n')
    assert scan(tmp_path, set()) == []


def test_scan_skip_patterns(tmp_path):
    put(tmp_path, "WeaselSetup/imesetup.cpp", "LANGID l = 0x0804; L\"WeaselNamedPipe\"\n")
    assert names(scan(tmp_path, set(), frozenset({"langid"}))) == ["pipe"]
    put(tmp_path, "WeaselServer/WeaselServer.vcxproj", vcxproj(CFGS))
    assert "build_output" not in names(scan(tmp_path, set(), frozenset({"build_output"})))


def test_cli_allow_file_is_per_root_with_comments(tmp_path):
    weasel = tmp_path / "weasel"
    other = tmp_path / "installer"
    put(weasel, "output/install.nsi", "WeaselNamedPipe\n")
    put(other, "output/install.nsi", "WeaselNamedPipe\n")
    allow = put(tmp_path, "allow.txt",
                "# upstream installer, not shipped\n"
                "weasel/output/install.nsi   # trailing comment\n\n")
    r = run_cli(weasel, "--allow-file", allow)
    assert r.returncode == 0, r.stdout
    assert "allowlisted: " in r.stdout
    # The entry names the weasel root only; the same path elsewhere still fails.
    r = run_cli(weasel, other, "--allow-file", allow)
    assert r.returncode == 1 and "installer/output/install.nsi" in r.stdout


def test_cli_allow_file_warns_on_stale_entry(tmp_path):
    weasel = tmp_path / "weasel"
    put(weasel, "a.h", "ok\n")
    allow = put(tmp_path, "allow.txt", "weasel/output/gone.nsi\n")
    r = run_cli(weasel, "--allow-file", allow)
    assert r.returncode == 0 and "stale" in r.stdout


def test_cli_skip_pattern(tmp_path):
    root = tmp_path / "weasel"
    put(root, "WeaselSetup/imesetup.cpp", "LANGID l = hant ? 0x0404 : 0x0804;\n")
    assert run_cli(root).returncode == 1
    r = run_cli(root, "--skip-pattern", "langid")
    assert r.returncode == 0 and "skipped" in r.stdout
    r = run_cli(root, "--skip-pattern", "nope")
    assert r.returncode == 2 and "unknown" in r.stderr


def test_repo_allow_file_only_lists_unshipped_upstream_files():
    allow = Path(__file__).resolve().parents[2] / "tools" / "identity_allow.txt"
    from check_identity import read_allow_file
    assert sorted(read_allow_file(allow)) == sorted([
        # upstream installer, replaced by installer/kaoke.nsi (Task 6)
        "weasel/output/install.nsi", "weasel/output/install.bat",
        "weasel/output/uninstall.bat", "weasel/output/rime-install-config.bat",
        # xmake build path, unsupported for Kaoke (CI uses build.bat)
        "weasel/xbuild.bat", "weasel/WeaselTSF/xmake.lua", "weasel/WeaselIME/xmake.lua",
        "weasel/WeaselServer/xmake.lua", "weasel/WeaselDeployer/xmake.lua",
        "weasel/WeaselSetup/xmake.lua"])


def test_lua_files_are_scanned(tmp_path):
    put(tmp_path, "WeaselTSF/xmake.lua", 'fname = "weaselx64.dll"\n')
    put(tmp_path, "WeaselServer/xmake.lua",
        'os.cp(path.join(target:targetdir(), "WeaselServer.exe"), "$(projectdir)/output")\n')
    put(tmp_path, "ok/xmake.lua", 'fname = "kaokex64.dll"\n')
    assert {(f.path.as_posix(), f.pattern_name) for f in scan(tmp_path, set())} == {
        ("WeaselTSF/xmake.lua", "binary_dll"), ("WeaselServer/xmake.lua", "binary_exe")}


def test_language_list_header_is_a_registration_file(tmp_path):
    """include/KaokeUser.h holds the InstallLayoutOrTip entry: a Chinese
    profile string there is flagged, and the file must exist in a fork tree."""
    put(tmp_path, "include/KaokeUser.h",
        '#define E L"0804:{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}"\n')
    found = scan(tmp_path, set())
    assert [f.path.as_posix() for f in found] == ["include/KaokeUser.h"]
    assert names(found) == ["langid"]
    put(tmp_path, "include/KaokeUser.h",
        '#define E L"0454:{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}"\n')
    assert scan(tmp_path, set()) == []
    put(tmp_path, "weasel.sln", "")
    for rel in ("WeaselSetup/imesetup.cpp", "WeaselTSF/Globals.h",
                "WeaselTSF/Register.cpp", "WeaselTSF/LanguageBar.cpp"):
        put(tmp_path, rel, "\n")
    (tmp_path / "include" / "KaokeUser.h").unlink()
    r = run_cli(tmp_path)
    assert r.returncode == 1
    assert "include/KaokeUser.h:0: [missing_file]" in r.stdout
