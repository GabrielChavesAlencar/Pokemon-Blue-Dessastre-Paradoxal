# frozen_string_literal: true
# Creates a detached source-only overlay on an ephemeral runner, not an installer.
require "digest"
require "pathname"
require "rbconfig"
require "tmpdir"
require "fileutils"

module RPG
  class Map; end
  class MapInfo; end
  class Tileset; end
  class Event
    class Page
      class Condition; end
      class Graphic; end
    end
  end
  class EventCommand; end
  class MoveRoute; end
  class MoveCommand; end
end

class Table
  def self._load(raw)
    dim, x, y, z, count = raw.unpack("V5")
    raise "invalid table" unless (1..3).include?(dim) && x * y * z == count && raw.bytesize == 20 + count * 2
    allocate.tap { |table| table.instance_variable_set(:@bytes, raw) }
  end
  def at(i)
    raise "tile outside table" unless i >= 0 && (20 + i * 2 + 2) <= @bytes.bytesize
    @bytes.byteslice(20 + i * 2, 2).unpack1("v")
  end
  def _dump(_depth); @bytes; end
end

IDS = [999, 1000, 1001, 5000, 9000, 9999, 10000].freeze
DONOR_REV = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
INFO_SHA = "6901f5fa54bcb3ee7d4fe98d40b2912185501b30"
TILE_SHA = "15ecd8990c28b95835d3dbb9a0e62eb25a0dd8cc"
def require_that(ok, message); abort(message) unless ok; end
def f(id); format("Map%03d.rxdata", id); end
def plain(path); path.file? && !path.symlink?; end
def authorized_blob(path, expected)
  require_that(plain(path), "not a plain fixture input")
  raw = path.binread
  require_that(Digest::SHA1.hexdigest("blob #{raw.bytesize}\0" + raw) == expected, "wrong pinned blob: #{path.basename}")
  raw
end

require_that(ARGV.length == 3, "usage: prepare_android_pilot_overlay.rb <verified donor> <new overlay> <scratch root>")
donor = Pathname(ARGV[0]).realpath
scratch = Pathname(ARGV[2]).realpath
target = Pathname(ARGV[1])
require_that(target.absolute? && target.dirname.realpath == scratch &&
             target.basename.to_s.match?(/\Ablue-mapid-m03-overlay-[a-z0-9-]+\z/) &&
             !target.exist? && !target.symlink? &&
             !(scratch.ascend.to_a.include?(donor) || donor.ascend.to_a.include?(scratch)),
             "overlay output must be new and separate from donor")
require_that(IO.popen(["git", "-C", donor.to_s, "rev-parse", "HEAD"], &:read).strip == DONOR_REV,
             "unexpected donor revision")
data = donor / "Data"
require_that(data.directory? && !data.symlink?, "linked stock Data refused")
stock = Marshal.load(authorized_blob(data / "MapInfos.rxdata", INFO_SHA))
require_that(stock.is_a?(Hash) && stock.keys.all? { |id| id.is_a?(Integer) && (1..10000).include?(id) },
             "invalid stock MapInfos")
names = data.children.select { |p| p.basename.to_s.match?(/\Amap[0-9].*\.rxdata\z/i) }
require_that(names.all? { |p| plain(p) } && names.map { |p| p.basename.to_s }.sort == stock.keys.map { |id| f(id) }.sort &&
             (stock.keys & IDS).empty?, "stock collision, alias, or missing map")
palette = Marshal.load(authorized_blob(data / "Tilesets.rxdata", TILE_SHA)).fetch(27)
require_that((palette.instance_variable_get(:@passages).at(384) & 15).zero? &&
             palette.instance_variable_get(:@priorities).at(384).zero? &&
             palette.instance_variable_get(:@terrain_tags).at(384).zero? &&
             plain(donor / "Graphics/Characters/Object_Cut.png"), "fixture floor or stock sprite changed")

Dir.mktmpdir("blue-mapid-m03-stage-", scratch.to_s) do |work|
  fixture = Pathname(work) / "fixture"
  require_that(system(RbConfig.ruby, File.join(__dir__, "fixture.rb"), fixture.to_s),
               "clean-room fixture generation failed")
  source = fixture / "Data"
  added = Marshal.load((source / "MapInfos.rxdata").binread)
  require_that(added.keys == IDS, "fixture map order changed")
  stage = Pathname(work) / "out"
  stage.mkdir
  (stage / "Data").mkdir
  IDS.each do |id|
    map = Marshal.load((source / f(id)).binread)
    map.instance_variable_set(:@tileset_id, 27)
    map.instance_variable_get(:@events).each_value do |event|
      graphic = event.instance_variable_get(:@pages).fetch(0).instance_variable_get(:@graphic)
      graphic.instance_variable_set(:@character_name, "Object_Cut")
    end
    (stage / "Data" / f(id)).binwrite(Marshal.dump(map))
  end
  (stage / "Data/MapInfos.rxdata").binwrite(Marshal.dump(stock.merge(added)))
  expected_index = Digest::SHA256.hexdigest(authorized_blob(data / "MapInfos.rxdata", INFO_SHA))
  verified = system("python3", File.join(__dir__, "verify_android_pilot_overlay.py"),
                    donor.to_s, stage.to_s, expected_index)
  require_that(verified, "independent verification refused output")
  require_that(!target.exist? && !target.symlink?, "output appeared during staging")
  File.rename(stage.to_s, target.to_s)
end
