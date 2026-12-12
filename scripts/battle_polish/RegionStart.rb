# Regional starting point for NEW GAME only.
# Older saves and the native Decades introduction are never rewritten.
module BlueRegionStart
  MARKER = "Data/blue-kanto-start.txt".freeze
  JOHTO_MARKER = "Data/blue-johto-start.txt".freeze
  JOHTO_INSTALL = "Data/blue-johto-install.json".freeze
  KANTO_INSTALL = "Data/blue-kanto-install.json".freeze
  HOENN_INSTALL = "Data/blue-hoenn-install.json".freeze
  HOENN_START = "Data/blue-hoenn-start.txt".freeze
  HOENN_READY = "Data/blue-hoenn-ready.txt".freeze
  HOENN_JOURNAL = "Data/.blue-hoenn-install-journal.json".freeze
  HOENN_PILOT_METADATA = "Data/blue-hoenn-pilot.txt".freeze
  HOENN_REVISION = "c59233bdbaac4fbfeca6aa01c7f05be628da2a92".freeze

  # Catalog revisions name complete approved sets. Keep the V1 keys frozen
  # because older saves refer to their installed destination IDs.
  HOENN_LEGACY_SOURCES = [
    7,8,*(11..14),*(16..106),108,*(111..115),117,118,*(120..126),
    128,*(130..139),141,144,*(146..157),159,160,161,162,177,178,179,180,
    *(182..189),191,192,*(206..213),215,216,217,*(227..236),*(238..248),
    250,251,252,255,*(258..263),266,322
  ].map(&:to_s).sort.freeze
  HOENN_CATALOGS = {
    1 => HOENN_LEGACY_SOURCES,
    2 => (HOENN_LEGACY_SOURCES + ["15"]).sort.freeze,
    3 => (HOENN_LEGACY_SOURCES + %w[15 107 109 110]).sort.freeze,
    4 => (HOENN_LEGACY_SOURCES + %w[15 107 109 110 129]).sort.freeze,
    5 => (HOENN_LEGACY_SOURCES + %w[15 107 109 110 129 196]).sort.freeze,
    6 => (HOENN_LEGACY_SOURCES + %w[15 107 109 110 129 140 142 196]).sort.freeze,
    7 => (HOENN_LEGACY_SOURCES + %w[15 107 109 110 129 140 142 196 256]).sort.freeze,
    8 => (HOENN_LEGACY_SOURCES + %w[15 107 109 110 129 140 142 164 196 256 264]).sort.freeze,
    9 => (HOENN_LEGACY_SOURCES + %w[15 107 109 110 129 140 142 164 196 256 257 264]).sort.freeze
  }.freeze

  def self.read_hoenn_manifest
    return nil unless File.file?(HOENN_INSTALL) && !File.symlink?(HOENN_INSTALL)
    raw = File.binread(HOENN_INSTALL, 2 * 1024 * 1024 + 1)
    return nil if raw.bytesize > 2 * 1024 * 1024
    # The title plugin ships a bounded, strict JSON reader for mkxp builds
    # without usable JSON gems. It rejects duplicate fields and trailing data.
    return BlueSinnohQA.parse_json(raw) if defined?(BlueSinnohQA) && BlueSinnohQA.respond_to?(:parse_json)
    require "json" unless defined?(::JSON) && ::JSON.respond_to?(:parse)
    ::JSON.parse(raw) if defined?(::JSON) && ::JSON.respond_to?(:parse)
  rescue LoadError, StandardError
    nil
  end

  def self.hoenn_manifest
    data = read_hoenn_manifest
    return nil unless data.is_a?(Hash) && data["schema"].is_a?(Integer) &&
      data["region"] == "HOENN" && data["source_commit"] == HOENN_REVISION &&
      data["status"] == "INTEGRATED_FILES_READY_FOR_NATIVE_QA"
    case data["schema"]
    when 1 then approved = HOENN_LEGACY_SOURCES
    when 2 then approved = HOENN_CATALOGS[data["catalog_revision"]]
    end
    maps = data["maps"]
    return nil unless approved && maps.is_a?(Hash) && maps.keys.sort == approved &&
      maps.values.uniq.size == approved.size &&
      maps.values.all? { |id| id.is_a?(Integer) && (700..999).cover?(id) }
    if data["schema"] == 2
      legacy = data["legacy_maps"]
      return nil unless legacy.is_a?(Hash) && legacy.keys.sort == HOENN_LEGACY_SOURCES &&
        legacy.all? { |source, dest| maps[source].eql?(dest) }
    end
    home = data["start"]
    town = data["town"]
    return nil unless [home,town].all? { |p| p.is_a?(Array) && p.length == 4 &&
      p.all? { |v| v.is_a?(Integer) } && p[1] >= 0 && p[2] >= 0 &&
      [2,4,6,8].include?(p[3]) }
    return nil unless home == [maps["8"],25,6,2] && town[0] == maps["7"]
    data
  rescue StandardError
    nil
  end

  def self.hoenn_compact_sha256?(expected)
    return false unless expected.is_a?(String) && expected.match?(/\A[a-f0-9]{64}\z/)
    if defined?(BlueSinnohQA) && BlueSinnohQA.respond_to?(:sha256_file)
      return BlueSinnohQA.sha256_file(HOENN_PILOT_METADATA) == expected
    end
    require "digest" unless defined?(::Digest::SHA256)
    ::Digest::SHA256.file(HOENN_PILOT_METADATA).hexdigest == expected
  rescue LoadError, StandardError
    false
  end

  def self.hoenn_compact_manifest
    proof = hoenn_manifest
    return nil unless proof && [HOENN_START,HOENN_READY,HOENN_PILOT_METADATA].all? { |name|
      File.file?(name) && !File.symlink?(name)
    }
    version = proof["schema"]
    maps = proof["maps"]
    home = proof["start"]
    town = proof["town"]
    # All records fit within the current three-digit ID domain. V2 also
    # checks the compact file hash recorded by the installer.
    raw = File.binread(HOENN_PILOT_METADATA, 4097)
    return nil if raw.bytesize > 4096
    if version == 2
      hashes = proof["installed_sha256"]
      return nil unless hashes.is_a?(Hash) && hoenn_compact_sha256?(hashes[HOENN_PILOT_METADATA])
    end
    rows = raw.lines(chomp: true)
    return nil unless rows.shift == "BLUE_HOENN_PILOT_V#{version}" &&
      rows.shift == home[0,3].join(",") && rows.length == maps.size
    compact = {}
    rows.each do |row|
      pair = /\A([1-9][0-9]*),([0-9]{3})\z/.match(row)
      return nil unless pair && !compact.key?(pair[1])
      compact[pair[1]] = pair[2].to_i
    end
    start_marker = File.binread(HOENN_START, 129)
    ready_marker = File.binread(HOENN_READY, 129)
    return nil unless compact == maps && start_marker.bytesize <= 128 && ready_marker.bytesize <= 128 &&
      start_marker.strip == "BLUE_HOENN_START_V#{version},HOENN,#{home[0,3].join(',')}" &&
      ready_marker.strip == "BLUE_HOENN_READY_V#{version},#{maps.size},#{home[0]},#{town.join(',')}"
    proof
  rescue StandardError
    nil
  end

  def self.hoenn_pilot_spawn
    return nil unless File.file?("Hoenn pilot.json") &&
                      File.file?(HOENN_PILOT_METADATA)
    raw = File.readlines(HOENN_PILOT_METADATA, chomp: true)
    return nil unless raw.shift == "BLUE_HOENN_PILOT_V1"
    point = raw.shift.to_s.split(",").map { |part| Integer(part,10) rescue nil }
    return nil unless point.length == 3 && point.all? { |v| v.is_a?(Integer) } &&
      point[1] >= 0 && point[2] >= 0 &&
      pbRgssExists?(sprintf("Data/Map%03d.rxdata", point[0]))
    point
  rescue IOError, SystemCallError
    nil
  end

  def self.hoenn_spawn
    return hoenn_pilot_spawn if File.file?("Hoenn pilot.json")
    proof = hoenn_ready_manifest
    proof && proof["start"][0,3]
  end

  def self.hoenn_ready_manifest
    return nil if File.exist?(HOENN_JOURNAL) || File.symlink?(HOENN_JOURNAL) ||
      %w[Kanto Johto Hoenn Sinnoh].any? { |label| File.file?("#{label} pilot.json") }
    proof = hoenn_compact_manifest
    return nil unless proof
    required = %w[Data/MapInfos.rxdata Data/Tilesets.rxdata
      PBS/trainers_hoenn_pilot.txt PBS/trainer_types_hoenn_pilot.txt
      PBS/encounters_hoenn_pilot.txt PBS/map_metadata_hoenn_pilot.txt
      Plugins/ZZZZZ\ Blue\ Hoenn\ Pilot/HoennPilot.rb]
    return nil unless required.all? { |name| File.file?(name) && !File.symlink?(name) } &&
      proof["maps"].values.all? { |id|
        name = sprintf("Data/Map%03d.rxdata", id)
        !File.symlink?(name) && pbRgssExists?(name)
      }
    proof
  rescue IOError, SystemCallError, ArgumentError
    nil
  end

  def self.hoenn_integrated?
    !hoenn_ready_manifest.nil?
  end

  def self.hoenn_town_point
    proof = hoenn_ready_manifest
    proof && proof["town"]
  end

  def self.kanto_spawn
    return nil unless File.file?(MARKER)
    # Created only by install_kanto.py after committing an integrated map set.
    fields = File.read(MARKER).strip.split(",")
    return nil unless fields.length == 5 && fields[0] == "BLUE_KANTO_START_V1" && fields[1] == "KANTO"
    values = fields[2, 3].map { |part| Integer(part, 10) rescue nil }
    return nil unless values.all? { |part| part.is_a?(Integer) }
    map_id, x, y = values
    return nil if map_id <= 0 || x < 0 || y < 0
    return nil unless pbRgssExists?(sprintf("Data/Map%03d.rxdata", map_id))
    [map_id, x, y]
  rescue IOError, SystemCallError, ArgumentError
    nil
  end

  # Shared read-only release proof for the future ISOLATED Johto pilot.
  # Arbitrary "{}" or a lone start marker is NOT a valid install. The hashes
  # bind the proof to real deployed map metadata and two audited map files.
  # Neither this method nor phase 16 produces a release proof automatically.
  JOHTO_PROOFS = %w[
    source_rights maps_and_warps sprites_and_tilesets story_events
    trainers_pbs battles_and_encounters native_save_reload hms_and_badges
    region_travel_and_box audio_rights_and_playback kanto_decades_regression
    windows_gameplay joiplay_gameplay
  ].freeze
  def self.johto_install_proof
    return nil unless File.file?(JOHTO_INSTALL) && !File.symlink?(JOHTO_INSTALL)
    # A ausência das bibliotecas JSON/Digest no runtime minimalista não pode
    # impedir o menu e os mapas de Kanto/Decades de abrir. O gate de Johto
    # permanece fechado quando não puder validar a prova completa.
    begin
      require "json" unless defined?(::JSON) && ::JSON.respond_to?(:parse)
      require "digest" unless defined?(::Digest::SHA256)
    rescue LoadError, NameError
      return nil
    end
    # Johto remains locked without both libraries: no unverified travel.
    return nil unless defined?(::JSON) && ::JSON.respond_to?(:parse) &&
                      defined?(::Digest::SHA256)
    data = ::JSON.parse(File.read(JOHTO_INSTALL))
    return nil unless data.is_a?(Hash) && data["schema"] == 1 &&
                      data["region"] == "JOHTO" &&
                      data["status"] == "VERIFIED_PLAYABLE" &&
                      data["source_archive_sha256"].is_a?(String) &&
                      data["source_archive_sha256"].match?(/\A[a-f0-9]{64}\z/)
    checks = data["checks"]
    return nil unless checks.is_a?(Hash) &&
                      JOHTO_PROOFS.all? { |key| checks[key] == true }
    points = [data["start"], data["travel_point"], data["npc_point"]]
    return nil unless points.all? do |point|
      point.is_a?(Array) && point.length == 4 &&
        point.all? { |v| v.is_a?(Integer) } &&
        (600..999).include?(point[0]) &&
        point[1] >= 0 && point[2] >= 0 &&
        [2,4,6,8].include?(point[3]) &&
        pbRgssExists?(sprintf("Data/Map%03d.rxdata", point[0]))
    end
    return nil unless data["travel_point"][0] == data["npc_point"][0] &&
                      data["travel_point"][1, 2] != data["npc_point"][1, 2] &&
                      (data["travel_point"][1] - data["npc_point"][1]).abs +
                      (data["travel_point"][2] - data["npc_point"][2]).abs <= 3
    files = data["file_hashes"]
    required = ["Data/MapInfos.rxdata", "Data/Tilesets.rxdata"] +
               points.map { |point| sprintf("Data/Map%03d.rxdata", point[0]) }
    return nil unless files.is_a?(Hash) &&
                      required.all? { |name|
                        hash = files[name]
                        hash.is_a?(String) && hash.match?(/\A[a-f0-9]{64}\z/) &&
                          File.file?(name) && !File.symlink?(name) &&
                          Digest::SHA256.file(name).hexdigest == hash
                      }
    data
  rescue StandardError
    # No constant lookup for JSON::ParserError on limited Android Ruby.
    nil
  end

  # Private early-access install is NOT the 13-gate VERIFIED_PLAYABLE release.
  # The portable JoiPlay Ruby runtime may lack JSON and Digest. Read only the
  # installer-generated compact marker and check ALL 100 map files; never
  # mistake the old 82-map OFFLINE 12 ZIP for an installed campaign.
  JOHTO_PREVIEW = "Data/blue-johto-main-preview.json".freeze
  JOHTO_PREVIEW_READY = "Data/blue-johto-preview-ready.txt".freeze
  JOHTO_PREVIEW_SHA = "74e727875803f70b3c0598b6b88fe5d79717df849ba1b888fae0583c09202a49".freeze
  def self.johto_preview_proof
    return nil if %w[Kanto Johto Hoenn Sinnoh].any? { |label| File.file?("#{label} pilot.json") }
    return nil unless File.file?(JOHTO_PREVIEW) && !File.symlink?(JOHTO_PREVIEW) &&
                      File.file?(JOHTO_PREVIEW_READY) && !File.symlink?(JOHTO_PREVIEW_READY)
    json = File.read(JOHTO_PREVIEW, 30000)
    return nil unless json.match?(/"region"\s*:\s*"JOHTO"/) &&
                      json.match?(/"status"\s*:\s*"EXPERIMENTAL_PRIVATE_UNVERIFIED"/) &&
                      json.match?(/"source_bundle_sha256"\s*:\s*"#{JOHTO_PREVIEW_SHA}"/) &&
                      json.match?(/"native_gameplay_verified"\s*:\s*false/)
    values = File.read(JOHTO_PREVIEW_READY, 128).strip.split(",")
    return nil unless values.length == 11 &&
                      values[0, 2] == ["BLUE_JOHTO_PRIVATE_PREVIEW_V1", "100"]
    points = values[2..-1].map { |s| Integer(s, 10) rescue nil }
    return nil unless points == [674,6,7,600,10,26,600,10,25]
    return nil unless (600..699).all? { |id|
      pbRgssExists?(sprintf("Data/Map%03d.rxdata", id))
    }
    required = ["Data/MapInfos.rxdata", "Data/Tilesets.rxdata",
      "PBS/map_connections.txt", "PBS/trainers_johto.txt",
      "PBS/trainer_types_johto.txt", "PBS/map_metadata_johto_main.txt",
      "Plugins/ZZZZZ Blue Johto Main/Boot.rb"]
    return nil unless required.all? { |name| File.file?(name) && !File.symlink?(name) }
    {"start" => [674,6,7,2], "travel_point" => [600,10,26,2],
     "npc_point" => [600,10,25,2], "status" => "EXPERIMENTAL_PRIVATE_UNVERIFIED"}
  rescue StandardError
    nil
  end

  def self.johto_spawn
    # Early-access Johto starts in the shared save only when the local
    # private builder committed all 100 maps. This cannot satisfy the
    # independent final-release gate above.
    if (preview = johto_preview_proof)
      return preview["start"][0,3]
    end
    proof = johto_install_proof
    return nil unless proof && File.file?(JOHTO_MARKER) &&
                      !File.symlink?(JOHTO_MARKER)
    fields = File.read(JOHTO_MARKER).strip.split(",")
    return nil unless fields.length == 5 && fields[0] == "BLUE_JOHTO_START_V1" &&
                      fields[1] == "JOHTO"
    values = fields[2, 3].map { |part| Integer(part, 10) rescue nil }
    return nil unless values.all? { |part| part.is_a?(Integer) }
    map_id, x, y = values
    return nil unless [map_id, x, y, 2] == proof["start"]
    [map_id, x, y]
  rescue IOError, SystemCallError, ArgumentError
    nil
  end

  def self.johto_town_point
    proof = johto_install_proof || johto_preview_proof
    return nil unless proof && johto_spawn
    proof["travel_point"]
  end

  def self.johto_agent_point
    proof = johto_install_proof || johto_preview_proof
    return nil unless proof && johto_spawn
    proof["npc_point"]
  end

  # The installed package is also summarized in a tiny ASCII marker,
  # committed only after all map/PBS hashes pass. Ruby in some embedded mkxp
  # builds omits the JSON gem; this fallback still rejects stray map markers.
  def self.kanto_ready_gate?(spawn)
    path = "Data/blue-kanto-ready.txt"
    return false unless spawn && File.file?(path) && !File.symlink?(path)
    fields = File.read(path, 128).strip.split(",")
    fields.length == 3 && fields[0] == "BLUE_KANTO_READY_V1" &&
      ["142", "145", "151", "152", "156", "160", "165", "178", "182"].include?(fields[1]) && fields[2] == spawn[0].to_s
  rescue StandardError
    false
  end

  # The JoiPlay Ruby runtime can have no JSON gem *or* a JSON constant
  # without a working .parse method. Read the audited installer's exact
  # published 142/145/151/152/156-map registry if the native parser is unavailable.
  # Never unlock Kanto from just a ready marker or a few sample maps.
  def self.kanto_compact_maps(spawn)
    return nil unless kanto_ready_gate?(spawn) && File.file?(KANTO_INSTALL) &&
                      !File.symlink?(KANTO_INSTALL)
    raw = File.read(KANTO_INSTALL)
    return nil unless raw.match?(/"schema"\s*:\s*1\s*,/) &&
                      raw.match?(/"source"\s*:\s*"Essentials FRLG 21\.1"/)
    section = raw[/"maps"\s*:\s*\{([^}]*)\}/m, 1]
    return nil unless section
    pairs = section.scan(/"(\d+)"\s*:\s*(\d+)/)
    # Reject junk/partial entries instead of accepting a few regex matches.
    rest = section.gsub(/"(\d+)"\s*:\s*(\d+)/, "").gsub(/[\s,]/, "")
    # Preserve legacy 142-map Kanto installs while accepting only the
    # explicitly published append-only updates. The ready marker and JSON count
    # MUST agree; random or partial archives remain fail-closed.
    gate = File.read("Data/blue-kanto-ready.txt", 128).strip.split(",")
    expected_count = Integer(gate[1], 10)
    return nil unless [142, 145, 151, 152, 156, 160, 165, 178, 182].include?(expected_count)
    return nil unless rest.empty? && pairs.length == expected_count
    maps = {}
    pairs.each do |src, dst|
      id = Integer(dst, 10)
      return nil unless id > 0 && id < 1000 && !maps.key?(src)
      maps[src] = id
    end
    return nil unless maps.values.uniq.length == expected_count &&
                      maps["7"] == spawn[0] && maps["5"].is_a?(Integer)
    if expected_count >= 145
      return nil unless ["53", "54", "55"].all? { |source| maps[source].is_a?(Integer) }
    end
    if expected_count >= 151
      return nil unless (43..48).all? { |source| maps[source.to_s].is_a?(Integer) }
    end
    return nil if expected_count >= 152 && !maps["58"].is_a?(Integer)
    if expected_count >= 156
      return nil unless (68..71).all? { |source| maps[source.to_s].is_a?(Integer) }
      # Shared Sinnoh's reserved MapIDs cannot be claimed by the new Kanto
      # interiors, including on JoiPlay where JSON parsing is unavailable.
      return nil if (68..71).any? { |source| (452..595).include?(maps[source.to_s]) }
    end
    if expected_count >= 160
      return nil unless ["23","79","81","82"].all? { |source|
        maps[source].is_a?(Integer) && !(452..595).include?(maps[source]) }
    end
    rock_slots = {"86"=>604, "87"=>605, "88"=>606, "90"=>607, "91"=>608}
    if expected_count >= 165
      return nil unless rock_slots.all? { |source, id| maps[source] == id }
    end
    lavender = ((93..98).to_a + (100..106).to_a).each_with_index.to_h { |sid, index| [sid.to_s,609+index] }
    if expected_count >= 178
      return nil unless lavender.all? { |source,id| maps[source]==id }
    end
    if expected_count == 182
      celadon = {"125"=>276, "126"=>277, "127"=>278, "128"=>279}
      return nil unless celadon.all? { |source,id| maps[source] == id }
      return nil unless raw.match?(/"content_stage"\s*:\s*"K06_CELADON_SERVICES(?:_CI)?"/)
    end
    return nil unless maps.values.all? { |id|
      pbRgssExists?(sprintf("Data/Map%03d.rxdata", id))
    }
    maps
  rescue IOError, SystemCallError, ArgumentError
    nil
  end

  # Kanto must be genuinely merged into the MAIN installation before its
  # New Game option can start within the Decades executable. A standalone
  # pilot or a stray start marker is never sufficient.
  def self.kanto_integrated?
    return false if %w[Kanto Johto Hoenn Sinnoh].any? { |name|
      File.file?("#{name} pilot.json")
    }
    spawn = kanto_spawn
    return false unless spawn && File.file?(KANTO_INSTALL) && !File.symlink?(KANTO_INSTALL)
    required = [
      "Data/MapInfos.rxdata", "Data/Tilesets.rxdata",
      "PBS/encounters_kanto.txt", "PBS/trainers_kanto.txt",
      "PBS/trainer_types_kanto.txt", "PBS/map_metadata_kanto.txt",
      "PBS/map_connections_kanto.txt",
      "Data/blue-kanto-locale.dat", "Data/blue-kanto-npc-dialogues.dat",
      "Data/blue-kanto-pewter-route3-gate.txt",
      "Data/blue-kanto-pewter-mom-sprite.txt",
      "Data/blue-kanto-viridian-route2-line.txt",
      "Data/blue-kanto-silph-floors.txt",
      "Plugins/ZZZZZ Blue Kanto Pilot/KantoPilot.rb"
    ]
    return false unless required.all? { |name| File.file?(name) }
    # No Ruby JSON dependency here: JoiPlay may expose a partial JSON
    # implementation which reports success but returns unusable data. The
    # 142/145-map scan above is stricter and is tied to the installer ready gate.
    !kanto_compact_maps(spawn).nil?
  rescue StandardError
    false
  end

  # This is an in-memory request, not a save flag: the game only commits the
  # chosen starting region after the native new-game values are initialized.
  def self.sinnoh_shared_points
    path = "Data/blue-sinnoh-shared.txt"
    return nil unless File.file?(path) && !File.symlink?(path) && File.size(path) < 2048
    return nil unless defined?(BlueSinnohSharedEvents) && BlueSinnohSharedEvents.ready?
    return nil unless File.file?("Data/blue-sinnoh-shared.json") &&
      !File.exist?("Data/blue-compile-request.txt") && !File.exist?("sinnoh-experimental-qa.json")
    header, *rows = File.readlines(path, chomp: true)
    return nil unless header == "BLUE_SINNOH_SHARED_V1" && rows.length == 4 &&
      rows.all? { |line| line.match?(/\A[0-9]+(?:,[0-9]+)*\z/) }
    start, arrival, agent, ids = rows.map { |line| line.split(",").map(&:to_i) }
    return nil unless ids.length == 144 && ids == ids.sort.uniq &&
      ids.all? { |id| (442..599).cover?(id) && pbRgssExists?(sprintf("Data/Map%03d.rxdata",id)) }
    return nil unless [start, arrival, agent].all? { |point| point.length == 3 && ids.include?(point[0]) }
    distance = (arrival[1]-agent[1]).abs + (arrival[2]-agent[2]).abs
    return nil unless arrival[0] == agent[0] && (1..4).cover?(distance)
    [start, arrival + [2], agent]
  rescue StandardError, LoadError
    nil
  end

  def self.sinnoh_spawn
    sinnoh_shared_points&.first
  end

  # G01Q opening scope, not full Galar or an installer ready flag. Only the
  # separately staged, verified candidate writes this manifest. No existing
  # copy is opted in by this source change.
  GALAR_OPENING_READY = "Data/blue-galar-opening-qa-ready.txt".freeze
  GALAR_OPENING_PREDECESSOR = "0a3b5d9b8bd89eef6d5e2f3118a6621ff9f10f61".freeze
  GALAR_OPENING_POINT = [7021,7,7].freeze
  GALAR_OPENING_ROLES = {
    7021=>[39,14,"QA_Galar_Home_7021"].freeze,
    7000=>[51,33,"QA_Galar_Peer_7000"].freeze,
    7011=>[30,26,"QA_Galar_Peer_7011"].freeze,
    7001=>[56,47,"QA_Galar_Peer_7001"].freeze
  }.freeze
  GALAR_OPENING_FILES = (%w[Data/MapInfos.rxdata Data/Tilesets.rxdata Data/map_connections.dat
                            Graphics/Characters/NPC_SWSH_Leon.png] +
    GALAR_OPENING_ROLES.keys.map { |id| "Data/Map#{id}.rxdata" } +
    GALAR_OPENING_ROLES.values.map { |_,_,role| "Graphics/Tilesets/#{role}.png" }).sort.freeze

  def self.galar_spawn
    return nil unless defined?(Zlib) && Zlib.respond_to?(:crc32) &&
                      defined?(BlueGalarApprovedOpening) &&
                      BlueGalarApprovedOpening.respond_to?(:start_prologue!) &&
                      defined?(BlueRegions) && BlueRegions.known?("GALAR") &&
                      !%w[Kanto Johto Hoenn Sinnoh].any? { |n| File.exist?("#{n} pilot.json") } &&
                      !File.exist?("sinnoh-experimental-qa.json") &&
                      File.file?(GALAR_OPENING_READY) && !File.symlink?(GALAR_OPENING_READY)
    source = File.binread(GALAR_OPENING_READY,4097)
    return nil if source.bytesize > 4096
    version,head,point,*rows = source.lines.map(&:chomp)
    return nil unless version=="BLUE_GALAR_OPENING_SHARED_QA_V1" && head==GALAR_OPENING_PREDECESSOR &&
                      point=="7021,7,7" && rows.length==GALAR_OPENING_FILES.length
    rows.zip(GALAR_OPENING_FILES).each do |row,path|
      got, count, crc = row.split("|",-1)
      return nil unless got==path && row==[got,count,crc].join("|") &&
        count&.match?(/\A[1-9][0-9]{0,6}\z/) && crc&.match?(/\A[0-9a-f]{8}\z/) &&
        File.file?(path) && !File.symlink?(path) && File.size(path)==count.to_i &&
        Zlib.crc32(File.binread(path,count.to_i+1))==crc.to_i(16)
    end
    infos = load_data("Data/MapInfos.rxdata")
    roles = load_data("Data/Tilesets.rxdata")
    graph = load_data("Data/map_connections.dat")
    return nil unless graph.select { |row| (row.values_at(0,3) & GALAR_OPENING_ROLES.keys).any? } ==
      [[7000,"N",32,7011,"S",14],[7011,"N",17,7001,"S",16]]
    GALAR_OPENING_ROLES.each do |id, spec|
      map = load_data("Data/Map#{id}.rxdata")
      role = roles[map.tileset_id]
      return nil unless infos[id] && role && role.tileset_name==spec[2] &&
                         [map.width,map.height]==spec[0,2] && map.encounter_list.empty?
      expected = case id
                 when 7000 then [1,2]
                 when 7001 then [2]
                 when 7021 then [1]
                 else []
                 end
      return nil unless map.events.keys.sort==expected
      if id==7001 || id==7000
        actor=map.events[2]
        label = id==7001 ? :meeting : :yard
        xy = id==7001 ? [14,41] : [42,15]
        page=actor.pages.first
        return nil unless actor.name==BlueGalarApprovedOpening::ACTOR_NAMES.fetch(label) &&
          [actor.x,actor.y]==xy && actor.pages.length==1 && page.trigger==0 &&
          page.graphic.character_name=="NPC_SWSH_Leon" && page.list.map(&:code)==[355,0]
      end
      if id==7021 || id==7000
        door=map.events[1]
        coords = id==7021 ? [14,13] : [9,17]
        to = id==7021 ? [0,7000,9,18,2,0] : [0,7021,14,12,8,0]
        page=door.pages.first
        return nil unless [door.x,door.y]==coords && door.pages.length==1 &&
          page.trigger==0 && page.list.map(&:code)==[201,0] && page.list[0].parameters==to
      end
      if id==7021
        return nil if (role.passages[map.data[7,7,0]] & 15)==15
      end
    end
    GALAR_OPENING_POINT.dup
  rescue LoadError, StandardError
    nil
  end

  def self.request_initial(region)
    return false unless %w[DECADES KANTO JOHTO HOENN SINNOH GALAR].include?(region)
    return false if region == "KANTO" && !kanto_integrated?
    return false if region == "HOENN" && !hoenn_integrated?
    return false if region == "JOHTO" && !johto_spawn
    return false if region == "SINNOH" && !sinnoh_spawn
    return false if region == "GALAR" && !galar_spawn
    @requested_initial = region
    @title_region_chosen = true
    true
  end

  def self.playable?(region)
    region == "DECADES" ||
      (region == "KANTO" && !kanto_spawn.nil?) ||
      (region == "JOHTO" && !johto_spawn.nil?) ||
      (region == "HOENN" && !hoenn_spawn.nil?) ||
      (region == "SINNOH" && !sinnoh_spawn.nil?)
  end

  def self.choose_initial
    return "KANTO" if File.file?("Kanto pilot.json") && kanto_spawn
    return "JOHTO" if File.file?("Johto pilot.json") && johto_spawn
    return "HOENN" if File.file?("Hoenn pilot.json") && hoenn_pilot_spawn
    return "KANTO" if @requested_initial == "KANTO" && kanto_integrated?
    return "HOENN" if @requested_initial == "HOENN" && hoenn_integrated?
    return "JOHTO" if @requested_initial == "JOHTO" && johto_spawn
    return "SINNOH" if @requested_initial == "SINNOH" && sinnoh_spawn
    return "GALAR" if @requested_initial == "GALAR"
    "DECADES"
  end

  def self.story_spawn
    # The title screen already asked which region to start in. Never ask
    # again during the Decades Story Mode introduction.
    return nil if @title_region_chosen
    return nil unless $game_temp&.begun_new_game && $game_map.map_id == $data_system.start_map_id
    return nil unless BlueRegions.snapshot&.fetch("initial", nil) == "DECADES"

    destinations = {"Decades" => nil}
    kanto = kanto_spawn
    johto = johto_spawn
    hoenn = hoenn_spawn
    destinations["Kanto"] = ["KANTO", kanto] if kanto
    destinations["Johto"] = ["JOHTO", johto] if johto
    destinations["Hoenn"] = ["HOENN", hoenn] if hoenn
    sinnoh = sinnoh_spawn
    destinations["Sinnoh"] = ["SINNOH", sinnoh] if sinnoh
    return nil if destinations.length == 1

    choice = pbMessage(_INTL("Em qual região você quer começar o Modo História?"),
                       destinations.keys, 1)
    return nil unless choice && choice >= 0
    destinations.values[choice]
  end

  # Use the REAL Decades System.rxdata start coordinates, not a guessed
  # town or a copied FRLG location. Store only as a future destination,
  # unlocked by the authentic Kanto League event.
  def self.native_decades_start
    return nil unless $data_system
    point = [$data_system.start_map_id, $data_system.start_x, $data_system.start_y]
    return nil unless point.all? { |v| v.is_a?(Integer) } &&
                      point[0] > 0 && point[1] >= 0 && point[2] >= 0
    return nil unless pbRgssExists?(sprintf("Data/Map%03d.rxdata", point[0]))
    point + [2]
  end

  def self.prepare_regional_story(region)
    $PokemonGlobal.blue_regions = BlueRegions.new_state(region)
    BlueStory.choose_mode(:story)
    BlueCampaign.begin_journey(false)
    $PokemonGlobal.blue_traditional_starters = true
    $PokemonGlobal.blue_campaign_departure = false
  end

  def self.enter_story_region(region, spawn)
    prepare_regional_story(region)
    pbFadeOutIn do
      $game_screen.pictures[1].erase
      pbToneChangeAll(Tone.new(0, 0, 0, 0), 0)
      $game_player.transparent = false
      $game_player.refresh_charset
      BlueRegionTravel.move_to([*spawn, 2])
    end
  end

  def self.select_and_prepare
    return unless @new_game && $PokemonGlobal
    # Called only AFTER the native SaveData new-game initialization, and BEFORE
    # the native map factory chooses the starting map.
    region = choose_initial
    spawn = case region
            when "KANTO" then kanto_spawn
            when "JOHTO" then johto_spawn
            when "HOENN" then hoenn_spawn
            when "SINNOH" then sinnoh_spawn
            when "GALAR" then galar_spawn
            end
    raise "Galar opening readiness disappeared during New Game" if region == "GALAR" && !spawn
    region = "DECADES" unless region == "DECADES" || spawn
    if region == "DECADES"
      # New Game's REGION choice is the only setup menu. Keep Decades' native
      # intro/events and their story flags, but silently take the standard
      # character, Story Mode and traditional starters instead of reopening
      # its legacy character/mode/mechanics configuration screens.
      prepare_regional_story(region)
      $PokemonGlobal.blue_regions["decades_auto_intro"] = true
      $PokemonGlobal.blue_regions["decades_auto_starter_index"] = 0
      if $game_player && defined?(pbChangePlayer)
        pbChangePlayer(0)
        $game_player.transparent = false if $game_player.respond_to?(:transparent=)
        $game_player.refresh_charset if $game_player.respond_to?(:refresh_charset)
      end
      return
    end

    # A campaign started in ANY integrated region must be able to visit
    # Decades without winning a League. Capture its real native start while
    # System.rxdata still contains Decades coordinates. Isolated pilot copies
    # must never forge a shared Decades destination.
    isolated = %w[Kanto Johto Hoenn Sinnoh].any? { |name| File.file?("#{name} pilot.json") }
    decades_start = native_decades_start unless isolated
    prepare_regional_story(region)
    $PokemonGlobal.blue_regions["decades_first_arrival"] = decades_start if decades_start
    if region == "KANTO"
      # Both integrated Kanto and the isolated pilot start walking. Mom gives
      # Running Shoes only after the authored Brock / Route 3 scene.
      # These changes affect only the newly created Kanto save.
      $player.has_running_shoes = false if $player && $player.respond_to?(:has_running_shoes=)
      if $game_player
        pbChangePlayer(1)
        $game_player.refresh_charset
      end
      $PokemonGlobal.blue_regions["pilot_profile_pending"] = true
    elsif region == "JOHTO"
      # Use a consistent Johto overworld character without showing another
      # profile/mode selection or changing the shared save directory.
      if $game_player && defined?(pbChangePlayer)
        pbChangePlayer(3)
        $game_player.refresh_charset
        $game_player.transparent = false
      end
    elsif region == "HOENN"
      # The authored Hoenn bedroom profile event expects this regional flag.
      # Never copy an isolated pilot's save or overwrite global quest flags.
      $PokemonGlobal.blue_regions["hoenn_pilot"] = {"profile_pending" => true}
    end
    $data_system.start_map_id, $data_system.start_x, $data_system.start_y = spawn
  end

  def self.begin_galar_opening!
    opening = BlueGalarApprovedOpening
    # Keep one binding set for this runtime, but create progress for the fresh
    # player only now. The immutable bindings apply to this exact QA topology.
    unless @galar_opening_bound
      opening.attach!(
        meeting: {map:7001,id:2,xy:[14,41],approach:[14,42],direction:8},
        yard:    {map:7000,id:2,xy:[42,15],approach:[42,16],direction:8})
      @galar_opening_bound = true
    end
    opening.start_prologue!
  end

  def self.with_new_game
    # A loaded save calls Game.load, not Game.start_new. This scope prevents any
    # new region prompts during startup, save migration or load.
    original = nil
    if $data_system
      original = [$data_system.start_map_id, $data_system.start_x, $data_system.start_y]
    end
    if @requested_initial == "GALAR" && !galar_spawn
      raise "Galar opening readiness disappeared before New Game"
    end
    @new_game = true
    result = yield
    if @requested_initial == "GALAR"
      raise "Galar New Game did not enter the exact verified opening" unless
        $game_map && $game_player && [$game_map.map_id,$game_player.x,$game_player.y]==GALAR_OPENING_POINT &&
        begin_galar_opening!
    end
    result
  ensure
    if original && $data_system
      $data_system.start_map_id, $data_system.start_x, $data_system.start_y = original
    end
    @new_game = false
    @requested_initial = nil
  end

  # Only the first, genuine Decades New Game introduction is automated.
  # Loaded saves, Kanto/Johto profiles and inter-region arrival NPCs remain
  # untouched. The title screen REGION picker still belongs to the player.
  def self.decades_auto_intro?
    state = $PokemonGlobal && $PokemonGlobal.blue_regions
    state.is_a?(Hash) && state["initial"] == "DECADES" &&
      state["current"] == "DECADES" && state["decades_auto_intro"] &&
      $game_map && $data_system && $game_map.map_id == $data_system.start_map_id
  end

  def self.default_decades_intro_choice(labels)
    # Use original event choice indices, not reordered display indices:
    # RPG Maker's command_402 checks these indices to run the correct branch.
    preferred = [
      /\A(?:Story Mode|Begin Story Mode|Modo Hist[oó]ria|Come[cç]ar Hist[oó]ria)\z/i,
      /Traditional Starters|Iniciais Tradicionais/i,
      /Intended Soundtrack|Trilha Sonora Original/i,
      /Yes|Sim/i
    ]
    preferred.each do |pattern|
      index = labels.index { |text| text.to_s.match?(pattern) }
      return index if index
    end
    # A new game without manual setup uses its first affirmative option;
    # never choose Cancel/Back/No as an accidental default.
    labels.index { |text| text.to_s !~ /\A(?:Cancel|Back|No|Voltar|N[aã]o)\z/i } || 0
  end

  module DecadesAutoChoices
    def command_102
      if BlueRegionStart.decades_auto_intro? && @map_id == $data_system.start_map_id &&
         @parameters && @parameters[0].is_a?(Array) && !@parameters[0].empty?
        options = @parameters[0]
        choice = BlueRegionStart.default_decades_intro_choice(options)
        @branch ||= {}
        @branch[@list[@index].indent] = choice
        return true
      end
      super
    end
  end

  module DecadesAutoProfile
    def pbCharacterSelect(*args)
      return super unless BlueRegionStart.decades_auto_intro?
      pbChangePlayer(0)
      $game_player.transparent = false if $game_player.respond_to?(:transparent=)
      $game_player.refresh_charset if $game_player.respond_to?(:refresh_charset)
      true
    end

    def pbPokemonSelection(list, must_choose=true, settings=nil)
      return super unless BlueRegionStart.decades_auto_intro?
      # Preserve Decades' native event flow: it will add the returned Pokemon
      # normally. Choose conventional starters with no selection UI, once
      # per call, rather than placing fabricated Pokemon directly in storage.
      return super unless list.to_s.match?(/\A(?:Traditional_Starters|All_Starters)\z/i)
      state = $PokemonGlobal.blue_regions
      roster = [:BULBASAUR, :CHARMANDER, :SQUIRTLE]
      index = state["decades_auto_starter_index"].to_i
      species = roster[index % roster.length]
      return super unless defined?(GameData::Species) &&
                          GameData::Species.exists?(species) && defined?(Pokemon)
      pokemon = Pokemon.new(species, 5, $player)
      state["decades_auto_starter_index"] = index + 1
      pokemon
    end
  end

  module DecadesIntroExit
    def setup(*args)
      result = super
      state = $PokemonGlobal && $PokemonGlobal.blue_regions
      if state.is_a?(Hash) && state["decades_auto_intro"] && $data_system &&
         map_id != $data_system.start_map_id
        state.delete("decades_auto_intro")
        state.delete("decades_auto_starter_index")
      end
      result
    end
  end

  module NewGame
    def start_new(*args)
      BlueRegionStart.with_new_game { super }
    end
  end

  module SaveValues
    def load_new_game_values(*args)
      result = super
      BlueRegionStart.select_and_prepare
      result
    end
  end

  def self.install
    return if @installed
    Game.singleton_class.prepend(NewGame)
    SaveData.singleton_class.prepend(SaveValues)
    Interpreter.prepend(DecadesAutoChoices) if defined?(Interpreter) &&
      !Interpreter.ancestors.include?(DecadesAutoChoices)
    Object.prepend(DecadesAutoProfile) unless Object.ancestors.include?(DecadesAutoProfile)
    Game_Map.prepend(DecadesIntroExit) if defined?(Game_Map) &&
      !Game_Map.ancestors.include?(DecadesIntroExit)
    @installed = true
  end
end
