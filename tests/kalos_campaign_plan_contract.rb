# Verify the human-facing Kalos plan lists every fixed phase and real local reference.
require "open3"
require "pathname"
root = Pathname.new(File.expand_path("..", __dir__))
path = root / "docs/kalos/PLANO_EXECUCAO_WORKFLOWS.md"
body = path.read
ids = body.scan(/^\| (K\d{2}) · /).flatten
expected = (1..14).map { |i| format("K%02d", i) }
abort "campaign phases are missing/duplicated/reordered" unless ids == expected
abort "programming denominator or distinct test bar missing" unless body.include?("14 fases × 4 verificações de fonte") &&
  body.include?("56 entregas") && body.include?("testadas no motor") && body.include?("mapas comprovadamente jogáveis / 165")
%w[E01 E02 E03].each { |id| abort "missing complement #{id}" unless body.include?("**#{id} ·") }
body.scan(/\]\(([^)]+)\)/).flatten.reject { |s| s.start_with?("https://") }.each do |url|
  ref = path.dirname.join(url.split("#", 2).first).cleanpath.relative_path_from(root).to_s
  name, status = Open3.capture2("git", "-C", root.to_s, "ls-tree", "--name-only", "HEAD", "--", ref)
  abort "unknown local source #{ref}" unless status.success? && name.strip == ref
end
puts "KALOS_CAMPAIGN_EXECUTION_PLAN_14_PHASES_AND_56_SOURCE_ITEMS_OK"
