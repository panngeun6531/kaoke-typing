<#
.SYNOPSIS
  Install smoke test for the Kaoke Typing installer on a CI runner
  (.github/workflows/build-installer.yml, job install-smoke; risks B4, T6,
  I2, I5 and T9 in the plan-2 risk register).

.DESCRIPTION
  Needs an elevated shell on a throw-away Windows machine: it really installs
  and uninstalls Kaoke Typing. Never run it on a computer you use.

  1. Checks the build artifact: exactly the installer and SHA256SUMS, and the
     installer's SHA-256 matches its SHA256SUMS line.
  2. As this (admin) account: silent install, checks, silent upgrade
     (install again), checks; then, while another process has
     System32\kaoke.dll loaded, a silent upgrade and the silent uninstall
     (both must exit 3010 and leave the old DLL for the restart, I5), checks.
  3. As SYSTEM (a scheduled task, as Intune/SCCM run a Win32 app): install,
     upgrade and uninstall with nothing in use (exit 0), checks.

  FIELD-4 (after the admin install): one KaokeServer per user and session.
  A server is started and must serve (its pipe answers ECHO); then five
  start_service.bat run at once, and 15 s later exactly one server (the
  same pid) runs and its pipe exists and answers; then KaokeServer.exe
  /restart leaves exactly one server, with a new pid, that serves.
  KaokeServer.log is copied to the log folder.

  After each install: exit code 0 or 3010; files in Program Files\KaokeTyping
  and kaoke*.dll in the system folders; the TSF TIP and its Lao (0x0454)
  language profile; the profile's substitute keyboard layout is US
  (0x04090409), read through TSF (ITfInputProcessorProfileSubstituteLayout and
  ITfInputProcessorProfileMgr::GetProfile) and from the registry, and, for
  the admin, the keyboard layout a thread gets when the profile is activated
  (0x04090454: Lao language on the US layout, FIELD-1); each CLSID
  InprocServer32 points to an existing file; InstallId; uninstall entry. An
  upgrade keeps InstallId and returns 3010 exactly when a system-folder DLL
  was in use (a kaoke*.dll.old.* copy is left for the restart, I5).

  After each uninstall: no TIP or CLSID key (both registry views), no
  kaoke*.dll* in the system folders and no Program Files\KaokeTyping, except
  files a restart will delete (PendingFileRenameOperations; reported, and the
  exit code must then be 3010), no HKLM\SOFTWARE\KaokeTyping, and the marker
  file in %AppData%\KaokeTyping is untouched (user data is kept).

  Every check is printed as PASS/FAIL/INFO with its value, written to
  <LogDir>\smoke.log (plus registry dumps) and to the job summary. Exit code 1
  if any check failed.

.EXAMPLE
  ./tools/ci_install_smoke.ps1 -ArtifactDir dist -LogDir $env:RUNNER_TEMP\smoke-logs
#>
[CmdletBinding(DefaultParameterSetName = 'Smoke')]
param(
  # Folder with kaoke-typing-<version>-installer.exe and SHA256SUMS only.
  [Parameter(ParameterSetName = 'Smoke', Mandatory = $true)]
  [string] $ArtifactDir,
  [Parameter(ParameterSetName = 'Smoke')]
  [ValidateSet('admin', 'system', 'all')]
  [string] $As = 'all',
  [Parameter(ParameterSetName = 'Smoke')]
  [string] $LogDir = (Join-Path ([IO.Path]::GetTempPath()) 'kaoke-smoke-logs'),

  # Internal (the SYSTEM scheduled task): run one program, wait for it and
  # write its exit code and the account it ran as to -ResultFile (JSON).
  [Parameter(ParameterSetName = 'Exec', Mandatory = $true)]
  [string] $ExecFile,
  [Parameter(ParameterSetName = 'Exec')]
  [string] $ExecArgsBase64 = '',
  [Parameter(ParameterSetName = 'Exec', Mandatory = $true)]
  [string] $ResultFile,

  # Internal (FIELD-1 probe): activate the Kaoke profile in this process
  # (a child powershell.exe -STA) and write what TSF then reports to
  # -ProbeResultFile (JSON).
  [Parameter(ParameterSetName = 'Probe', Mandatory = $true)]
  [string] $ProbeResultFile
)

$ErrorActionPreference = 'Stop'

# Must work in Windows PowerShell 5.1 (the SYSTEM task runs powershell.exe)
# and in PowerShell 7 (the CI step): no ?:, ??, or other 7-only syntax.

function Invoke-Program([string] $File, [string] $Arguments, [int] $TimeoutSec = 900) {
  # Not Start-Process -Wait: that also waits for the processes the installer
  # leaves running (KaokeServer.exe).
  $psi = New-Object System.Diagnostics.ProcessStartInfo
  $psi.FileName = $File
  $psi.Arguments = $Arguments
  $psi.UseShellExecute = $true
  $p = [System.Diagnostics.Process]::Start($psi)
  if (-not $p.WaitForExit($TimeoutSec * 1000)) {
    try { $p.Kill() } catch { }
    throw "$File $Arguments did not finish in $TimeoutSec s (a window may be waiting for input)"
  }
  return $p.ExitCode
}

if ($PSCmdlet.ParameterSetName -eq 'Exec') {
  $result = @{ exitCode = $null; error = $null; user = $null; sessionId = $null }
  try {
    $result.user = [Security.Principal.WindowsIdentity]::GetCurrent().Name
    $result.sessionId = [Diagnostics.Process]::GetCurrentProcess().SessionId
    $arguments = ''
    if ($ExecArgsBase64) { $arguments = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($ExecArgsBase64)) }
    $result.exitCode = Invoke-Program $ExecFile $arguments
  } catch {
    $result.error = "$_"
  }
  $tmp = "$ResultFile.tmp"
  [IO.File]::WriteAllText($tmp, (ConvertTo-Json $result -Compress))
  Move-Item -Force $tmp $ResultFile
  exit 0
}

if ($PSCmdlet.ParameterSetName -eq 'Probe') {
  $result = @{ report = $null; error = $null }
  try {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Text;

public static class KaokeSmokeProbe {
  [DllImport("user32.dll")]
  static extern IntPtr GetKeyboardLayout(uint thread);

  [StructLayout(LayoutKind.Sequential)]
  public struct PROFILE {
    public uint dwProfileType; public ushort langid; public Guid clsid; public Guid guidProfile;
    public Guid catid; public IntPtr hklSubstitute; public uint dwCaps; public IntPtr hkl; public uint dwFlags;
  }

  [ComImport, Guid("aa80e801-2021-11d2-93e0-0060b067b86e"),
   InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface ITfThreadMgr {
    [PreserveSig] int Activate(out uint ptid);
    [PreserveSig] int Deactivate();
  }

  [ComImport, Guid("71c6e74c-0f28-11d8-a82a-00065b84435c"),
   InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface ITfInputProcessorProfileMgr {
    [PreserveSig] int ActivateProfile(uint dwProfileType, ushort langid, ref Guid clsid,
                                      ref Guid guidProfile, IntPtr hkl, uint dwFlags);
    [PreserveSig] int DeactivateProfile_NotUsed();
    [PreserveSig] int GetProfile_NotUsed();
    [PreserveSig] int EnumProfiles_NotUsed();
    [PreserveSig] int ReleaseInputProcessor_NotUsed();
    [PreserveSig] int RegisterProfile_NotUsed();
    [PreserveSig] int UnregisterProfile_NotUsed();
    [PreserveSig] int GetActiveProfile(ref Guid catid, out PROFILE profile);
  }

  public static string Run(Guid clsid, ushort langid, Guid profile) {
    StringBuilder sb = new StringBuilder();
    sb.AppendFormat("thread HKL before 0x{0:X8}; ", GetKeyboardLayout(0).ToInt64());
    ITfThreadMgr tm = (ITfThreadMgr)Activator.CreateInstance(
        Type.GetTypeFromCLSID(new Guid("529a9e6b-6587-4f23-ab9e-9c7d683e3c50")));
    uint tid;
    sb.AppendFormat("ITfThreadMgr::Activate hr=0x{0:X8}; ", tm.Activate(out tid));
    ITfInputProcessorProfileMgr mgr = (ITfInputProcessorProfileMgr)Activator.CreateInstance(
        Type.GetTypeFromCLSID(new Guid("33C53A50-F456-4884-B049-85FD643ECFED")));
    // TF_PROFILETYPE_INPUTPROCESSOR, TF_IPPMF_FORPROCESS
    int hr = mgr.ActivateProfile(1, langid, ref clsid, ref profile, IntPtr.Zero, 0x10000000);
    sb.AppendFormat("ActivateProfile hr=0x{0:X8}; ", hr);
    Guid keyboard = new Guid("34745C63-B2F0-4784-8B67-5E12C8701A31");  // GUID_TFCAT_TIP_KEYBOARD
    PROFILE p;
    hr = mgr.GetActiveProfile(ref keyboard, out p);
    sb.AppendFormat("GetActiveProfile hr=0x{0:X8} type={1} langid=0x{2:X4} clsid={3:B} hkl=0x{4:X8} " +
                    "hklSubstitute=0x{5:X8} flags=0x{6:X}; ",
                    hr, p.dwProfileType, p.langid, p.clsid, p.hkl.ToInt64(), p.hklSubstitute.ToInt64(), p.dwFlags);
    sb.AppendFormat("thread HKL after 0x{0:X8}", GetKeyboardLayout(0).ToInt64());
    tm.Deactivate();
    return sb.ToString();
  }
}
'@
    $result.report = [KaokeSmokeProbe]::Run([guid]'{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}', [uint16]0x0454,
                                            [guid]'{3B20938B-F624-47A1-B56B-490C9ADEAEB4}')
  } catch {
    $result.error = "$_"
  }
  $tmp = "$ProbeResultFile.tmp"
  [IO.File]::WriteAllText($tmp, (ConvertTo-Json $result -Compress))
  Move-Item -Force $tmp $ProbeResultFile
  exit 0
}

#---------------------------------------------------------------------------
# Identity (docs/identity.md)

$Clsid = '{BCE10CA4-3B61-4005-93F9-B6C972C7C62E}'
$ProfileGuid = '{3B20938B-F624-47A1-B56B-490C9ADEAEB4}'
$LangId = 0x0454
$LangKey = '0x00000454'
$UsHkl = 0x04090409
$TipPath = "SOFTWARE\Microsoft\CTF\TIP\$Clsid"
$ProfilePath = "$TipPath\LanguageProfile\$LangKey\$ProfileGuid"
$ClsidPath = "SOFTWARE\Classes\CLSID\$Clsid"
$KaokeKey = 'SOFTWARE\KaokeTyping'
$UninstKey = 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\KaokeTyping'
$StartMenuDir = Join-Path $env:ProgramData 'Microsoft\Windows\Start Menu\Programs\Kaoke Typing'
$RunKey = 'SOFTWARE\Microsoft\Windows\CurrentVersion\Run'
$LanguageListEntry = "0454:$Clsid$ProfileGuid"
$Windir = $env:SystemRoot
$SystemProfileData = Join-Path $Windir 'System32\config\systemprofile\AppData\Roaming\KaokeTyping'

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

public static class KaokeSmokeNative {
  [DllImport("kernel32.dll", SetLastError = true)]
  static extern bool IsWow64Process2(IntPtr process, out ushort processMachine, out ushort nativeMachine);
  [DllImport("kernel32.dll")]
  static extern IntPtr GetCurrentProcess();

  // IMAGE_FILE_MACHINE_*: 0x8664 x64, 0xAA64 ARM64, 0x014C x86; 0 unknown.
  public static ushort NativeMachine() {
    ushort p, n;
    try {
      if (!IsWow64Process2(GetCurrentProcess(), out p, out n)) return 0;
    } catch (EntryPointNotFoundException) { return 0; }
    return n;
  }

  [StructLayout(LayoutKind.Sequential)]
  public struct TF_INPUTPROCESSORPROFILE {
    public uint dwProfileType;
    public ushort langid;
    public Guid clsid;
    public Guid guidProfile;
    public Guid catid;
    public IntPtr hklSubstitute;
    public uint dwCaps;
    public IntPtr hkl;
    public uint dwFlags;
  }

  [ComImport, Guid("71c6e74c-0f28-11d8-a82a-00065b84435c"),
   InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface ITfInputProcessorProfileMgr {
    [PreserveSig] int ActivateProfile_NotUsed();
    [PreserveSig] int DeactivateProfile_NotUsed();
    [PreserveSig] int GetProfile(uint dwProfileType, ushort langid, ref Guid clsid,
                                 ref Guid guidProfile, IntPtr hkl,
                                 out TF_INPUTPROCESSORPROFILE pProfile);
  }

  [ComImport, Guid("4fd67194-1002-4513-bff2-c0ddf6258552"),
   InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface ITfInputProcessorProfileSubstituteLayout {
    [PreserveSig] int GetSubstituteKeyboardLayout(ref Guid rclsid, ushort langid,
                                                  ref Guid guidProfile, out IntPtr phKL);
  }

  static object CreateProfiles() {
    // CLSID_TF_InputProcessorProfiles
    Type t = Type.GetTypeFromCLSID(new Guid("33C53A50-F456-4884-B049-85FD643ECFED"));
    return Activator.CreateInstance(t);
  }

  // TF_PROFILETYPE_INPUTPROCESSOR = 1. Returns the HRESULT.
  public static int GetProfile(Guid clsid, ushort langid, Guid profile,
                               out TF_INPUTPROCESSORPROFILE result) {
    object o = CreateProfiles();
    try {
      return ((ITfInputProcessorProfileMgr)o).GetProfile(1, langid, ref clsid, ref profile,
                                                          IntPtr.Zero, out result);
    } finally { Marshal.ReleaseComObject(o); }
  }

  public static int GetSubstitute(Guid clsid, ushort langid, Guid profile, out long hkl) {
    object o = CreateProfiles();
    try {
      IntPtr h;
      int hr = ((ITfInputProcessorProfileSubstituteLayout)o).GetSubstituteKeyboardLayout(
          ref clsid, langid, ref profile, out h);
      hkl = h.ToInt64();
      return hr;
    } finally { Marshal.ReleaseComObject(o); }
  }
}
'@

#---------------------------------------------------------------------------
# Reporting

New-Item -ItemType Directory -Force $LogDir | Out-Null
$LogFile = Join-Path $LogDir 'smoke.log'
Set-Content -Encoding utf8 $LogFile "Kaoke Typing install smoke test, $(Get-Date -Format o)"
$script:Failures = New-Object System.Collections.Generic.List[string]
$script:Rows = New-Object System.Collections.Generic.List[string]
$script:Phase = 'setup'

function Write-Log([string] $Line) {
  Write-Host $Line
  Add-Content -Encoding utf8 $LogFile $Line
}

function Add-Result([string] $Status, [string] $Check, [string] $Value) {
  $line = '{0,-4} [{1}] {2}: {3}' -f $Status, $script:Phase, $Check, $Value
  if ($Status -eq 'FAIL') {
    $script:Failures.Add($line)
    if ($env:GITHUB_ACTIONS) { Write-Host "::error title=install smoke ($script:Phase)::${Check}: $Value" }
  }
  Write-Log $line
  $script:Rows.Add(('| {0} | {1} | {2} | {3} |' -f $Status, $script:Phase, $Check, ($Value -replace '\|', '/')))
}

function Assert-That([bool] $Condition, [string] $Check, [string] $Value) {
  if ($Condition) { Add-Result 'PASS' $Check $Value } else { Add-Result 'FAIL' $Check $Value }
}

function Write-Info([string] $Check, [string] $Value) { Add-Result 'INFO' $Check $Value }

#---------------------------------------------------------------------------
# Registry (explicit 64-/32-bit views, whatever this process's bitness)

function Open-Hklm([string] $View) {
  $v = [Microsoft.Win32.RegistryView]::Registry64
  if ($View -eq '32') { $v = [Microsoft.Win32.RegistryView]::Registry32 }
  return [Microsoft.Win32.RegistryKey]::OpenBaseKey([Microsoft.Win32.RegistryHive]::LocalMachine, $v)
}

function Test-HklmKey([string] $View, [string] $Path) {
  $base = Open-Hklm $View
  try {
    $k = $base.OpenSubKey($Path)
    if ($k) { $k.Close(); return $true }
    return $false
  } finally { $base.Close() }
}

function Get-HklmValue([string] $View, [string] $Path, [string] $Name) {
  $base = Open-Hklm $View
  try {
    $k = $base.OpenSubKey($Path)
    if (-not $k) { return $null }
    try { return $k.GetValue($Name, $null, [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames) }
    finally { $k.Close() }
  } finally { $base.Close() }
}

function Format-RegValue($Key, [string] $Name) {
  $kind = $Key.GetValueKind($Name)
  $v = $Key.GetValue($Name, $null, [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
  switch ($kind) {
    'DWord' { return ('0x{0:X8} (REG_DWORD)' -f [int]$v) }  # X8 of an Int32 is its two's complement
    'QWord' { return ('0x{0:X16} (REG_QWORD)' -f [uint64]$v) }
    'Binary' { return ((($v | ForEach-Object { '{0:X2}' -f $_ }) -join ' ') + ' (REG_BINARY)') }
    'MultiString' { return ('[' + ($v -join '; ') + '] (REG_MULTI_SZ)') }
    default { return "$v ($kind)" }
  }
}

# Every key and value under HKLM\<Path> in one view, for the log.
function Get-RegistryDump([string] $View, [string] $Path) {
  $lines = New-Object System.Collections.Generic.List[string]
  $base = Open-Hklm $View
  try {
    $walk = {
      param($key, $name)
      $lines.Add("[HKLM\$name] (view $View)")
      foreach ($vn in $key.GetValueNames()) {
        $label = $vn
        if ($vn -eq '') { $label = '(Default)' }
        $lines.Add("  $label = $(Format-RegValue $key $vn)")
      }
      foreach ($sub in $key.GetSubKeyNames()) {
        $sk = $key.OpenSubKey($sub)
        if ($sk) { & $walk $sk "$name\$sub"; $sk.Close() }
      }
    }
    $k = $base.OpenSubKey($Path)
    if ($k) { & $walk $k $Path; $k.Close() } else { $lines.Add("[HKLM\$Path] (view $View): not present") }
  } finally { $base.Close() }
  return $lines
}

function Save-RegistryDump([string] $Name) {
  $file = Join-Path $LogDir "registry-$Name.txt"
  $all = @()
  foreach ($view in '64', '32') {
    foreach ($p in $TipPath, $ClsidPath, $KaokeKey, $UninstKey) { $all += Get-RegistryDump $view $p }
  }
  Set-Content -Encoding utf8 $file $all
  Write-Log "registry dump: $file"
  return $all
}

#---------------------------------------------------------------------------
# Machine

$NativeMachine = [KaokeSmokeNative]::NativeMachine()
$IsArm64 = $NativeMachine -eq 0xAA64
$Is64BitOs = [Environment]::Is64BitOperatingSystem
# The installer's folder: Program Files (64-bit Windows x64 and Windows 11
# ARM64) or Program Files (x86) otherwise (installer/kaoke.nsi .onInit).
$ProgramFiles64 = $env:ProgramW6432
if (-not $ProgramFiles64) { $ProgramFiles64 = $env:ProgramFiles }
$InstallDir = Join-Path $ProgramFiles64 'KaokeTyping'
$OsBuild = [Environment]::OSVersion.Version.ToString()
try {
  $cv = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
  $OsBuild = "$($cv.ProductName) $($cv.DisplayVersion) build $($cv.CurrentBuild).$($cv.UBR)"
} catch { }
if ($IsArm64) {
  $build = [int]([Environment]::OSVersion.Version.Build)
  if ($build -lt 22000) { $InstallDir = Join-Path ${env:ProgramFiles(x86)} 'KaokeTyping' }
}

# The system folders and the kaoke DLLs that must be in each after install.
function Get-SystemDllExpectation {
  $list = @()
  $sys32 = Join-Path $Windir 'System32'
  $wow64 = Join-Path $Windir 'SysWOW64'
  $arm32 = Join-Path $Windir 'SysArm32'
  if (-not $Is64BitOs) {
    $list += @{ Dir = $sys32; Files = @('kaoke.dll') }
  } elseif ($IsArm64) {
    $list += @{ Dir = $sys32; Files = @('kaoke.dll', 'kaokex64.dll', 'kaokeARM64.dll') }
    $list += @{ Dir = $wow64; Files = @('kaoke.dll') }
    if (Test-Path $arm32) { $list += @{ Dir = $arm32; Files = @('kaoke.dll') } }
  } else {
    $list += @{ Dir = $sys32; Files = @('kaoke.dll') }
    $list += @{ Dir = $wow64; Files = @('kaoke.dll') }
  }
  return $list
}

function Get-SystemDirs {
  return @('System32', 'SysWOW64', 'SysArm32') | ForEach-Object { Join-Path $Windir $_ } | Where-Object { Test-Path $_ }
}

# Our files left in the system folders (kaoke*.dll, kaoke*.dll.old.N).
function Get-KaokeSystemFiles([string] $Pattern = 'kaoke*.dll*') {
  $found = @()
  foreach ($d in Get-SystemDirs) {
    $found += @(Get-ChildItem -LiteralPath $d -Filter $Pattern -Force -File -ErrorAction SilentlyContinue)
  }
  return $found
}

# Files a restart will delete or rename (lower-case full paths).
# Windows keeps them in PendingFileRenameOperations and, on newer builds,
# also PendingFileRenameOperations2 (pairs: source, destination; empty
# destination = delete).
$PendingValueNames = @('PendingFileRenameOperations', 'PendingFileRenameOperations2')
function Get-PendingRenames {
  $set = @{}
  $sm = Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager' -ErrorAction SilentlyContinue
  foreach ($name in $PendingValueNames) {
    $v = @($sm.$name)
    for ($i = 0; $i -lt $v.Count; $i += 2) {
      if (-not $v[$i]) { continue }
      # e.g. '\??\C:\Windows\System32\kaoke.dll.old.0', or with a flags
      # prefix: '*1\??\C:\...' (seen on Server 2022 and Windows 11).
      $src = ($v[$i] -replace '^\*\d+', '' -replace '^\\\?\?\\', '').ToLowerInvariant()
      $dst = ''
      if ($i + 1 -lt $v.Count) { $dst = $v[$i + 1] }
      $set[$src] = $dst
    }
  }
  return $set
}

# The raw values, for the log (what Windows will do at the restart).
function Write-PendingRenames {
  $sm = Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager' -ErrorAction SilentlyContinue
  foreach ($name in $PendingValueNames) {
    $v = @($sm.$name)
    $kaoke = @($v | Where-Object { $_ -match 'kaoke' })
    Write-Info "$name (entries mentioning kaoke, of $($v.Count))" $(if ($kaoke) { ($kaoke | ForEach-Object { "'$_'" }) -join ' ' } else { 'none' })
  }
}

function Get-KaokeServers {
  return @(Get-CimInstance Win32_Process -Filter "Name = 'KaokeServer.exe'" -ErrorAction SilentlyContinue | ForEach-Object {
      $owner = Invoke-CimMethod -InputObject $_ -MethodName GetOwner -ErrorAction SilentlyContinue
      [pscustomobject]@{ Pid = $_.ProcessId; User = "$($owner.Domain)\$($owner.User)"; Session = $_.SessionId }
    })
}

# This account's servers in this session (FIELD-4 counts only these).
function Get-MyKaokeServers {
  $me = [Security.Principal.WindowsIdentity]::GetCurrent().Name
  $session = [Diagnostics.Process]::GetCurrentProcess().SessionId
  return @(Get-KaokeServers | Where-Object { $_.User -ieq $me -and $_.Session -eq $session })
}

# \\.\pipe\KaokeTypingNamedPipe_<user SID>_<session id> (weasel::GetPipeName),
# without the \\.\pipe\ prefix.
function Get-KaokePipeName {
  $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
  return "KaokeTypingNamedPipe_${sid}_$([Diagnostics.Process]::GetCurrentProcess().SessionId)"
}

function Test-PipeExists([string] $Name) {
  $found = $false
  try {
    $found = @([IO.Directory]::GetFiles('\\.\pipe\') | Where-Object { $_ -ieq "\\.\pipe\$Name" }).Count -gt 0
  } catch { }
  if (-not $found) { $found = Test-Path -LiteralPath "\\.\pipe\$Name" }
  return $found
}

# Sends WEASEL_IPC_ECHO (WM_APP + 1) as a 12-byte PipeMessage and waits up to
# 5 s for the reply: proves the server's listener runs (RIME initialized).
# Returns '' on success, else what went wrong.
function Test-PipeAnswers([string] $Name) {
  $c = New-Object System.IO.Pipes.NamedPipeClientStream('.', $Name, [System.IO.Pipes.PipeDirection]::InOut,
    [System.IO.Pipes.PipeOptions]::Asynchronous, [System.Security.Principal.TokenImpersonationLevel]::Identification)
  try {
    $c.Connect(5000)
    $c.ReadMode = [System.IO.Pipes.PipeTransmissionMode]::Message
    $msg = New-Object byte[] 12
    [BitConverter]::GetBytes([uint32]0x8001).CopyTo($msg, 0)
    $c.Write($msg, 0, $msg.Length)
    $c.Flush()
    $buf = New-Object byte[] 65536
    $read = $c.ReadAsync($buf, 0, $buf.Length)
    if (-not $read.Wait(5000)) { return 'no reply within 5 s' }
    if ($read.Result -lt 4) { return "reply of $($read.Result) bytes" }
    return ''
  } catch {
    return "$_"
  } finally {
    $c.Dispose()
  }
}

# Waits up to $TimeoutSec for exactly one server of this account (and, with
# $NotPid, one whose pid differs) whose pipe exists and answers.
function Wait-OneServingServer([int] $TimeoutSec, [int] $NotPid = 0) {
  $pipe = Get-KaokePipeName
  $deadline = (Get-Date).AddSeconds($TimeoutSec)
  do {
    $s = @(Get-MyKaokeServers)
    if ($s.Count -eq 1 -and $s[0].Pid -ne $NotPid -and (Test-PipeExists $pipe) -and (Test-PipeAnswers $pipe) -eq '') {
      return $s[0]
    }
    Start-Sleep -Milliseconds 500
  } while ((Get-Date) -lt $deadline)
  return $null
}

function Write-ServerDiagnostics {
  $dir = Join-Path $env:TEMP 'rime.kaoke'
  $log = Join-Path $dir 'KaokeServer.log'
  if (Test-Path -LiteralPath $log) {
    Copy-Item -LiteralPath $log -Destination (Join-Path $LogDir "KaokeServer-$($script:Phase -replace '[\\/]', '-').log") -Force
    foreach ($line in @(Get-Content -LiteralPath $log | Select-Object -Last 40)) { Write-Log "  KaokeServer.log: $line" }
  } else {
    Write-Log "  no $log"
  }
  $rime = @(Get-ChildItem -LiteralPath $dir -Filter 'rime.weasel.*' -File -ErrorAction SilentlyContinue)
  Write-Log "  $($rime.Count) RIME log file(s) in $dir"
}

# FIELD-4: one KaokeServer per user and session. A plain start (what every
# app's start_service.bat runs) must leave a running server alone; only
# KaokeServer.exe /restart replaces it. Before the fix, each start shut the
# running server down, so concurrent starts after sign-in left none serving.
function Test-SingleServer {
  $script:Phase = 'admin/single-server'
  $exe = Join-Path $InstallDir 'KaokeServer.exe'
  $bat = Join-Path $InstallDir 'start_service.bat'
  $pipe = Get-KaokePipeName
  $lua = $null
  try { $lua = (Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System' -ErrorAction Stop).EnableLUA } catch { }
  $label = ''
  try { $label = ((whoami /groups /fo csv | ConvertFrom-Csv) | Where-Object { $_.'Group Name' -like 'Mandatory Label\*' }).'Group Name' } catch { }
  Write-Info 'token' "EnableLUA=$lua; $label; pipe \\.\pipe\$pipe"

  $first = @(Get-MyKaokeServers)
  Write-Info 'KaokeServer.exe of this account before' $(if ($first) { ($first | ForEach-Object { "pid $($_.Pid)" }) -join ', ' } else { 'none; starting one' })
  if ($first.Count -eq 0) { Start-Process -FilePath $exe -WorkingDirectory $InstallDir }
  $server = Wait-OneServingServer 90
  Assert-That ($null -ne $server) 'a started KaokeServer serves (one process, pipe answers ECHO)' $(if ($server) { "pid $($server.Pid)" } else { "servers: $((@(Get-MyKaokeServers) | ForEach-Object { $_.Pid }) -join ', '); pipe exists $(Test-PipeExists $pipe); $(Test-PipeAnswers $pipe)" })
  if (-not $server) { Write-ServerDiagnostics; return }

  # Five plain starts at once, as five apps' IMEs would.
  $launched = @(1..5 | ForEach-Object { Start-Process -FilePath $bat -WorkingDirectory $InstallDir -WindowStyle Hidden -PassThru })
  Write-Info 'start_service.bat launched concurrently' "$($launched.Count) (pids $(($launched | ForEach-Object { $_.Id }) -join ', '))"
  Start-Sleep -Seconds 15
  $after = @(Get-MyKaokeServers)
  Assert-That ($after.Count -eq 1) 'exactly one KaokeServer 15 s after 5 concurrent start_service.bat' "$($after.Count): $(($after | ForEach-Object { "pid $($_.Pid)" }) -join ', ')"
  Assert-That ($after.Count -eq 1 -and $after[0].Pid -eq $server.Pid) 'the running server was not replaced by the plain starts' "before pid $($server.Pid), after $(($after | ForEach-Object { $_.Pid }) -join ', ')"
  Assert-That (Test-PipeExists $pipe) 'the pipe exists' "\\.\pipe\$pipe"
  $answer = Test-PipeAnswers $pipe
  Assert-That ($answer -eq '') 'the pipe answers ECHO' $(if ($answer) { $answer } else { 'reply received' })

  # An explicit /restart replaces it: one server afterwards, a new pid.
  Start-Process -FilePath $exe -ArgumentList '/restart' -WorkingDirectory $InstallDir
  $new = Wait-OneServingServer 60 $server.Pid
  Assert-That ($null -ne $new) 'KaokeServer.exe /restart: one server afterwards, with a new pid, and it serves' $(if ($new) { "pid $($server.Pid) -> $($new.Pid)" } else { "servers: $((@(Get-MyKaokeServers) | ForEach-Object { $_.Pid }) -join ', ')" })
  if ($new) {
    Start-Sleep -Seconds 5
    $settled = @(Get-MyKaokeServers)
    Assert-That ($settled.Count -eq 1 -and $settled[0].Pid -eq $new.Pid) 'still exactly that one server 5 s after /restart' (($settled | ForEach-Object { "pid $($_.Pid)" }) -join ', ')
  }
  Write-ServerDiagnostics

  # Leave no server behind for the next phase (the installer stops it too).
  foreach ($s in Get-MyKaokeServers) { Stop-Process -Id $s.Pid -Force -ErrorAction SilentlyContinue }
}

# Plan 4 Task 5: KaokeDeployer.exe's settings actions (/kaoke-suggest,
# /kaoke-select-key, /kaoke-add-phrase) on the installed copy, as this user.
# The user's own two files (and their .bak) are moved aside first and put
# back afterwards. Nothing of the files' contents goes into the log (R11).
# The Lao text is built from code points: this script stays ASCII, so
# Windows PowerShell 5.1 (the SYSTEM task) parses it the same way.
function ConvertFrom-CodePoints([int[]] $CodePoints) {
  return -join ($CodePoints | ForEach-Object { [char]$_ })
}

function Read-Utf8([string] $Path) {
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $null }
  return [IO.File]::ReadAllText($Path, (New-Object Text.UTF8Encoding $false))
}

function Write-Utf8([string] $Path, [string] $Text) {
  [IO.File]::WriteAllText($Path, $Text, (New-Object Text.UTF8Encoding $false))
}

function Test-SettingsActions {
  $script:Phase = 'admin/settings'
  $deployer = Join-Path $InstallDir 'KaokeDeployer.exe'
  $userDir = Join-Path $env:APPDATA 'KaokeTyping'
  $custom = Join-Path $userDir 'lao_karaoke.custom.yaml'
  $phrase = Join-Path $userDir 'lao_karaoke_custom_phrase.txt'
  $schema = Join-Path $userDir 'build\lao_karaoke.schema.yaml'
  $aside = Join-Path ([IO.Path]::GetTempPath()) "kaoke-smoke-aside-$([guid]::NewGuid())"
  $out = Join-Path ([IO.Path]::GetTempPath()) "kaoke-smoke-suggest-$([guid]::NewGuid()).txt"
  $khoiHakJao = ConvertFrom-CodePoints @(0x0E82, 0x0EC9, 0x0EAD, 0x0E8D, 0x0EAE, 0x0EB1, 0x0E81, 0x0EC0, 0x0E88, 0x0EBB, 0x0EC9, 0x0EB2)
  $sabaidiLai = ConvertFrom-CodePoints @(0x0EAA, 0x0EB0, 0x0E9A, 0x0EB2, 0x0E8D, 0x0E94, 0x0EB5, 0x0EAB, 0x0EBC, 0x0EB2, 0x0E8D)
  $khoi = ConvertFrom-CodePoints @(0x0E82, 0x0EC9, 0x0EAD, 0x0E8D)
  $jao = ConvertFrom-CodePoints @(0x0EC0, 0x0E88, 0x0EBB, 0x0EC9, 0x0EB2)
  $mine = @($custom, $phrase, "$custom.bak", "$phrase.bak")

  New-Item -ItemType Directory -Force $userDir, $aside | Out-Null
  $moved = @()
  $asideDone = $false
  try {
    # Inside the try: whatever moved before a failure is put back below.
    foreach ($f in $mine) {
      if (Test-Path -LiteralPath $f) {
        Move-Item -LiteralPath $f -Destination (Join-Path $aside (Split-Path $f -Leaf))
        $moved += $f
      }
    }
    Write-Info "user files moved aside ($userDir)" "$($moved.Count)"
    $asideDone = $true

    # 1. Suggestions: the first line is the primary one. No deploy.
    foreach ($case in @(@($khoiHakJao, 'khj'), @($sabaidiLai, 'sbdl'))) {
      Remove-Item -LiteralPath $out -Force -ErrorAction SilentlyContinue
      $code = Invoke-Program $deployer "/kaoke-suggest $($case[0]) `"$out`"" 300
      $text = Read-Utf8 $out
      $first = ''
      if ($null -ne $text) { $first = ($text -split "`n")[0] }
      Assert-That ($code -eq 0 -and $first -ceq $case[1]) "/kaoke-suggest exits 0 and its first line is $($case[1])" "exit $code, first line '$first'"
    }
    $bytes = $null
    if (Test-Path -LiteralPath $out) { $bytes = [IO.File]::ReadAllBytes($out) }
    Assert-That ($null -ne $bytes -and -not ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF)) '/kaoke-suggest writes UTF-8 without BOM' $(if ($bytes) { "$($bytes.Length) bytes" } else { 'no file' })

    # 2. Enter on a hand-written file: the hand text plus the managed lines.
    $hand = "# my note`npatch:`n  `"menu/page_size`": 7`n"
    $enter = "# my note`npatch:`n" +
             "  `"engine/processors/@before 1`": lua_processor@*kaoke_space  # kaoke-settings`n" +
             "  `"menu/page_size`": 7`n" +
             "  `"key_binder/bindings/+`":`n" +
             "    - { when: has_menu, accept: Return, send: Shift+space }  # kaoke-settings`n" +
             "    - { when: has_menu, accept: KP_Enter, send: Shift+space }  # kaoke-settings`n"
    Write-Utf8 $custom $hand
    $code = Invoke-Program $deployer '/kaoke-select-key enter' 300
    Assert-That ($code -eq 0) '/kaoke-select-key enter exits 0' "exit $code"
    Assert-That ((Read-Utf8 $custom) -ceq $enter) 'the custom file is the hand text plus the managed Enter lines' "$((Get-Item -LiteralPath $custom -ErrorAction SilentlyContinue).Length) bytes"
    Assert-That ((Read-Utf8 "$custom.bak") -ceq $hand) '.bak is the hand text' "$custom.bak"
    Assert-That (-not (Test-Path -LiteralPath "$custom.tmp")) 'no .tmp left' "$custom.tmp"
    $built = Read-Utf8 $schema
    Assert-That ($null -ne $built -and $built.Contains('lua_processor@*kaoke_space') -and $built.Contains('page_size: 7')) 'build schema has lua_processor@*kaoke_space and page_size: 7' "$schema"

    # 3. Back to Space: the hand text byte for byte, no lua_processor.
    $code = Invoke-Program $deployer '/kaoke-select-key space' 300
    Assert-That ($code -eq 0) '/kaoke-select-key space exits 0' "exit $code"
    $now = $null
    if (Test-Path -LiteralPath $custom) { $now = [IO.File]::ReadAllBytes($custom) }
    $want = (New-Object Text.UTF8Encoding $false).GetBytes($hand)
    Assert-That ($null -ne $now -and [Convert]::ToBase64String($now) -ceq [Convert]::ToBase64String($want)) 'the custom file is the hand text byte for byte' "$(if ($now) { $now.Length } else { 'no file' }) bytes, want $($want.Length)"
    $built = Read-Utf8 $schema
    Assert-That ($null -ne $built -and -not $built.Contains('lua_processor')) 'build schema has no lua_processor' "$schema"

    # 4. Add a phrase.
    $code = Invoke-Program $deployer "/kaoke-add-phrase khj $khoiHakJao" 300
    Assert-That ($code -eq 0) '/kaoke-add-phrase khj <full word> exits 0' "exit $code"
    $lines = @()
    $text = Read-Utf8 $phrase
    if ($null -ne $text) { $lines = @($text -split "`r?`n") }
    Assert-That ($lines -ccontains "$khoiHakJao`tkhj") 'the phrase file has the line <full word><TAB>khj' "$($lines.Count) line(s)"

    # 5. Invalid input: exit 4, the file unchanged.
    $before = Read-Utf8 $phrase
    $code = Invoke-Program $deployer "/kaoke-add-phrase KHJ $khoi" 300
    Assert-That ($code -eq 4) '/kaoke-add-phrase with an upper-case short word exits 4' "exit $code"
    $code = Invoke-Program $deployer "/kaoke-add-phrase khj `"$khoi`t$jao`"" 300
    Assert-That ($code -eq 4) '/kaoke-add-phrase with a tab in the full word exits 4' "exit $code"
    Assert-That ((Read-Utf8 $phrase) -ceq $before) 'the phrase file is unchanged by the invalid input' "$phrase"

    # 6. A file the editor cannot read: exit 3, unchanged.
    $flow = "patch: {`"menu/page_size`": 7}`n"
    Write-Utf8 $custom $flow
    $code = Invoke-Program $deployer '/kaoke-select-key enter' 300
    Assert-That ($code -eq 3) '/kaoke-select-key enter on a flow-style file exits 3' "exit $code"
    Assert-That ((Read-Utf8 $custom) -ceq $flow) 'the flow-style file is unchanged' "$custom"

    # 7. The Lua processor the Enter mode loads is installed.
    $luaFile = Join-Path $InstallDir 'data\lua\kaoke_space.lua'
    Assert-That (Test-Path -LiteralPath $luaFile -PathType Leaf) 'data\lua\kaoke_space.lua is installed' "$luaFile"
  } finally {
    Remove-Item -LiteralPath $out -Force -ErrorAction SilentlyContinue
    # The test's own files exist only once every user file is aside; before
    # that, a file still in place is the user's and is left alone.
    if ($asideDone) {
      foreach ($f in $mine + @("$custom.tmp", "$phrase.tmp")) {
        Remove-Item -LiteralPath $f -Force -ErrorAction SilentlyContinue
      }
    }
    # Each file on its own: one that cannot be put back does not keep the
    # others aside; it stays in $aside, which is then kept and logged.
    $stuck = 0
    foreach ($f in $moved) {
      $from = Join-Path $aside (Split-Path $f -Leaf)
      try {
        Move-Item -LiteralPath $from -Destination $f -Force -ErrorAction Stop
      } catch {
        $stuck++
        Write-Info 'a user file could not be put back; it is still at' "$from ($_)"
      }
    }
    if ($stuck -eq 0) {
      Remove-Item -LiteralPath $aside -Recurse -Force -ErrorAction SilentlyContinue
    }
    Write-Info 'user files put back' "$($moved.Count - $stuck) of $($moved.Count)"
    # Build the workspace from the user's own files again.
    $code = -1
    try { $code = Invoke-Program $deployer '/deploy' 300 } catch { Write-Info 'KaokeDeployer.exe /deploy failed to run' "$_" }
    Assert-That ($code -eq 0) 'KaokeDeployer.exe /deploy after the settings checks exits 0' "exit $code"
  }
}

# The current user's Windows language list entry for Kaoke (what
# InstallLayoutOrTip adds): HKCU\Control Panel\International\User Profile\<lang>.
function Find-LanguageListEntry {
  $root = 'HKCU:\Control Panel\International\User Profile'
  if (-not (Test-Path $root)) { return $null }
  foreach ($k in Get-ChildItem $root -ErrorAction SilentlyContinue) {
    foreach ($n in $k.GetValueNames()) {
      if ($n -ieq $LanguageListEntry) { return "$($k.PSChildName)\$n" }
    }
  }
  return $null
}

#---------------------------------------------------------------------------
# Artifact

function Get-VerifiedInstaller([string] $Dir) {
  $script:Phase = 'artifact'
  $files = @(Get-ChildItem -LiteralPath $Dir -File | Sort-Object Name)
  $names = ($files.Name) -join ','
  $installer = $files | Where-Object { $_.Name -match '^kaoke-typing-(\d+\.\d+\.\d+)-installer\.exe$' }
  if (@($files).Count -ne 2 -or -not $installer -or -not ($files.Name -contains 'SHA256SUMS')) {
    Assert-That $false 'artifact contents' "expected kaoke-typing-<a.b.c>-installer.exe and SHA256SUMS, got: $names"
    throw 'unexpected artifact contents'
  }
  $lines = @(Get-Content (Join-Path $Dir 'SHA256SUMS') | Where-Object { $_ })
  if ($lines.Count -ne 1 -or $lines[0] -notmatch "^([0-9a-f]{64})  $([regex]::Escape($installer.Name))$") {
    Assert-That $false 'SHA256SUMS' "does not list exactly $($installer.Name): $($lines -join ' / ')"
    throw 'bad SHA256SUMS'
  }
  $want = $Matches[1]
  $actual = (Get-FileHash -Algorithm SHA256 $installer.FullName).Hash.ToLowerInvariant()
  Assert-That ($actual -eq $want) 'installer SHA-256 matches SHA256SUMS' "$actual  $($installer.Name)"
  if ($actual -ne $want) { throw 'SHA-256 mismatch' }
  return $installer.FullName
}

#---------------------------------------------------------------------------
# Running as this account or as SYSTEM

function Invoke-AsSystem([string] $File, [string] $Arguments, [int] $TimeoutSec = 900) {
  $id = [guid]::NewGuid().ToString('N')
  $resultFile = Join-Path $LogDir "system-$id.json"
  $ps = Join-Path $Windir 'System32\WindowsPowerShell\v1.0\powershell.exe'
  $b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Arguments))
  $taskArgs = "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File `"$PSCommandPath`" " +
              "-ExecFile `"$File`" -ExecArgsBase64 $b64 -ResultFile `"$resultFile`""
  $name = "KaokeSmoke-$id"
  $action = New-ScheduledTaskAction -Execute $ps -Argument $taskArgs
  $principal = New-ScheduledTaskPrincipal -UserId 'NT AUTHORITY\SYSTEM' -LogonType ServiceAccount -RunLevel Highest
  $settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Seconds ($TimeoutSec + 120)) `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
  Register-ScheduledTask -TaskName $name -Action $action -Principal $principal -Settings $settings -Force | Out-Null
  try {
    Start-ScheduledTask -TaskName $name
    $deadline = (Get-Date).AddSeconds($TimeoutSec + 60)
    while (-not (Test-Path $resultFile)) {
      if ((Get-Date) -gt $deadline) {
        $info = Get-ScheduledTaskInfo -TaskName $name
        throw "SYSTEM task $name gave no result in time (LastTaskResult $($info.LastTaskResult))"
      }
      Start-Sleep -Seconds 2
    }
    $r = Get-Content -Raw $resultFile | ConvertFrom-Json
    Remove-Item -Force $resultFile
  } finally {
    Unregister-ScheduledTask -TaskName $name -Confirm:$false -ErrorAction SilentlyContinue
  }
  if ($r.error) { throw "as SYSTEM: $($r.error)" }
  Write-Info 'ran as' "$($r.user) (session $($r.sessionId)): $File $Arguments -> exit $($r.exitCode)"
  if ($r.user -notmatch '\\SYSTEM$') { Assert-That $false 'scheduled task account' "expected NT AUTHORITY\SYSTEM, got $($r.user)" }
  return [int]$r.exitCode
}

function Invoke-As([string] $Who, [string] $File, [string] $Arguments) {
  if ($Who -eq 'system') { return Invoke-AsSystem $File $Arguments }
  $code = Invoke-Program $File $Arguments
  Write-Info 'ran as' "$([Security.Principal.WindowsIdentity]::GetCurrent().Name) (session $([Diagnostics.Process]::GetCurrentProcess().SessionId)): $File $Arguments -> exit $code"
  return $code
}

#---------------------------------------------------------------------------
# Checks

function Test-NotInstalled([string] $What) {
  foreach ($view in '64', '32') {
    Assert-That (-not (Test-HklmKey $view $TipPath)) "no TIP key (view $view) $What" "HKLM\$TipPath"
    Assert-That (-not (Test-HklmKey $view $ClsidPath)) "no CLSID key (view $view) $What" "HKLM\$ClsidPath"
  }
}

function Test-Substitute([string] $Who) {
  # 1) TSF itself.
  $hkl = [int64]0
  $hr = 0
  $apiValue = $null
  try {
    $hr = [KaokeSmokeNative]::GetSubstitute([guid]$Clsid, [uint16]$LangId, [guid]$ProfileGuid, [ref]$hkl)
    $apiValue = $hkl
    Write-Info 'ITfInputProcessorProfileSubstituteLayout::GetSubstituteKeyboardLayout' ('hr=0x{0:X8} hkl=0x{1:X8}' -f $hr, $hkl)
  } catch {
    Write-Info 'GetSubstituteKeyboardLayout' "could not call: $_"
  }
  $p = New-Object KaokeSmokeNative+TF_INPUTPROCESSORPROFILE
  try {
    $hr2 = [KaokeSmokeNative]::GetProfile([guid]$Clsid, [uint16]$LangId, [guid]$ProfileGuid, [ref]$p)
    # Seen once on windows-2022 right after a SYSTEM install that followed
    # the admin uninstall: E_FAIL while the registry and
    # GetSubstituteKeyboardLayout already had the profile. Ask again for up
    # to 10 s before judging; every failed try is logged.
    for ($try = 1; $hr2 -ne 0 -and $try -le 5; $try++) {
      Write-Info 'GetProfile (retry)' ('try {0}: hr=0x{1:X8}; asking again in 2 s' -f $try, $hr2)
      Start-Sleep -Seconds 2
      $hr2 = [KaokeSmokeNative]::GetProfile([guid]$Clsid, [uint16]$LangId, [guid]$ProfileGuid, [ref]$p)
    }
    $sub = $p.hklSubstitute.ToInt64()
    Write-Info 'ITfInputProcessorProfileMgr::GetProfile' ('hr=0x{0:X8} langid=0x{1:X4} hklSubstitute=0x{2:X8} dwFlags=0x{3:X} (1 active, 2 enabled) dwCaps=0x{4:X}' -f $hr2, $p.langid, $sub, $p.dwFlags, $p.dwCaps)
    Assert-That ($hr2 -eq 0) 'TSF knows the Lao profile (GetProfile)' ('hr=0x{0:X8}' -f $hr2)
    if ($hr2 -eq 0) {
      # Enabled is per user (the language list, HKCU). The installer adds it
      # only for the desktop user; after a SYSTEM install the user's
      # KaokeServer.exe adds it at sign-in (docs/identity.md).
      if ($Who -eq 'admin' -and $script:Account -eq 0) {
        Assert-That (($p.dwFlags -band 2) -ne 0) 'profile enabled for the desktop user (TF_IPP_FLAG_ENABLED)' ('dwFlags=0x{0:X}' -f $p.dwFlags)
      } else {
        Write-Info "profile enabled for $env:USERNAME" ('dwFlags=0x{0:X} (not expected yet: no desktop-user install)' -f $p.dwFlags)
      }
      # Seen on the Server 2022 and Windows 11 ARM64 runners: GetProfile
      # reports no substitute (0) while GetSubstituteKeyboardLayout and the
      # registry give 0x04090409, and the activated profile does type on the
      # US layout (activation probe). Information only.
      Write-Info 'GetProfile hklSubstitute (information only)' ('0x{0:X8}' -f $sub)
    }
  } catch {
    Write-Info 'GetProfile' "could not call: $_"
  }
  Assert-That ($hr -eq 0 -and $apiValue -eq $UsHkl) 'substitute layout (GetSubstituteKeyboardLayout)' $(if ($null -ne $apiValue) { 'hr=0x{0:X8} 0x{1:X8}, expected 0x{2:X8} (US)' -f $hr, $apiValue, $UsHkl } else { 'could not call' })

  # 2) Where TSF keeps it: a value under the profile key.
  $regValue = $null
  foreach ($view in '64', '32') {
    $base = Open-Hklm $view
    try {
      $k = $base.OpenSubKey($ProfilePath)
      if (-not $k) { continue }
      try {
        foreach ($n in $k.GetValueNames()) {
          if ($n -match 'ubstitut') {
            $raw = $k.GetValue($n)
            $num = $null
            if ($raw -is [int]) { $num = [int64][BitConverter]::ToUInt32([BitConverter]::GetBytes([int]$raw), 0) }
            elseif ($raw -is [long]) { $num = [int64]$raw }
            elseif ("$raw" -match '^(?:0x)?([0-9a-fA-F]{1,8})$') { $num = [Convert]::ToInt64($Matches[1], 16) }
            Write-Info "registry substitute value (view $view)" "HKLM\$ProfilePath\$n = $(Format-RegValue $k $n)"
            if ($view -eq '64') { $regValue = $num }
            Assert-That ($num -eq $UsHkl) "registry $n (view $view)" ('{0}, expected 0x{1:X8}' -f $(if ($null -ne $num) { '0x{0:X8}' -f $num } else { "'$raw'" }), $UsHkl)
          }
        }
      } finally { $k.Close() }
    } finally { $base.Close() }
  }
  # TSF keeps it as SubstituteLayout (REG_SZ "0x04090409") under the profile.
  Assert-That ($null -ne $regValue) 'registry SubstituteLayout present (view 64)' "HKLM\$ProfilePath"
}

# FIELD-1: activate the Kaoke profile in a child process and read the
# thread's keyboard layout. With the US substitute applied it is 0x04090454
# (low word: language Lao 0x0454; high word: layout US 0x0409); without it,
# 0x04540454 (the Lao layout). Asserted when the activation itself worked;
# if the probe cannot run (no desktop, TSF refuses), only reported.
function Invoke-ActivationProbe {
  $file = Join-Path $LogDir "probe-$([guid]::NewGuid().ToString('N')).json"
  $ps = Join-Path $Windir 'System32\WindowsPowerShell\v1.0\powershell.exe'
  try {
    $code = Invoke-Program $ps "-NoProfile -NonInteractive -STA -ExecutionPolicy Bypass -File `"$PSCommandPath`" -ProbeResultFile `"$file`"" 120
    if (Test-Path $file) {
      $r = Get-Content -Raw $file | ConvertFrom-Json
      Remove-Item -Force $file
      if ($r.error) { Write-Info 'activation probe' "error: $($r.error)" }
      else {
        Write-Info 'activation probe' "$($r.report)"
        if ("$($r.report)" -match 'ActivateProfile hr=0x00000000;' -and "$($r.report)" -match 'thread HKL after 0x([0-9A-Fa-f]{8})') {
          $after = [Convert]::ToInt64($Matches[1], 16)
          Assert-That ($after -eq 0x04090454) 'active Kaoke profile uses the US layout (thread HKL, FIELD-1)' ('0x{0:X8}, expected 0x04090454 (Lao language, US layout); 0x04540454 would be the Lao layout' -f $after)
        } else {
          Write-Info 'activation probe' 'activation did not succeed: substitute in use not checked'
        }
      }
    } else {
      Write-Info 'activation probe' "no result (exit $code)"
    }
  } catch {
    Write-Info 'activation probe' "$_"
  }
}

function Resolve-InprocPath([string] $View, [string] $Path) {
  $p = [Environment]::ExpandEnvironmentVariables($Path.Trim('"'))
  if ($View -eq '32' -and $Is64BitOs) {
    # A 32-bit process sees System32 as SysWOW64.
    $sys32 = (Join-Path $Windir 'System32').TrimEnd('\')
    if ($p.StartsWith($sys32 + '\', [StringComparison]::OrdinalIgnoreCase)) {
      $p = (Join-Path $Windir 'SysWOW64') + $p.Substring($sys32.Length)
    }
  }
  return $p
}

function Test-Installed([string] $Who, [int] $ExitCode, [string] $InstallIdBefore) {
  Assert-That ($ExitCode -eq 0 -or $ExitCode -eq 3010) 'installer exit code 0 or 3010' "$ExitCode"

  # Files
  $want = @('KaokeServer.exe', 'KaokeDeployer.exe', 'KaokeSetup.exe', 'rime.dll', 'WinSparkle.dll',
            'kaoke.dll', 'start_service.bat', 'stop_service.bat', 'uninstall.exe', 'data\lao_karaoke.schema.yaml', 'data\weasel.yaml')
  if ($Is64BitOs) { $want += 'kaokex64.dll' }
  if ($IsArm64) { $want += 'kaokeARM.dll', 'kaokeARM64.dll', 'kaokeARM64X.dll' }
  $missing = @($want | Where-Object { -not (Test-Path (Join-Path $InstallDir $_)) })
  Assert-That ($missing.Count -eq 0) "files in $InstallDir" $(if ($missing) { 'missing: ' + ($missing -join ', ') } else { "$($want.Count) files present" })
  # Letter table page and its all-users Start menu shortcut. The shortcut name has Lao text
  # and an en dash; match them by code point so this file stays ASCII.
  Assert-That (Test-Path -LiteralPath (Join-Path $InstallDir 'KaokeTable.html')) 'KaokeTable.html installed' ''
  $lnks = @(Get-ChildItem -LiteralPath $StartMenuDir -Filter '*.lnk' -ErrorAction SilentlyContinue)
  Assert-That ($lnks.Count -eq 1) 'one Start menu shortcut in the all-users Kaoke Typing folder' "$($lnks.Count) in $StartMenuDir"
  if ($lnks.Count -eq 1) {
    $ln = $lnks[0].Name
    Assert-That ($ln -match '^Kaoke Typing \u2013 [\u0E80-\u0EFF]') 'Start menu shortcut name has the en dash and Lao text' $ln.Length
    # WScript.Shell reads the link through an ANSI path and returns '' for a Lao file name;
    # Shell.Application is Unicode.
    $want = Join-Path $InstallDir 'KaokeTable.html'
    $item = (New-Object -ComObject Shell.Application).Namespace($StartMenuDir).ParseName($ln)
    $target = if ($item -and $item.IsLink) { $item.GetLink.Path } else { '' }
    Assert-That ($target -eq $want) 'Start menu shortcut opens KaokeTable.html' $target
  }
  foreach ($banned in '*.ime', 'curl.exe', '7z.exe', 'rime-install.bat') {
    $hit = @(Get-ChildItem -LiteralPath $InstallDir -Filter $banned -Recurse -Force -ErrorAction SilentlyContinue)
    Assert-That ($hit.Count -eq 0) "no $banned in $InstallDir" "$($hit.Count) found"
  }
  foreach ($e in Get-SystemDllExpectation) {
    foreach ($f in $e.Files) {
      $path = Join-Path $e.Dir $f
      $item = Get-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
      $desc = 'missing'
      if ($item) { $desc = "$($item.Length) bytes, version $($item.VersionInfo.FileVersion)" }
      Assert-That ($null -ne $item) "system DLL $path" $desc
    }
  }
  $old = @(Get-KaokeSystemFiles 'kaoke*.dll.old.*')
  Write-Info 'kaoke*.dll.old.* in the system folders' $(if ($old) { ($old.FullName -join ', ') } else { 'none' })
  # I5: a restart is asked for (3010) exactly when an in-use DLL was renamed
  # away for the restart to delete.
  Assert-That (($ExitCode -eq 3010) -eq ($old.Count -gt 0)) 'I5: exit 3010 only when a DLL was in use (old copy left)' "exit $ExitCode, $($old.Count) old copies"

  # TSF registration
  Assert-That (Test-HklmKey '64' $TipPath) 'TIP key (view 64)' "HKLM\$TipPath"
  Assert-That (Test-HklmKey '64' $ProfilePath) 'Lao 0x0454 language profile key (view 64)' "HKLM\$ProfilePath"
  Write-Info 'TIP key (view 32)' "$(Test-HklmKey '32' $TipPath)"
  $enable = Get-HklmValue '64' $ProfilePath 'Enable'
  if ($null -ne $enable) { Write-Info 'profile Enable value' "$enable" }
  Test-Substitute $Who
  if ($Who -eq 'admin') { Invoke-ActivationProbe }

  $views = @('64')
  if ($Is64BitOs) { $views += '32' }
  foreach ($view in $views) {
    $inproc = Get-HklmValue $view "$ClsidPath\InprocServer32" ''
    if (-not $inproc) {
      Assert-That $false "CLSID InprocServer32 (view $view)" "HKLM\$ClsidPath\InprocServer32 has no path"
      continue
    }
    $resolved = Resolve-InprocPath $view $inproc
    Assert-That (Test-Path -LiteralPath $resolved -PathType Leaf) "CLSID InprocServer32 (view $view) is an existing file" "$inproc -> $resolved"
    Write-Info "ThreadingModel (view $view)" "$(Get-HklmValue $view "$ClsidPath\InprocServer32" 'ThreadingModel')"
  }

  # Machine-wide values
  $installId = Get-HklmValue '32' $KaokeKey 'InstallId'
  if (-not $installId) { $installId = Get-HklmValue '64' $KaokeKey 'InstallId' }
  Assert-That ([bool]$installId) 'InstallId' "$installId"
  if ($InstallIdBefore) {
    Assert-That ($installId -eq $InstallIdBefore) 'upgrade keeps InstallId' "before $InstallIdBefore, after $installId"
  }
  $root = Get-HklmValue '32' $KaokeKey 'WeaselRoot'
  Assert-That ($root -and ($root.TrimEnd('\') -ieq $InstallDir)) 'WeaselRoot = install folder' "$root"
  $quiet = Get-HklmValue '32' $UninstKey 'QuietUninstallString'
  Assert-That ([bool]$quiet) 'uninstall entry (QuietUninstallString)' "$quiet; DisplayVersion $(Get-HklmValue '32' $UninstKey 'DisplayVersion')"
  $run = Get-HklmValue '64' $RunKey 'KaokeServer'
  Assert-That ([bool]$run) 'Run value KaokeServer (view 64)' "$run"

  # Accounts: who KaokeSetup thinks runs the installer, the language list
  # and the server.
  $servers = @()
  $deadline = (Get-Date).AddSeconds(20)
  do {
    $servers = Get-KaokeServers
    if ($servers -or $Who -eq 'system') { break }
    Start-Sleep -Seconds 2
  } while ((Get-Date) -lt $deadline)
  Write-Info 'KaokeServer.exe processes' $(if ($servers) { ($servers | ForEach-Object { "pid $($_.Pid) $($_.User) session $($_.Session)" }) -join '; ' } else { 'none' })
  $systemServers = @($servers | Where-Object { $_.User -match '\\SYSTEM$' -or $_.Session -eq 0 })
  Assert-That ($systemServers.Count -eq 0) 'no KaokeServer.exe as SYSTEM or in session 0' "$($systemServers.Count)"

  if ($Who -eq 'admin') {
    $entry = Find-LanguageListEntry
    if ($script:Account -eq 0) {
      # KaokeSetup /s fails the install if InstallLayoutOrTip did not add it.
      Assert-That ([bool]$entry) "language list of $env:USERNAME (desktop user) has Kaoke" $(if ($entry) { "User Profile\$entry" } else { "no $LanguageListEntry" })
    } else {
      Write-Info 'language list' "KaokeSetup /account = $($script:Account): not the desktop user, so the installer leaves the list to KaokeServer; entry: $entry"
    }
  } else {
    Assert-That (-not (Test-Path $SystemProfileData)) 'no SYSTEM user folder (systemprofile\AppData\Roaming\KaokeTyping)' "$SystemProfileData"
    $entry = Find-LanguageListEntry
    Assert-That (-not $entry) "SYSTEM install leaves $env:USERNAME's language list alone" $(if ($entry) { "User Profile\$entry" } else { 'no entry' })
  }
  return $installId
}

function Test-Uninstalled([int] $ExitCode) {
  Assert-That ($ExitCode -eq 0 -or $ExitCode -eq 3010) 'uninstaller exit code 0 or 3010' "$ExitCode"
  Test-NotInstalled 'after uninstall'
  Assert-That (-not (Test-Path -LiteralPath (Join-Path $InstallDir 'KaokeTable.html'))) 'KaokeTable.html removed' ''
  Assert-That (-not (Test-Path -LiteralPath $StartMenuDir)) 'Start menu folder Kaoke Typing removed' ''
  foreach ($view in '64', '32') {
    Assert-That (-not (Test-HklmKey $view $KaokeKey)) "no HKLM\$KaokeKey (view $view)" ''
    Assert-That (-not (Test-HklmKey $view $UninstKey)) "no uninstall entry (view $view)" ''
  }
  Assert-That ($null -eq (Get-HklmValue '64' $RunKey 'KaokeServer')) 'no Run value KaokeServer' ''

  $pending = Get-PendingRenames
  $left = @(Get-KaokeSystemFiles)
  if (Test-Path -LiteralPath $InstallDir) {
    $left += @(Get-ChildItem -LiteralPath $InstallDir -Recurse -Force -File -ErrorAction SilentlyContinue)
  }
  if ($left.Count -gt 0) { Write-PendingRenames }
  $notPending = @()
  foreach ($f in $left) {
    $key = $f.FullName.ToLowerInvariant()
    # A 32-bit process may have scheduled a SysWOW64 file by its System32 name.
    $alias = $key.Replace("\syswow64\", "\system32\")
    if ($pending.ContainsKey($key) -or $pending.ContainsKey($alias)) {
      Write-Info 'left for the restart (PendingFileRenameOperations)' $f.FullName
    } else {
      $notPending += $f.FullName
    }
  }
  Assert-That ($notPending.Count -eq 0) 'no kaoke*.dll* in the system folders and no files in Program Files\KaokeTyping (except pending restart deletes)' $(if ($notPending) { $notPending -join ', ' } else { "$($left.Count) pending, 0 other" })
  if ($left.Count -gt 0) {
    Assert-That ($ExitCode -eq 3010) 'files left for the restart -> exit 3010' "exit $ExitCode, $($left.Count) files"
  } else {
    Assert-That (-not (Test-Path -LiteralPath $InstallDir)) "no $InstallDir" ''
  }

  $servers = Get-KaokeServers
  Assert-That (@($servers).Count -eq 0) 'no KaokeServer.exe running' "$(@($servers).Count)"

  $marker = Get-Content -Raw -LiteralPath $script:MarkerFile -ErrorAction SilentlyContinue
  Assert-That ($marker -eq $script:MarkerText) "user data kept ($script:MarkerFile)" $(if ($marker -eq $script:MarkerText) { 'marker unchanged' } else { 'marker missing or changed' })
  $count = @(Get-ChildItem -LiteralPath (Split-Path $script:MarkerFile) -Recurse -Force -File -ErrorAction SilentlyContinue).Count
  Write-Info "files kept in $(Split-Path $script:MarkerFile)" "$count"

  $entry = Find-LanguageListEntry
  if ($script:Account -eq 0) {
    Assert-That (-not $entry) "Kaoke removed from $env:USERNAME's language list" $(if ($entry) { "User Profile\$entry" } else { 'no entry' })
  } else {
    Write-Info 'language list entry after uninstall' "$entry"
  }
}

function Invoke-Round([string] $Who, [string] $Installer) {
  $script:Phase = "$Who/before"
  Test-NotInstalled 'before install'
  Assert-That (-not (Test-Path -LiteralPath $InstallDir)) "no $InstallDir before install" ''

  $script:Phase = "$Who/install"
  $code = Invoke-As $Who $Installer '/S'
  Save-RegistryDump "$Who-install" | Out-Null
  if ($Who -eq 'admin') {
    # Who KaokeSetup takes the installer's account for (installer/kaoke.nsi):
    # 0 desktop user, 1 another account, 2 no desktop user.
    $script:Account = Invoke-Program (Join-Path $InstallDir 'KaokeSetup.exe') '/account' 60
    Write-Info 'KaokeSetup.exe /account (this account)' "$($script:Account)"
  }
  $id = Test-Installed $Who $code $null
  if ($Who -eq 'admin') { Test-SingleServer }
  if ($Who -eq 'admin') { Test-SettingsActions }

  $script:Phase = "$Who/upgrade"
  $code = Invoke-As $Who $Installer '/S'
  Save-RegistryDump "$Who-upgrade" | Out-Null
  Test-Installed $Who $code $id | Out-Null

  # I5, the other way: as admin, upgrade and uninstall while a process has
  # System32\kaoke.dll loaded (as an app using Kaoke would). Both must ask
  # for the restart (3010) and leave the old DLL for it. As SYSTEM, the
  # uninstall below runs with nothing in use (exit 0 expected by I5 check).
  $holder = $null
  if ($Who -eq 'admin') {
    $script:Phase = "$Who/upgrade-in-use"
    $holder = Start-DllHolder
    if ($holder) {
      $code = Invoke-As $Who $Installer '/S'
      Save-RegistryDump "$Who-upgrade-in-use" | Out-Null
      Assert-That ($code -eq 3010) 'upgrade with kaoke.dll in use exits 3010 (I5)' "$code"
      Test-Installed $Who $code $id | Out-Null
      Test-OldCopiesPending
    }
  }

  $script:Phase = "$Who/uninstall"
  if ($holder) { $script:Phase = "$Who/uninstall-in-use" }
  # uninstall.exe copies itself to %TEMP% and returns at once; run the copy
  # with _?= ourselves to get the real exit code (it still deletes the
  # original uninstall.exe and the folder).
  $un = Join-Path $InstallDir 'uninstall.exe'
  $tmp = Join-Path $Windir "Temp\kaoke-smoke-un-$([guid]::NewGuid().ToString('N'))"
  New-Item -ItemType Directory -Force $tmp | Out-Null
  Copy-Item -LiteralPath $un -Destination $tmp
  try {
    $code = Invoke-As $Who (Join-Path $tmp 'uninstall.exe') "/S _?=$InstallDir"
  } finally {
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
  }
  Save-RegistryDump "$Who-uninstall" | Out-Null
  if ($holder) {
    Assert-That ($code -eq 3010) 'uninstall with kaoke.dll in use exits 3010 (I5)' "$code"
  }
  Test-Uninstalled $code
  if ($holder) {
    Stop-DllHolder $holder
    Write-Info 'kaoke*.dll* left after the holder ended (a restart deletes them; the next install removes them)' (((Get-KaokeSystemFiles) | ForEach-Object { $_.FullName }) -join ', ')
  }
}

# A process that keeps the native System32\kaoke.dll loaded, like an app
# that uses Kaoke Typing. $null (reported) if it cannot load it.
function Start-DllHolder {
  $dll = Join-Path $Windir 'System32\kaoke.dll'
  $ps = Join-Path $Windir 'System32\WindowsPowerShell\v1.0\powershell.exe'
  $script = @'
Add-Type -Name K -Namespace KaokeSmokeHold -MemberDefinition '[DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] public static extern IntPtr LoadLibraryW(string p);'
if ([KaokeSmokeHold.K]::LoadLibraryW('DLLPATH') -eq [IntPtr]::Zero) { exit 3 }
Start-Sleep -Seconds 1800
'@
  $script = $script.Replace('DLLPATH', $dll)
  $enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($script))
  $psi = New-Object System.Diagnostics.ProcessStartInfo
  $psi.FileName = $ps
  $psi.Arguments = "-NoProfile -NonInteractive -EncodedCommand $enc"
  $psi.UseShellExecute = $false
  $psi.CreateNoWindow = $true
  $p = [System.Diagnostics.Process]::Start($psi)
  $deadline = (Get-Date).AddSeconds(60)
  while ((Get-Date) -lt $deadline) {
    if ($p.HasExited) { Write-Info 'kaoke.dll holder' "could not load $dll (exit $($p.ExitCode)); in-use phases skipped"; return $null }
    $mods = @()
    try { $p.Refresh(); $mods = @($p.Modules | Where-Object { $_.FileName -ieq $dll }) } catch { }
    if ($mods.Count -gt 0) { Write-Info 'kaoke.dll holder' "pid $($p.Id) has $dll loaded"; return $p }
    Start-Sleep -Milliseconds 500
  }
  Write-Info 'kaoke.dll holder' "$dll not seen loaded in pid $($p.Id) within 60 s; in-use phases skipped"
  try { $p.Kill() } catch { }
  return $null
}

function Stop-DllHolder($Process) {
  try { if (-not $Process.HasExited) { $Process.Kill(); [void]$Process.WaitForExit(10000) } } catch { }
}

# The kaoke*.dll.old.* copies a restart deletes are in PendingFileRenameOperations.
function Test-OldCopiesPending {
  Write-PendingRenames
  $pending = Get-PendingRenames
  $old = @(Get-KaokeSystemFiles 'kaoke*.dll.old.*')
  Assert-That ($old.Count -gt 0) 'an old copy of the in-use DLL is left for the restart' (($old | ForEach-Object { $_.FullName }) -join ', ')
  foreach ($f in $old) {
    $key = $f.FullName.ToLowerInvariant()
    $alias = $key.Replace("\syswow64\", "\system32\")
    Assert-That ($pending.ContainsKey($key) -or $pending.ContainsKey($alias)) 'old copy is deleted at the restart (PendingFileRenameOperations)' $f.FullName
  }
}

#---------------------------------------------------------------------------

$script:Account = $null
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$admin = (New-Object Security.Principal.WindowsPrincipal $identity).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
Write-Log "machine: $OsBuild, native machine 0x$('{0:X4}' -f $NativeMachine), 64-bit OS $Is64BitOs, 64-bit process $([Environment]::Is64BitProcess)"
Write-Log "account: $($identity.Name), session $([Diagnostics.Process]::GetCurrentProcess().SessionId), elevated admin $admin"
Write-Log "explorer.exe: $(@(Get-Process explorer -ErrorAction SilentlyContinue).Count) process(es); install folder $InstallDir"
if (-not $admin) { throw 'run this elevated (it installs Kaoke Typing)' }

$exitCode = 0
try {
  $installer = Get-VerifiedInstaller $ArtifactDir

  # User data that the uninstaller must leave alone.
  $script:MarkerFile = Join-Path $env:APPDATA 'KaokeTyping\ci-smoke-marker.txt'
  $script:MarkerText = "kaoke smoke marker $([guid]::NewGuid())"
  New-Item -ItemType Directory -Force (Split-Path $script:MarkerFile) | Out-Null
  [IO.File]::WriteAllText($script:MarkerFile, $script:MarkerText)

  if ($As -eq 'admin' -or $As -eq 'all') { Invoke-Round 'admin' $installer }
  if ($As -eq 'system' -or $As -eq 'all') { Invoke-Round 'system' $installer }
} catch {
  Add-Result 'FAIL' 'smoke test aborted' "$_ ($($_.InvocationInfo.PositionMessage -replace '\s+', ' '))"
}

$summary = @("## Install smoke test: $OsBuild", '', "Native machine 0x$('{0:X4}' -f $NativeMachine), account $($identity.Name)", '',
             '| Result | Phase | Check | Value |', '| --- | --- | --- | --- |') + $script:Rows
if ($env:GITHUB_STEP_SUMMARY) { Add-Content -Encoding utf8 $env:GITHUB_STEP_SUMMARY $summary }
Set-Content -Encoding utf8 (Join-Path $LogDir 'summary.md') $summary

if ($script:Failures.Count -gt 0) {
  Write-Log ''
  Write-Log "$($script:Failures.Count) check(s) failed:"
  $script:Failures | ForEach-Object { Write-Log "  $_" }
  exit 1
}
Write-Log ''
Write-Log 'All install smoke checks passed.'
exit 0
