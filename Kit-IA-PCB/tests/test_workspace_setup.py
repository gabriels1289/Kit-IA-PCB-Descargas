"""Exercise the Windows optional installer without changing installed applications."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.name == 'nt', 'Windows optional applications')
class WorkspaceSetupTests(unittest.TestCase):
    def run_setup(self, scenario, *switches):
        cache = SOURCE / '.kit-cache' / 'tests'
        cache.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=cache, prefix='workspace-') as folder:
            root = Path(folder)
            (root / 'scenario.json').write_text(json.dumps(scenario), encoding='utf-8')
            harness = root / 'harness.ps1'
            harness.write_text('''param([string]$Script, [string]$StateFile, [switch]$Accept, [switch]$Dry)
$ErrorActionPreference = 'Stop'
$tokens = $null; $errors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($Script, [ref]$tokens, [ref]$errors)
if ($errors.Count) { throw 'Parse error' }
foreach ($node in $ast.FindAll({param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst]}, $true)) {
    . ([scriptblock]::Create($node.Extent.Text))
}
$script:state = Get-Content -LiteralPath $StateFile -Raw | ConvertFrom-Json
$script:calls = @()
function Find-WorkspaceApplication {
    param($Name)
    if ($Name -eq 'winget' -and $script:state.winget) { return 'fake-winget' }
    if ($Name -eq 'code' -and $script:state.code) { return 'fake-code' }
    if ($Name -eq 'git' -and $script:state.git) { return 'fake-git' }
    return $null
}
function Invoke-WorkspaceCommand {
    param($FilePath, $Arguments)
    $script:calls += ,@($FilePath, $Arguments)
    if ($Arguments[0] -eq '--list-extensions') { return $script:state.extensions }
    if ($script:state.fail) { throw 'Injected installation failure' }
    if ($Arguments[0] -eq '--install-extension') { $script:state.extensions += $Arguments[1] }
    if ($Arguments[0] -eq 'install' -and -not $script:state.undetected) {
        if ($Arguments[2] -eq 'Microsoft.VisualStudioCode') { $script:state.code = $true }
        if ($Arguments[2] -eq 'Git.Git') { $script:state.git = $true }
    }
}
$failure = $null
try { Invoke-WorkspaceSetup -Editor $script:state.editor -IncludeGit -AcceptInstall:$Accept -DryRun:$Dry }
catch { $failure = $_.Exception.Message }
@{ calls = $script:calls; failure = $failure; state = $script:state } | ConvertTo-Json -Depth 8 -Compress
''', encoding='ascii')
            ps = str(Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe')
            result = subprocess.run([ps, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(harness),
                                     '-Script', str(SOURCE / 'scripts/setup-workspace.ps1'),
                                     '-StateFile', str(root / 'scenario.json'), *switches],
                                    capture_output=True, text=True, timeout=30)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            return json.loads(result.stdout.strip().splitlines()[-1])

    def scenario(self, **changes):
        return dict(editor='both', code=False, git=False, winget=True, extensions=[], fail=False,
                    undetected=False, **changes)

    def test_missing_applications_require_acceptance(self):
        result = self.run_setup(self.scenario())
        self.assertIn('aceptacion', result['failure'])
        self.assertEqual([], result['calls'])

    def test_dry_run_never_installs(self):
        result = self.run_setup(self.scenario(), '-Dry')
        self.assertIsNone(result['failure'])
        self.assertEqual([], result['calls'])

    def test_accept_installs_only_missing_and_verifies(self):
        result = self.run_setup(self.scenario(), '-Accept')
        self.assertIsNone(result['failure'])
        installs = [args for _, args in result['calls'] if args[0] != '--list-extensions']
        self.assertEqual(['Git.Git', 'Microsoft.VisualStudioCode'], [a[2] for a in installs[:2]])
        self.assertEqual(['openai.chatgpt', 'anthropic.claude-code'], [a[1] for a in installs[2:]])
        ready = dict(result['state'])
        repeated = self.run_setup(ready, '-Accept')
        self.assertEqual([['fake-code', ['--list-extensions']]], repeated['calls'])

    def test_single_provider_does_not_install_the_other(self):
        state = self.scenario()
        state.update(editor='claude', code=True, git=True)
        result = self.run_setup(state, '-Accept')
        installs = [args for _, args in result['calls'] if args[0] == '--install-extension']
        self.assertEqual([['--install-extension', 'anthropic.claude-code']], installs)

    def test_failure_stops_before_extensions(self):
        state = self.scenario()
        state['fail'] = True
        result = self.run_setup(state, '-Accept')
        self.assertIn('Injected', result['failure'])
        self.assertEqual(1, len(result['calls']))

    def test_missing_manager_or_undetected_application_stops(self):
        for field in ('winget', 'undetected'):
            state = self.scenario()
            state[field] = field == 'undetected'
            result = self.run_setup(state, '-Accept')
            self.assertIsNotNone(result['failure'])
            self.assertFalse(any(args[0] == '--install-extension' for _, args in result['calls']))

    def test_real_entry_point_skips_interactive_offer_in_ci(self):
        ps = str(Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe')
        result = subprocess.run([ps, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                                 str(SOURCE / 'scripts/setup-workspace.ps1'), '-Interactive',
                                 '-Editor', 'both', '-IncludeGit', '-AcceptInstall'],
                                input='', capture_output=True, text=True,
                                env={**os.environ, 'CI': '1'}, timeout=30)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn('Sin entrada interactiva', result.stdout)
        self.assertNotIn('Instalando', result.stdout)


if __name__ == '__main__':
    unittest.main()
