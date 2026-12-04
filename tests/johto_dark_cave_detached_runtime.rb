# In-memory native-script fixture with real detached file hashes; no Game.exe.
require "tmpdir"
require "fileutils"
require "digest"
require "digest/sha2"

load ARGV.fetch(0)
load ARGV.fetch(1)

def check(value, message)
  abort message unless value
end

def pbRgssExists?(path)
  File.file?(path)
end

module BlueJohtoIceDepths
  def self.depths_completed?
    true
  end
end

module BlueJohtoBlackthorn
  def self.progress
    @progress ||= {}
  end
end

module BlueJohtoPilot
  def self.regional_state
    @state ||= { "johto_pilot" => BlueJohtoBlackthorn.progress }
  end
end

Dir.mktmpdir("blue-johto-j19-") do |tmp|
  root = File.join(File.realpath(tmp), ".blue-work", "isolated")
  FileUtils.mkdir_p(File.join(root, "Data"))
  Dir.chdir(root) do
    mids = [591, 592, 593, 675, 677, 627, 628, 678]
    mids.each { |mid| File.binwrite(format("Data/Map%03d.rxdata", mid), "native-test-#{mid}") }
    links = [[591, 1, [1, 2], [592, 2, 2, 2]], [592, 2, [1, 2], [593, 2, 2, 2]],
             [593, 3, [1, 2], [675, 2, 2, 2]], [675, 4, [1, 2], [677, 2, 2, 2]]]
    mouths = [[627, 1, [1, 2], [628, 2, 2, 2]], [677, 2, [3, 4], [628, 4, 4, 2]]]
    check(!BlueJohtoDarkCave.register(mouths), "protected R46 opened before prerequisite registration")
    copies = [["JOHTO_ROUTE_45", 675, Digest::SHA256.file("Data/Map675.rxdata").hexdigest],
              ["JOHTO_ROUTE_46", 677, Digest::SHA256.file("Data/Map677.rxdata").hexdigest]]
    review = { "scope" => BlueJohtoBlackthornApproach::ISOLATED_SCOPE, "copies" => copies, "reviewed_root" => root }
    old = File.binread("Data/Map677.rxdata")
    File.binwrite("Data/Map677.rxdata", "changed after proof")
    check(!BlueJohtoBlackthornApproach.register(links, review), "stale receipt accepted")
    File.binwrite("Data/Map677.rxdata", old)
    check(BlueJohtoBlackthornApproach.register(links, review), "exact detached receipt refused")
    wrong = [mouths[0], [678, 2, [3, 4], [628, 4, 4, 2]]]
    check(!BlueJohtoDarkCave.register(wrong), "unexpected R46 received a route")
    check(BlueJohtoDarkCave.register(mouths), "reviewed R46 bridge not registered")
    check(BlueJohtoDarkCave.context(1).nil?, "R46 opened before native story progression")
    BlueJohtoBlackthorn.progress[BlueJohtoBlackthornApproach::KEY] =
      { "ice_east" => true, "city" => true, "route45" => true, "route46" => true }
    check(BlueJohtoDarkCave.context(1), "authenticated R46 was not accessible after native flags")
    File.binwrite("Data/Map677.rxdata", "tampered after registration")
    check(BlueJohtoDarkCave.context(1).nil?, "R46 accepted changed bytes after registration")
    check(BlueJohtoDarkCave.context(0), "existing Route31 west mouth changed")
  end
end
puts "JOHTO_J19_DARK_CAVE_R46_NATIVE_CALLBACK_FIXTURE_OK"
