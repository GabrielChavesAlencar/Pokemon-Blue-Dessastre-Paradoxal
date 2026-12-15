# frozen_string_literal: true
# Call only from an authorized preview boot after Essentials and Paldea finish
# registering species and the prologue provider. Requiring this file is inert.
require "json"
require "digest"

module BluePaldeaHabitatBoot
  ROOT_REL = "Data/blue-paldea-habitat"
  PLAN = "#{ROOT_REL}/Coastal8083.json"
  RUNTIME = "#{ROOT_REL}/Runtime.rb"
  TAG = :BluePaldeaOpenWilderness

  def self.install_coastal!(game_root, receipt_sha256)
    unless receipt_sha256.is_a?(String) && /\A[0-9a-f]{64}\z/.match?(receipt_sha256)
      raise ArgumentError, "Expected a pinned Coastal package receipt"
    end
    root = File.realpath(game_root)
    read = lambda do |rel, expected = nil|
      path = File.join(root, rel)
      raise ArgumentError, "Coastal package link" unless File.file?(path) && File.realpath(path) == path
      value = File.binread(path)
      if expected && Digest::SHA256.hexdigest(value) != expected
        raise ArgumentError, "Coastal package hash mismatch: #{rel}"
      end
      value
    end

    receipt = JSON.parse(read.call("coastal-habitats-receipt.json", receipt_sha256))
    expected_files = ["Data/Map8083.rxdata", "Data/Tilesets.rxdata", PLAN, RUNTIME, "#{ROOT_REL}/Boot.rb"]
    keys = receipt.fetch("files").keys
    unless receipt.fetch("map_id") == 8083 && receipt.fetch("status") == "qa_stage_only" &&
           keys.sort == expected_files.sort
      raise ArgumentError, "Unexpected Coastal preview package"
    end
    expected_files.each { |rel| read.call(rel, receipt.fetch("files").fetch(rel)) }
    read.call("Graphics/Tilesets/PaldeaApprovedGeometry8083.png",
              receipt.fetch("base").fetch("Graphics/Tilesets/PaldeaApprovedGeometry8083.png"))

    unless defined?(PaldeaOpeningCovePath::A) && defined?(PaldeaOpeningCove::VERSION)
      raise ArgumentError, "Paldea local edition provider is not available"
    end
    plan = JSON.parse(read.call(PLAN, receipt.fetch("files").fetch(PLAN)))
    unless plan.fetch("maps").map { |map| map.fetch("map_id") } == [8083]
      raise ArgumentError, "Unknown Coastal owner"
    end
    %i[GRIMER MUK EXEGGUTOR].each do |species|
      form = GameData::Species.get_species_form(species, 1)
      unless form && form.species == species && form.form == 1 &&
             form.id == "#{species}_1".to_sym
        raise ArgumentError, "Compiled Alolan form missing: #{species}"
      end
    end
    number = receipt.fetch("terrain_tag")
    data = GameData::TerrainTag::DATA
    if !number.is_a?(Integer) || number <= 0 || data.key?(number) || data.key?(TAG)
      raise ArgumentError, "Coastal preview terrain ID collision"
    end
    require File.join(root, RUNTIME)
    added = false
    begin
      GameData::TerrainTag.register({id: TAG, id_number: number, land_wild_encounters: true})
      added = true
      BluePaldeaHabitat.bind!(plan, terrain_number: number,
        edition: -> { PaldeaOpeningCovePath::A.current_state($PokemonGlobal)[PaldeaOpeningCove::VERSION] },
        daypart: -> { daypart(pbGetTimeNow) },
        map_digest: ->(mid) {
          raise ArgumentError, "Unexpected preview map" unless mid == 8083
          Digest::SHA256.hexdigest(read.call("Data/Map8083.rxdata"))
        })
    rescue StandardError
      if added
        data.delete(number)
        data.delete(TAG)
      end
      raise
    end
    true
  end

  def self.daypart(time)
    return :night unless PBDayNight.isDay?(time)
    return :morning if PBDayNight.isMorning?(time)
    return :evening if PBDayNight.isEvening?(time)
    :day
  end
end
