# No fallback edition. Before the rescue, the local story has no bound edition.
load "Data/MapIDHabitat.rb"
raise "Terrain 241 occupied" if GameData::TerrainTag::DATA.key?(241)
GameData::TerrainTag.register(id: :MapIDPrairie,id_number:241,land_wild_encounters:true)
BluePaldeaHabitat.bind!(MAPID_HABITATS,terrain_number:241,
  edition: -> {
    state = $PokemonGlobal&.instance_variable_get(:@blue_paldea_sv_opening_v1)
    state.is_a?(Hash) ? state["poco_rescue_version"] : nil
  },
  daypart: -> {
    time = pbGetTimeNow
    next "morning" if PBDayNight.isMorning?(time)
    next "evening" if PBDayNight.isEvening?(time)
    PBDayNight.isNight?(time) ? "night" : "day"
  },
  map_digest: ->(id) {
    BlueMapIDHoennReleaseDigests.sha256(File.binread(format("Data/Map%03d.rxdata",id)))
  })
