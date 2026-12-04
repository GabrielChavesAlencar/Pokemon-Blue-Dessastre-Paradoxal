# J21: log what the real preview gate asks from inert registries.
# No map, Game.exe, compiled GameData, or readiness marker is read or written.
require "json"
require "tmpdir"
source = File.expand_path(ARGV.fetch(0))
load source

module BlueRegionStart
  def self.johto_preview_proof
    true
  end
end

module GameData
  class Trainer
    def self.exists?(kind, name, version)
      (@seen ||= []) << [kind.to_s, name, version]
      true
    end

    def self.seen
      @seen
    end
  end

  class Encounter
    def self.exists?(map_id, version)
      (@seen ||= []) << [map_id, version]
      true
    end

    def self.seen
      @seen
    end
  end
end

Dir.mktmpdir("johto-j21-gate-fixture-") do |root|
  Dir.chdir(root) do
    abort "compiler registry fixture rejected" unless BlueJohtoMainCompile.valid_compilation?
    abort "fixture activated a marker" unless Dir.children(root).empty?
  end
end
puts JSON.generate({"trainer_checks" => GameData::Trainer.seen,
                    "encounter_checks" => GameData::Encounter.seen,
                    "runtime_or_rights_proven" => false})
