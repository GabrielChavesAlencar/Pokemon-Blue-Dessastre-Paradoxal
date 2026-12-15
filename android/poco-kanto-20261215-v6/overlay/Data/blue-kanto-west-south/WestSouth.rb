module BlueKantoWestSouth
  ROOT="Data/blue-kanto-west-south/"
  MAIN=[352,*358..365,369,650,651,652].freeze
  EXISTING=[352,*358..365,369].freeze
  def self.report(value)
    File.open(ROOT+"runtime-status.txt","ab"){|f|f.puts(value.to_s)}
  rescue IOError, SystemCallError
    nil
  end
  def self.mine?(mid,eid)
    $game_map && $game_map.map_id==mid && $game_map.events.key?(eid)
  end
  def self.clear(mid,ids)
    ids.each{|id|$game_self_switches[[mid,id,"A"]]=true}
    $game_map.need_refresh=true
  end
  def self.pickup(mid,event,kind)
    return false unless mine?(mid,event) && GameData::Item.exists?(kind) && $bag
    return false if $game_self_switches[[mid,event,"A"]]
    return false unless pbReceiveItem(kind)
    clear(mid,[event])
    true
  end
  def self.fight(mid,event)
    return false unless mine?(mid,event) && $player
    dest=@event_teams[[mid,event]]
    return false unless dest
    type,name,ids=dest
    return false if ids.any?{|id|$game_self_switches[[mid,id,"A"]]}
    able=$player.party.count{|p| p && !p.egg? && !p.fainted?}
    return false if able<1
    if ids.length==2
      if able<2
        pbMessage(_INTL("Traga dois Pokemon em condicao de batalhar."))
        return false
      end
      setBattleRule("double")
    end
    result=TrainerBattle.start(type,name,0)
    if result
      clear(mid,ids)
      report("TRAINER_WON #{mid}/#{event} #{name}")
    end
    result
  end
  def self.snorlax
    return false unless mine?(650,1)
    return false if $game_self_switches[[650,1,"A"]]
    unless $bag && $bag.has?(:POKEFLUTE)
      pbMessage(_INTL("Snorlax bloqueia o caminho. Um som conhecido pode acorda-lo."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Usar a Poke Flauta?"))
    Pokemon.play_cry(:SNORLAX)
    result=WildBattle.start(:SNORLAX,30)
    clear(650,[1]) if result
    result
  end
  def self.refresh(map)
    return false unless map && EXISTING.include?(map.map_id)
    id=map.map_id
    return true if map.instance_variable_defined?(:@blue_kanto_west_20261214)
    rp=map.instance_variable_get(:@map)
    fresh=load_data("Data/Map%03d.rxdata" % id)
    return false unless rp && [rp.width,rp.height,rp.tileset_id]==[fresh.width,fresh.height,fresh.tileset_id]
    return false unless Marshal.dump(rp.data)==Marshal.dump(fresh.data)
    rp.bgm=fresh.bgm;rp.autoplay_bgm=fresh.autoplay_bgm
    BlueMusic.apply_map(map) if defined?(PocoAudio)
    if id==365 || id==369
      fresh.events.each do |ev_id,defn|
        next if map.events.key?(ev_id) || rp.events.key?(ev_id)
        rp.events[ev_id]=defn
        map.events[ev_id]=Game_Event.new(id,defn,map)
      end
    end
    map.instance_variable_set(:@blue_kanto_west_20261214,true)
    true
  end
  module Cached
    def load_map(*args)
      result=super
      BlueKantoWestSouth.refresh($game_map)
      result
    end
  end
  module Names
    def pbGetMapNameFromId(id)
      result=BlueKantoWestSouth.local_map_name(id)
      result || super
    end
    def pbGetBasicMapNameFromId(id)
      result=BlueKantoWestSouth.local_map_name(id)
      result || super
    end
    private :pbGetMapNameFromId, :pbGetBasicMapNameFromId
  end
  def self.local_map_name(id)
    @new_index && @new_index[id]&.name&.dup
  end
  module SouthConnection
    def getMapConnections
      rows=super
      a=352;b=650
      return rows unless rows.is_a?(Array) && rows[a]&.any?{|link|link[0]==348 || link[3]==348}
      return rows unless getMapDims(a)==[30,20] && getMapDims(b)==[30,119]
      added=[a,0,getMapEdge(a,"S"),b,0,getMapEdge(b,"N")]
      return rows if rows[b] && !rows[b].include?(added)
      rows[a] << added unless rows[a].include?(added)
      rows[b] ||= [added]
      rows
    end
  end
  module PocoAudio
    FIELD=([358,359,360,361,362,363,364].to_h{|id|[id,39]}).merge({
      347=>32,348=>32,349=>21,350=>34,351=>34,352=>38,365=>32,369=>32,650=>48
    }).freeze
    TRACK={"wild"=>18,"trainer"=>11,"legendary"=>53,"gym"=>27,"champion"=>70,
           "wildVictory"=>19,"trainerVictory"=>12,"gymVictory"=>28}.freeze
    SIZES={11=>3798935,12=>794743,18=>1660822,19=>621549,21=>1482801,27=>2332680,28=>1089598,32=>1374247,34=>3238462,38=>2339023,39=>1914369,48=>1387263,53=>1066897,70=>2869540}.freeze
    def self.make(number, victory=false)
      return nil unless number
      basename="Blue_Kanto_FRLG_#{number}"
      return nil unless File.file?("Audio/BGM/#{basename}.ogg") && !File.symlink?("Audio/BGM/#{basename}.ogg")
      return nil unless File.size("Audio/BGM/#{basename}.ogg")==SIZES[number]
      RPG::AudioFile.new(victory ? "../../Audio/BGM/#{basename}" : basename,85,100)
    end
    TARGET_BATTLES=[365,369,650].freeze
    def self.target_battle?
      $game_map && TARGET_BATTLES.include?($game_map.map_id)
    end
    def self.regional?
      target_battle? || BlueMusic.kanto_battle_scope?
    end
    def self.wild_kind(encounters)
      BlueMusic.kanto_wild_kind(encounters) ||
        (Array(encounters).compact.any?{|pkmn|BlueMusic.legendary_wild?(pkmn)} ? "legendary" : "wild")
    end
    def self.battle(kind, victory=false)
      return nil unless regional?
      explicit=$PokemonGlobal && (victory ? $PokemonGlobal.nextBattleVictoryBGM : $PokemonGlobal.nextBattleBGM)
      if explicit
        label=explicit.respond_to?(:name) ? explicit.name.to_s : explicit.to_s
        return nil if !target_battle? || label.empty? || label.include?("Kanto/") || label.include?("Blue_Kanto_")
      end
      row=BlueMusic.entry("global",victory ? kind : ({"legendary"=>"wild","champion"=>"trainer"}[kind] || kind))
      return nil if row && row[1]=="mute"
      cue=make(TRACK[kind],victory)
      BlueKantoWestSouth.report("BATTLE_MUSIC #{kind} map=#{$game_map.map_id} #{cue.name}") if cue && target_battle?
      cue
    end
    module MapField
      def apply_map(game_map)
        result=super
        map=game_map && game_map.instance_variable_get(:@map)
        cue=map && BlueKantoWestSouth::PocoAudio.make(BlueKantoWestSouth::PocoAudio::FIELD[game_map.map_id])
        if cue
          map.bgm=cue
          map.autoplay_bgm=true
        end
        result
      end
    end
    module BattleHooks
      private
      def pbGetWildBattleBGM(*args,**kwargs)
        k=BlueKantoWestSouth::PocoAudio.wild_kind(args[0])
        BlueKantoWestSouth::PocoAudio.battle(k) || super
      end
      def pbGetTrainerBattleBGM(*args,**kwargs)
        k=BlueMusic.kanto_trainer_kind(args[0]) || "trainer"
        BlueKantoWestSouth::PocoAudio.battle(k) || super
      end
      def pbGetTrainerBattleBGMFromType(*args,**kwargs)
        k=BlueMusic.kanto_trainer_kind(args[0]) || "trainer"
        BlueKantoWestSouth::PocoAudio.battle(k) || super
      end
      def pbGetWildVictoryBGM(*args,**kwargs)
        BlueKantoWestSouth::PocoAudio.battle("wildVictory",true) || super
      end
      def pbGetTrainerVictoryBGM(*args,**kwargs)
        k=BlueMusic.kanto_trainer_victory_kind(args[0]) || "trainerVictory"
        BlueKantoWestSouth::PocoAudio.battle(k,true) || super
      end
    end
    def self.install!
      raise "Kanto original audio assets absent" unless (FIELD.values+TRACK.values).uniq.all?{|n|make(n)}
      BlueMusic.singleton_class.prepend(MapField)
      Object.prepend(BattleHooks)
    end
  end
  def self.bind!(crypto,pin,aggregate)
    return true if @event_teams
    data_file=ROOT+"Roles.rb"
    return false unless File.file?(data_file) && !File.symlink?(data_file) && crypto.sha256(File.binread(data_file))==pin
    sheet=ROOT+"assets.sha256"
    return false unless File.file?(sheet) && !File.symlink?(sheet) && crypto.sha256(File.binread(sheet))==aggregate
    assets=File.read(sheet).lines.map{|row|row.strip.split("  ",2)}
    return false unless assets.size>=16 && assets.all?{|h,p|
      h.match?(/\A[0-9a-f]{64}\z/) && p.match?(/\A(?:Data|Graphics|Audio)\/[^\\]+\z/) && !p.split("/").include?("..") &&
      File.file?(p) && !File.symlink?(p) && crypto.sha256(File.binread(p))==h}
    load data_file
    @event_teams={}
    TYPE_ROWS.each do |key,(name,gender)|
      symbol=("BLUE_KANTO_WEST_"+key).to_sym
      raise "Unexpected trainer type collision" if GameData::TrainerType.exists?(symbol)
      GameData::TrainerType.register(id:symbol,real_name:name,gender:gender,base_money:32,skill_level:35)
    end
    TEAM_ROWS.each do |kind,name,members,locations|
      type=("BLUE_KANTO_WEST_"+kind).to_sym
      key=[type,name,0]
      raise "Unexpected trainer collision" if GameData::Trainer::DATA.key?(key)
      roster=members.map do |spec,lvl|
        species=spec.to_sym
        raise "No species #{species}" unless GameData::Species.exists?(species)
        {species:species,level:lvl}
      end
      GameData::Trainer.register(id:key,trainer_type:type,real_name:name,version:0,pokemon:roster)
      locations.each{|mid,eid,twins|@event_teams[[mid,eid]]=[type,name,twins]}
    end
    ENC_ROWS.each do |raw_id,rows|
      id=raw_id.to_i; key=:"#{id}_0"
      raise "Unexpected encounter clash" if GameData::Encounter::DATA.key?(key)
      chances={}; picks={}
      rows.each do |method,data|
        type=method.to_sym
        raise "Unknown encounter type #{type}" unless GameData::EncounterType.exists?(type)
        chances[type]=data["chance"]
        picks[type]=data["vals"].map do |w,s,l,h|
          spec=s.to_sym
          raise "Unknown wild species #{spec}" unless GameData::Species.exists?(spec)
          [w,spec,l,h]
        end
      end
      GameData::Encounter.register(id:key,map:id,version:0,step_chances:chances,types:picks)
    end
    @new_index=load_data(ROOT+"MapNames.rxdata")
    raise "Unexpected index entries" unless @new_index.keys.sort==[365,650,651,652]
    Object.prepend(Names)
    if defined?(GameData::MapMetadata)
      meta=GameData::MapMetadata.try_get(365)
      meta.instance_variable_set(:@real_name,"Rota 8") if meta && meta.instance_variable_defined?(:@real_name)
      [[650,"Rota 12",true],[651,"Portaria da Rota 12",false],[652,"Casa do pescador da Rota 12",false]].each do |mid,title,outside|
        next if GameData::MapMetadata.try_get(mid)
        GameData::MapMetadata.register(id:mid,real_name:title,outdoor_map:outside)
      end
    end
    MapFactoryHelper.singleton_class.prepend(SouthConnection)
    Game.singleton_class.prepend(Cached)
    PocoAudio.install!
    report("BIND_OK trainer_actors=#{@event_teams.size} teams=#{TEAM_ROWS.size} encounter_maps=#{ENC_ROWS.size}")
    true
  end
end

