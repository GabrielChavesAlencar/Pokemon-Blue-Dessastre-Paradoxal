# Installed last. The regional save can disagree with the physical map during visits.
module MapIDRegionMusic
  TRACKS = __CUES__.freeze
  FIELD = __MAP_CUES__.freeze
  DAY_ONLY = [:DPPT28,:DPPT40,:DPPT79,:DPPT80].freeze
  BATTLES = {
    "Johto"  => {wild: :HGSS110, wild_win: :HGSS111, trainer: :HGSS118,
                 gym: :HGSS143, gym_win: :HGSS144},
    "Hoenn"  => {wild: :ORAS8, wild_win: :ORAS9, trainer: :ORAS17,
                 trainer_win: :ORAS18, gym: :ORAS48, gym_win: :ORAS49},
    "Sinnoh" => {wild: :DPPT11, wild_win: :DPPT12, trainer: :DPPT23,
                 trainer_win: :DPPT24, gym: :DPPT35, gym_win: :DPPT36},
    "Kalos"  => {wild: :XY16, wild_win: :XY17, trainer: :XY21,
                 trainer_win: :XY22, gym: :XY29, gym_win: :XY30},
    "Alola"  => {trainer: :SM25, trainer_win: :SM26},
    "Galar"  => {trainer: :SwSh24, trainer_win: :SwSh25,
                 gym: :SwSh60, gym_win: :SwSh62}
  }.freeze
  TYPES = {
    "Johto" => {BLUE_JOHTO_RIVAL: :HGSS138, BLUE_JOHTO_FALKNER: :HGSS143},
    "Sinnoh" => {BLUE_SINNOH_RIVAL: :DPPT29}
  }.freeze

  def self.audio(key, victory=false)
    name,size = TRACKS.fetch(key)
    path = "Audio/BGM/"+name
    return nil unless BlueMusic.valid_track?(name) && !File.symlink?(path) && File.size(path)==size
    RPG::AudioFile.new(victory ? "../../Audio/BGM/"+name : name,85,100)
  rescue SystemCallError
    nil
  end

  module MapDefaults
    def apply_map(world)
      result = super
      key = world && MapIDRegionMusic::FIELD[world.map_id]
      return result unless key && !BlueMusic.entry("map",world.map_id)
      return result if MapIDRegionMusic::DAY_ONLY.include?(key) && PBDayNight.isNight?
      data = world.instance_variable_get(:@map)
      return result unless data && !data.autoplay_bgm && data.bgm.name.to_s.empty?
      cue = MapIDRegionMusic.audio(key)
      if cue
        data.bgm = cue
        data.autoplay_bgm = true
      end
      result
    end
  end

  def self.choose(kind, trainers=nil)
    region = MapIDRegional.current
    defaults = BATTLES[region]
    if region=="Kitakami" && $game_map&.map_id==8063 && kind==:trainer
      list = trainers.is_a?(Array) ? trainers : [trainers]
      actor = list.first
      if list.size==1 && actor.respond_to?(:trainer_type) && actor.trainer_type==:PALDEA_QA_CARMINE &&
          actor.respond_to?(:name) && actor.name=="Carmine"
        defaults = {trainer: :SVCarmine}
      end
    end
    # BW1's embedded resolver also needs to respect explicit event music.
    return yield unless defaults || region=="Unova" || region=="Paldea"
    victory = [:trainer_win,:wild_win].include?(kind)
    event = victory ? $PokemonGlobal&.nextBattleVictoryBGM : $PokemonGlobal&.nextBattleBGM
    return event.clone if event
    group = kind
    type = nil
    if [:trainer,:trainer_win].include?(kind)
      list = trainers.is_a?(Array) ? trainers : [trainers]
      opponent = list.first
      type = opponent.respond_to?(:trainer_type) ? opponent.trainer_type : opponent
      type = type.id if type.respond_to?(:id)
      type = nil if list.size != 1
      if BlueMusic.trainer_category(trainers)=="gym" || (region=="Johto" && type==:BLUE_JOHTO_FALKNER)
        group = victory ? :gym_win : :gym
      end
    end
    option = victory ? (kind==:wild_win ? "wildVictory" : "trainerVictory") : group.to_s
    row = BlueMusic.entry("global",option)
    if row && !BlueMusic.kanto_factory_pool?(option,row)
      chosen = BlueMusic.audio_for("global",option)
      if chosen
        chosen.name = "../../Audio/BGM/"+chosen.name if victory && !chosen.name.empty?
        return chosen
      end
      return yield
    end
    return yield unless defaults
    key = TYPES.dig(region,type) if kind==:trainer
    key ||= defaults[group]
    return yield unless key
    audio(key,victory) || RPG::AudioFile.new("",0,100)
  end

  # The legacy HGSS resolver checks pre-remap IDs 600..681. Let the native
  # listener call super so it cannot intercept a Kanto route after a transfer.
  module OldJohto
    def hgss_battle_audio(*args,**kwargs)
      nil
    end
  end

  module BattleDefaults
    private
    def pbGetWildBattleBGM(*args,**kw)
      MapIDRegionMusic.choose(:wild) { super }
    end
    def pbGetTrainerBattleBGM(*args,**kw)
      MapIDRegionMusic.choose(:trainer,args.first) { super }
    end
    def pbGetTrainerBattleBGMFromType(*args,**kw)
      MapIDRegionMusic.choose(:trainer,args.first) { super }
    end
    def pbGetWildVictoryBGM(*args,**kw)
      MapIDRegionMusic.choose(:wild_win) { super }
    end
    def pbGetTrainerVictoryBGM(*args,**kw)
      MapIDRegionMusic.choose(:trainer_win,args.first) { super }
    end
  end
end

BlueJohtoPilot.singleton_class.prepend(MapIDRegionMusic::OldJohto) if defined?(BlueJohtoPilot)
BlueMusic.singleton_class.prepend(MapIDRegionMusic::MapDefaults)
Object.prepend(MapIDRegionMusic::BattleDefaults)
