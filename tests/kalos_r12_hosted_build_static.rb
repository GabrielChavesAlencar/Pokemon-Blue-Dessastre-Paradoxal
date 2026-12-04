# Read-only validation of the reusable Windows recipe. Does not invoke the installer.
require "yaml"
workflow_path = File.join(__dir__, "..", ".github/workflows/kalos-r12-parent-build-only.yml")
body = File.read(workflow_path)
cfg = YAML.safe_load(body)
caller = "refs/heads/qa/mapid-regional-travel-kalos"
recipe = "b6315916340adb316231dd5329596bcc50d4bfe5"
abort "unexpected trigger/inputs" unless cfg["on"] == {
  "workflow_call" => { "inputs" => { "build_and_audit" => { "type" => "boolean", "required" => true } } }
}
abort "unexpected permissions" unless cfg["permissions"] == {"contents" => "read"}
abort "unexpected job tree" unless cfg["jobs"].keys == ["build-and-audit"]
job = cfg["jobs"].fetch("build-and-audit")
abort "caller gate lost" unless job["if"].include?("github.ref == '#{caller}'") &&
                                job["if"].end_with?("&& inputs.build_and_audit")
abort "unexpected runner" unless job["runs-on"] == "windows-2022"
pin, overlay, build = job["steps"]
abort "bad checkout pins" unless pin["with"]["ref"] == recipe &&
                                  overlay["with"]["ref"] == '$' + '{{ job.workflow_sha }}' &&
                                  [pin, overlay].all? { |row| row["with"]["persist-credentials"] == false }
abort "deployment/other actions added" unless job["steps"].size == 3 && !build.key?("uses")
ps = build.fetch("run")
commands = ps.lines.grep(/& \$exe/)
abort "only one build-only installer call, no game command" unless commands.map(&:strip) ==
    ['& $exe --install | Tee-Object -FilePath $buildLog']
abort "unexpected play, tests, upload, or ref override" if body.match?(/--play|\bcontinue\b|upload-artifact|\$env:GITHUB_REF\s*=|verify.phase2|\.sav\b/i)
abort "no pinned original deployment verifier" unless ps.include?('check_hosted_parent_build.py "$deployment" "$cache" "$seven" "pinned-recipe/scripts/mapid_windows/deployment.py"')
runner = File.read(File.join(__dir__, "..", "qa/kalos_r12_corridor/check_hosted_parent_build.py"))
hard = [
  'and os.environ.get("GITHUB_REF") == APPROVED_CALLER',
  'if current != {"revision": delta.PARENT_REVISION, "manifest_sha256": delta.PARENT_MANIFEST_PIN}:',
  'original.verify(parent, delta.PARENT_REVISION, delta.PARENT_MANIFEST_PIN)',
  'donor = delta.stock.extract(archive, scope / "official-frlg-allowed-members", seven)',
  'delta.export(parent, donor, result)',
]
hits = hard.map { |term| runner.index(term) }
abort "manifest must be pinned before donor extraction or export" if hits.any?(&:nil?) || hits != hits.sort
abort "unexpected executable or state mutation in audit" if runner.match?(/subprocess|os\.system|original\.own\(/) &&
  runner.lines.reject { |line| line.lstrip.start_with?("#") }.join.match?(/subprocess|os\.system|original\.own\(/)
if ARGV == ["--print-powershell"]
  print ps
else
  puts "KALOS_R12_REUSABLE_BUILD_STATIC_SCOPE_OK"
end
