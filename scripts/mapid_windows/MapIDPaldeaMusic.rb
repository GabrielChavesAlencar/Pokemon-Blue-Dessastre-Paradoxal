# Windows counterpart to the eleven-map opening contract at d52dedcc.
# No mobile mount, init hook or save state is used here.
module MapIDPaldeaMusic
  FIELD = {8000=>4,8001=>26,8002=>28,8003=>26,8012=>27,8013=>27,
           8014=>27,8027=>3,8028=>9,8029=>15,8031=>32}.freeze
  RIVALS = {8000=>[:PALDEAN_SV_NEMONA,"Nemona",7],
            8012=>[:PALDEAN_SV_NEMONA,"Nemona",7],
            8028=>[:PALDEA_QA_ARVEN,"Arven",19]}.freeze
  OPTIONS = {wild:"wild",trainer:"trainer",wild_win:"wildVictory",trainer_win:"trainerVictory"}.freeze
  MEDIA = __MAPID_VERIFIED_MEDIA__.freeze

  def self.stamp(path)
    stat = File.stat(path)
    [stat.size,stat.mtime.to_i,stat.ctime.to_i]
  end

  def self.track(number, victory=false)
    name = format("Blue_Paldea_SV_%03d.ogg",number)
    path = "Audio/BGM/"+name
    return RPG::AudioFile.new("",0,100) unless MEDIA.key?(number) &&
      BlueMusic.valid_track?(name) && !File.symlink?(path) && File.size(path)==MEDIA[number][0] &&
      (!@verified || @verified[number]==stamp(path))
    RPG::AudioFile.new(victory ? "../../Audio/BGM/"+name : name,80,100)
  rescue SystemCallError
    RPG::AudioFile.new("",0,100)
  end

  def self.verify
    raise "MapID: índice de Paldea inválido" unless
      FIELD.keys.all? { |id| MapIDRegional.owner(id)=="Paldea" }
    checked = {}
    MEDIA.each do |number,(size,sample)|
      name = track(number).name
      raise "MapID: faixa #{number} ausente" if name.empty?
      checked[number] = stamp("Audio/BGM/"+name)
      raw = File.open("Audio/BGM/"+name,"rb") do |f|
        [0,(size-1024)/2,size-1024].map { |offset| f.seek(offset); f.read(1024) }.join
      end
      raise "MapID: faixa #{number} alterada" unless raw.start_with?("OggS") &&
        BlueMapIDHoennReleaseDigests.sha256(raw)==sample && checked[number]==stamp("Audio/BGM/"+name)
    end
    @verified = checked.freeze
  end

  def self.choose(kind,previous,opponents=nil)
    map = $game_map&.map_id
    return previous unless FIELD.key?(map)
    victory = [:trainer_win,:wild_win].include?(kind)
    override = victory ? :nextBattleVictoryBGM : :nextBattleBGM
    return previous if $PokemonGlobal&.respond_to?(override) && $PokemonGlobal.public_send(override)
    pref = BlueMusic.entry("global",OPTIONS.fetch(kind))
    return previous if pref && %w[mute custom].include?(pref[1])
    return previous if previous.respond_to?(:name) && previous.name.to_s.empty?
    return previous if previous.respond_to?(:name) && previous.name.to_s.include?("Blue_Paldea_SV_")
    number = case kind
             when :wild then (8012..8014).cover?(map) ? 21 : 10
             when :wild_win then 11
             when :trainer_win then 40
             when :trainer
               row = RIVALS[map]
               list = opponents.is_a?(Array) ? opponents : [opponents]
               npc = list.first
               if row && list.length==1 && npc.is_a?(NPCTrainer) &&
                   npc.trainer_type==row[0] && npc.name==row[1]
                 row[2]
               else
                 39
               end
             end
    track(number,victory)
  end

  module Field
    def apply_map(world)
      result = super
      cue = world && FIELD[world.map_id]
      if cue && !BlueMusic.entry("map",world.map_id)
        data = world.instance_variable_get(:@map)
        if data
          data.bgm = MapIDPaldeaMusic.track(cue)
          data.autoplay_bgm = true
        end
      end
      result
    end
  end

  module BattleMusic
    private
    def pbGetWildBattleBGM(*args,**kw)
      MapIDPaldeaMusic.choose(:wild,super)
    end
    def pbGetTrainerBattleBGM(*args,**kw)
      MapIDPaldeaMusic.choose(:trainer,super,args.first)
    end
    def pbGetTrainerBattleBGMFromType(*args,**kw)
      MapIDPaldeaMusic.choose(:trainer,super)
    end
    def pbGetWildVictoryBGM(*args,**kw)
      MapIDPaldeaMusic.choose(:wild_win,super)
    end
    def pbGetTrainerVictoryBGM(*args,**kw)
      MapIDPaldeaMusic.choose(:trainer_win,super)
    end
  end
end
MapIDPaldeaMusic.verify
BlueMusic.singleton_class.prepend(MapIDPaldeaMusic::Field)
Object.prepend(MapIDPaldeaMusic::BattleMusic)
