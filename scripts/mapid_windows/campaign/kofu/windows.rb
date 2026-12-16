# Windows. The in-memory item records have to exist before opening a restored bag.
if defined?(GameData::Item)
  raise "Kofu wallet conflict" unless PaldeaKofuMarket.item
  raise "Kofu TM022 conflict" unless PaldeaCascarrafaKofu.prepare_tm
end

# Scope battle music to these two owned calls. Explicit events and user settings win.
module MapIDKofuScore
  TRACKS = {
    8006=>["Pokemon SV Gym Leader Battle.ogg","Pokemon SV Gym Leader Victory.ogg"],
    8007=>["Blue_Paldea_SV_039.ogg","Blue_Paldea_SV_040.ogg"]
  }.freeze
  def self.playing(mid)
    old=Thread.current[:mapid_kofu_duel]
    Thread.current[:mapid_kofu_duel]=mid
    yield
  ensure
    Thread.current[:mapid_kofu_duel]=old
  end
  def self.cue(victory)
    mid=Thread.current[:mapid_kofu_duel]
    return unless mid && $game_map&.map_id==mid && TRACKS.key?(mid)
    explicit=victory ? $PokemonGlobal&.nextBattleVictoryBGM : $PokemonGlobal&.nextBattleBGM
    return explicit.clone if explicit
    group=victory ? "trainerVictory" : (mid==8006 ? "gym" : "trainer")
    pref=BlueMusic.entry("global",group)
    return if pref && !BlueMusic.kanto_factory_pool?(group,pref)
    name=TRACKS.fetch(mid)[victory ? 1 : 0]
    return unless BlueMusic.valid_track?(name)
    RPG::AudioFile.new(victory ? "../../Audio/BGM/"+name : name,85,100)
  end
  module Hooks
    private
    def pbGetTrainerBattleBGM(*args,**kw)
      MapIDKofuScore.cue(false) || super
    end
    def pbGetTrainerBattleBGMFromType(*args,**kw)
      MapIDKofuScore.cue(false) || super
    end
    def pbGetTrainerVictoryBGM(*args,**kw)
      MapIDKofuScore.cue(true) || super
    end
  end
end
Object.prepend(MapIDKofuScore::Hooks)
