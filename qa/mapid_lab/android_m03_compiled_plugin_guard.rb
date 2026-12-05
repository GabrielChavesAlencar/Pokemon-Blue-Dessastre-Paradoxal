# frozen_string_literal: true
# QA-only: never execute scripts from the decoded plugin cache.
require "digest"
require "tmpdir"
require "zlib"

PLUGIN_BLOB = "b3d777e59e766b6008cc1944873b39ca82fc5c27"

def ensure_qa(condition, message)
  raise message unless condition
end

def plugin_rows(blob)
  hash = Digest::SHA1.hexdigest("blob #{blob.bytesize}\0".b + blob)
  ensure_qa(hash == PLUGIN_BLOB, "stock plugin cache changed")
  rows = Marshal.load(blob)
  ensure_qa(rows.is_a?(Array) && rows.length == 57, "unexpected plugin count")
  ensure_qa(rows.all? { |r| r.is_a?(Array) && r.length == 3 && r[0].is_a?(String) &&
    r[1].is_a?(Hash) && r[2].is_a?(Array) }, "unexpected plugin row structure")
  rows.flat_map do |name, _, scripts|
    scripts.map do |path, compressed|
      ensure_qa(path.is_a?(String) && compressed.is_a?(String), "invalid compiled script entry")
      [name, path, Zlib::Inflate.inflate(compressed)]
    end
  end
end

# Fail closed for the intentionally plugin-free smoke candidate only.
# The normal supported game still needs a separate plugin-compatible test.
def guard_smoke(root)
  ensure_qa(File.lstat(root).directory? && File.realpath(root) == root, "invalid QA root")
  plugins = File.join(root, "Plugins")
  data = File.join(root, "Data")
  ensure_qa(File.lstat(plugins).directory? && Dir.empty?(plugins), "loose plugins not allowed")
  ensure_qa(File.lstat(data).directory?, "invalid Data folder")
  cache = File.join(data, "PluginScripts.rxdata")
  ensure_qa(!File.exist?(cache) && !File.symlink?(cache), "unexpected compiled plugin cache")
end

def blocked
  yield
  false
rescue RuntimeError
  true
end

stock = File.binread(ARGV.fetch(0))
rows = plugin_rows(stock)
ensure_qa(rows.length == 358, "unexpected compiled script count")
multi = rows.find { |name, path, _| name == "Auto Multi Save" && File.basename(path) == "Auto Multi Save.rb" }
backup = rows.find { |name, _, src| name.include?("Infinite Save Backups") && src.include?("backup_doSave") }
vault = rows.find { |name, _, src| name.match?(/vault/i) && src.include?("vault.dat") && src.include?("System.data_directory") }
ensure_qa(multi && multi[2].include?("SAVE_DIR = if File.directory?(System.data_directory)") &&
  multi[2].include?("file_copy(self.get_full_path(OLD_SAVE_SLOT)") &&
  multi[2].include?("read_from_file(SaveData.get_full_path(save_slot))"), "stock multi-slot path changed")
ensure_qa(backup && backup[2].match?(/Game\.save\(\s*backup_slot/), "stock backup hook absent")
ensure_qa(vault, "stock vault path absent")

Dir.mktmpdir do |dir|
  root = File.realpath(dir)
  plugins = File.join(root, "Plugins")
  data = File.join(root, "Data")
  Dir.mkdir(plugins)
  Dir.mkdir(data)
  cache = File.join(data, "PluginScripts.rxdata")
  guard_smoke(root)
  File.binwrite(cache, stock)
  ensure_qa(blocked { guard_smoke(root) }, "accepted stock cache")
  File.unlink(cache)
  File.symlink(File.join(root, "missing"), cache)
  ensure_qa(blocked { guard_smoke(root) }, "accepted cache symlink")
  File.unlink(cache)
  bad = File.join(plugins, "Auto Multi Save")
  Dir.mkdir(bad)
  ensure_qa(blocked { guard_smoke(root) }, "accepted loose plugin")
end

puts "MAPID_M03_COMPILED_PLUGIN_GUARD_OK scripts=358 multi_slot=1 backups=1 vault=1 negative=3 native=false installed=false"
