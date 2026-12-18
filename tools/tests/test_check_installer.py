import pytest

import check_installer

GOOD = [
    "KaokeSetup.exe", "start_service.bat", "stop_service.bat", "kaoke.dll", "kaokex64.dll",
    "kaokeARM.dll", "kaokeARM64.dll", "kaokeARM64X.dll", "KaokeServer.exe", "KaokeDeployer.exe",
    "rime.dll", "WinSparkle.dll", "KaokeServer.exe", "KaokeDeployer.exe", "rime.dll",
    "WinSparkle.dll", "KaokeTable.html",
    "data/lao_karaoke.schema.yaml", "data/lao_karaoke.dict.yaml",
    "data/lao_karaoke_abbrev.schema.yaml", "data/lao_karaoke_abbrev.dict.yaml",
    "data/lao_karaoke_letters.schema.yaml", "data/lao_karaoke_letters.dict.yaml",
    "data/default.yaml", "data/key_bindings.yaml", "data/punctuation.yaml", "data/weasel.yaml",
    "data/lua/kaoke_space.lua",
    "data/licenses/LICENSE", "data/licenses/LICENSES.md", "data/licenses/licenses/Apache-2.0.txt",
    "data/licenses/third_party/NOTICE.txt", "data/licenses/third_party/librime-LICENSE.txt",
    "data/licenses/third_party/Boost-LICENSE_1_0.txt",
    "data/licenses/third_party/WinSparkle-COPYING.txt",
    "data/licenses/third_party/WinSparkle-expat-COPYING.txt",
    "data/licenses/third_party/rime-prelude-LICENSE.txt",
    "data/licenses/third_party/yaml-cpp-LICENSE.txt",
    "data/licenses/third_party/leveldb-LICENSE.txt",
    "data/licenses/third_party/glog-COPYING.txt",
    "data/licenses/third_party/marisa-trie-COPYING.txt",
    "data/licenses/third_party/OpenCC-LICENSE.txt",
    "data/licenses/third_party/RapidJSON-license.txt",
    "data/licenses/third_party/darts-clone-COPYING.txt",
    "data/licenses/third_party/librime-lua-LICENSE.txt",
    "data/licenses/third_party/Lua-LICENSE.txt",
    "data/licenses/third_party/librime-predict-LICENSE.txt",
    "data/licenses/third_party/wxWidgets-licence.txt",
    "data/licenses/third_party/OpenSSL-LICENSE.txt",
    "data/licenses/third_party/ed25519-license.txt",
]


def listing(paths):
    head = "Listing archive: x.exe\n\n--\nPath = x.exe\nType = Nsis\n\n----------\n"
    return head + "".join(f"Path = {p}\nSize = 1\n\n" for p in paths)


def test_read_listing_skips_the_archive_entry():
    assert check_installer.read_listing(listing(["a\\b.txt", "c.dll"])) == ["a\\b.txt", "c.dll"]


def test_complete_installer_passes():
    assert check_installer.check(GOOD) == []


@pytest.mark.parametrize("bad", [
    "kaoke.ime", "kaokeARM64X.ime", "weasel.dll", "WeaselServer.exe", "rime-install.bat",
    "curl.exe", "7z.exe", "data/default.custom.yaml", "data/opencc/t2s.json", "data/preview/a.png",
    "data/essay.txt", "data/.kaoke-prepare-data", "rime-work/x.yaml", "plum/rime-install",
    "rime.pdb", "data\\opencc\\TSCharacters.ocd2",
])
def test_forbidden_files_fail(bad):
    problems = check_installer.check(GOOD + [bad])
    assert problems and all(bad in p for p in problems)


@pytest.mark.parametrize("required", ["kaokeARM64X.dll", "kaokeARM.dll", "data/weasel.yaml",
                                      "data/licenses/third_party/Lua-LICENSE.txt",
                                      "data/licenses/third_party/OpenCC-LICENSE.txt",
                                      "data/licenses/third_party/Boost-LICENSE_1_0.txt",
                                      "data/lao_karaoke_letters.dict.yaml",
                                      "data/lao_karaoke_letters.schema.yaml",
                                      "KaokeTable.html"])
def test_missing_required_file_fails(required):
    paths = [p for p in GOOD if p != required]
    assert check_installer.check(paths) == [f"missing: {required.split('/')[-1].lower()}"]


def test_main(tmp_path):
    f = tmp_path / "l.txt"
    f.write_text(listing(GOOD), encoding="utf-8")
    assert check_installer.main([str(f)]) == 0
    f.write_text(listing(GOOD + ["kaoke.ime"]), encoding="utf-8")
    assert check_installer.main([str(f)]) == 1
    f.write_text("nothing", encoding="utf-8")
    assert check_installer.main([str(f)]) == 1


@pytest.mark.parametrize("bad", ["data/lua/rime.lua", "data/lua/other.lua", "data/rime.lua",
                                 "data/lua/Evil.LUA"])
def test_unexpected_lua_fails(bad):
    problems = check_installer.check(GOOD + [bad])
    assert problems and all(bad in p for p in problems)


@pytest.mark.parametrize("paths", [
    [p for p in GOOD if "kaoke_space" not in p],
    [p for p in GOOD if "kaoke_space" not in p] + ["data/kaoke_space.lua"],
    [p for p in GOOD if "kaoke_space" not in p] + ["other/lua/kaoke_space.lua"],
])
def test_lua_must_be_in_data_lua(paths):
    assert any("kaoke_space.lua" in p for p in check_installer.check(paths))


def test_lua_path_with_backslashes_and_case_passes():
    paths = [p for p in GOOD if "kaoke_space" not in p] + ["Data\\Lua\\Kaoke_Space.lua"]
    assert check_installer.check(paths) == []
