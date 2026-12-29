# encoding: UTF-8
module MapIDPaldeaLeagueReps
  # Original league representative areas, rewards resolved by move identity (not TM number),
  # and conservative original minimum counts. User asked all trainers in the adapted area.
  AREAS={
    :south1=>["Sul 1",4,:THUNDERWAVE,[8012]],
    :south2=>["Sul 2",5,:AERIALACE,[8013]],
    :south3=>["Sul 3",7,:SHELLBELL,[8014]],
    :south4=>["Sul 4",5,:ROCKYHELMET,[8092,8096,8119]],
    :south5=>["Sul 5",7,:EVIOLITE,[8093,8094,8097]],
    :south6=>["Sul 6",7,:FLAREBLITZ,[8017,8032,8120]],
    :east1=>["Leste 1",5,:LOADEDDICE,[8021,8141]],
    :east2=>["Leste 2",6,:STOMPINGTANTRUM,[8022,8140]],
    :east3=>["Leste 3",7,:PUNCHINGGLOVE,[8023,8102,8103,8104,8105]],
    :north1=>["Norte 1",6,:STONEEDGE,[8024,8114]],
    :north2=>["Norte 2",5,:OUTRAGE,[8025,8037,8112,8113]],
    :north3=>["Norte 3",4,:LEAFSTORM,[8026]],
    :west1=>["Oeste 1",9,:CLEARAMULET,[8018]],
    :west2=>["Oeste 2",4,:FOCUSSASH,[8019,8115]],
    :west3=>["Oeste 3",9,:AMULETCOIN,[8020,8116]],
    :asado=>["Deserto Asado",5,:EARTHQUAKE,[8034]],
    :casseroya=>["Lago Casseroya",7,:HYDROPUMP,[8036,8117,8118]],
    :dalizapa=>["Passagem de Dalizapa",4,:EXPERTBELT,[8039,8101,8110]],
    :glaseado=>["Monte Glaseado",10,:BLIZZARD,[8040,8111]],
  }.freeze
  # Actual Center NPC IDs and authored positions. Some route centers/watchtowers
  # have no active service representation: offer those challenges at a nearby adapted city.
  CENTERS={
    8001=>[3,38,24,[:south1]],
    8002=>[9894,14,49,[:south1,:south5]],
    8003=>[9895,20,23,[:south2,:south4]],
    8004=>[9896,11,30,[:south3,:east1]],
    8005=>[9897,36,12,[:east2]],
    8006=>[9898,20,40,[:asado]],
    8007=>[9899,45,19,[:west2]],
    8008=>[9900,18,22,[:east3,:north2]],
    8009=>[9893,20,34,[:west3,:casseroya]],
    8010=>[9901,21,24,[:south6]],
    8011=>[9902,22,24,[:glaseado]],
    8018=>[9903,48,14,[:west1]],
    8026=>[9891,27,35,[:north3,:north1]],
    8039=>[9892,41,27,[:dalizapa]],
    8040=>[9890,64,31,[:glaseado]],
  }.freeze
  ART="BluePaldeaAuthor_OfficeWorker"
  DIRECTOR="BluePaldeaAuthor_ClavellScarlet"
  # Stable claim switch per area, independent of representative placement.
  CLAIM_MAP=8999
  def self.reward(key)
    token=AREAS.fetch(key)[2]
    preferred={THUNDERWAVE: :TM082,AERIALACE: :TM027,FLAREBLITZ: :TM165,STOMPINGTANTRUM: :TM084,STONEEDGE: :TM150,OUTRAGE: :TM156,LEAFSTORM: :TM159,EARTHQUAKE: :TM149,HYDROPUMP: :TM142,BLIZZARD: :TM143}[token]
    if preferred && GameData::Item.exists?(preferred)
      chosen=GameData::Item.get(preferred)
      return preferred if chosen.respond_to?(:move) && chosen.move==token
    end
    return token if GameData::Item.exists?(token)
    return nil unless GameData::Move.exists?(token)
    matches=[]
    GameData::Item.each{|i| matches<<i.id if i.respond_to?(:is_TM?) && i.is_TM? && i.move==token}
    matches.sort_by(&:to_s).first
  end
  def self.roster(key)
    area=AREAS.fetch(key)
    rows=PaldeaRouteTrainerR18QA::ROWS
    result=area[3].flat_map{|mid| (rows[mid]||[]).map{|r|[mid,r[0],r[1]]}}
    result.uniq{|r|r[2]}
  end
  def self.progress(key,switches=$game_self_switches)
    rows=roster(key)
    required=[rows.size,AREAS.fetch(key)[1]].max
    done=rows.count{|mid,id,_|switches[[mid,id,"A"]]==true}
    [done,required,rows.size>=AREAS.fetch(key)[1] && done==required]
  end
  def self.claim_key(key);[CLAIM_MAP,AREAS.keys.index(key)+1,"A"];end
  def self.claimed?(key,switches=$game_self_switches); switches[claim_key(key)]==true;end
  def self.claim(key, switches=$game_self_switches)
    return :claimed if claimed?(key,switches)
    return :pending unless progress(key,switches)[2]
    item=reward(key)
    return :unavailable unless item
    return :bagfull unless yield(item)
    switches[claim_key(key)]=true
    :success
  end
  def self.interact
    return unless $game_map && $game_self_switches && $bag
    center=CENTERS[$game_map.map_id]
    return unless center
    keys=center[3]
    names=keys.map{|k|AREAS[k][0]}+["Sair"]
    idx=keys.size==1 ? 0 : pbShowCommands(nil,names,keys.size)
    return unless idx.is_a?(Integer) && idx>=0 && idx<keys.size
    k=keys[idx]
    if claimed?(k)
      pbMessage("Você já recebeu a recompensa desta área. Obrigado!")
      return
    end
    won,total,ready=progress(k)
    label=AREAS[k][0]
    if !ready
      pbMessage("Representante da Liga Pokémon: #{label}. Você derrotou #{won} de #{total} treinadores.")
      pbMessage("Volte quando derrotar todos os treinadores da área!")
      return
    end
    result=claim(k){|item|pbReceiveItem(item,1)}
    pbMessage("Parabéns pelo desafio da Liga!") if result==:success
    pbMessage("A recompensa desta área ainda não está disponível.") if result==:unavailable
  end
  def self.event_id(mid);29500+mid-8000;end
  def self.open?(map,x,y,raw)
    return false unless map.valid?(x,y)
    return false if raw.events.values.any?{|e|[e.x,e.y]==[x,y]}
    return false if map.events.values.any?{|e|e.x==x && e.y==y}
    return false if $game_player && $game_map.equal?(map) && [$game_player.x,$game_player.y]==[x,y]
    return false unless [2,4,6,8].all?{|d|map.passableStrict?(x,y,d,$game_player)}
    tag=map.terrain_tag(x,y)
    return false if tag && ((tag.respond_to?(:can_surf) && tag.can_surf) || (tag.respond_to?(:ice) && tag.ice))
    true
  end
  def self.seat(map,c,raw)
    x,y=c[1,2]
    # Prefer a wide, non-gate space alongside the existing center instead of blocking a doorway.
    radius=map.map_id==8008 ? 7 : 5 # Zapapico has a narrow center; audited open plaza at 23,20.
    candidates=(-radius..radius).flat_map{|dx|(-radius..radius).map{|dy|[x+dx,y+dy,dx,dy]}}
    candidates.select{|_,_,dx,dy|(2..radius).include?(dx.abs+dy.abs)}.sort_by{|_,_,dx,dy|[dx.abs+dy.abs,dy.abs,dx.abs,dx,dy]}.each do |xx,yy,_,_|
      next unless open?(map,xx,yy,raw)
      adj=[[0,1],[1,0],[-1,0],[0,-1]].count{|dx,dy|open?(map,xx+dx,yy+dy,raw)}
      next unless adj>=3
      next if raw.events.values.any?{|e|e.pages.any?{|p|p.trigger!=0} && (e.x-xx).abs+(e.y-yy).abs<2}
      return [xx,yy]
    end
    nil
  end
  def self.mount!(map)
    c=CENTERS[map.map_id]
    return false unless c && @ready
    raw=map.instance_variable_get(:@map)
    return false unless raw && raw.events
    center=map.events[c[0]]
    return false unless center && (center.name=="MapID Centro Joy" || center.name.to_s.downcase.include?("nurse"))
    allowed=[c[1,2]]
    allowed<<[48,16] if map.map_id==8018 # active FieldServices center correction
    return false unless allowed.include?([center.x,center.y])
    # Use the actual verified service seat, not the pre-correction coordinates.
    c=[c[0],center.x,center.y,c[3]]
    id=event_id(map.map_id)
    if raw.events.key?(id)||map.events.key?(id)
      return raw.events[id] && map.events[id] && raw.events[id].name=="Paldea: representante da Liga Pokémon"
    end
    pos=seat(map,c,raw)
    return false unless pos
    e=RPG::Event.new(*pos);e.id=id;e.name="Paldea: representante da Liga Pokémon"
    p=RPG::Event::Page.new
    p.graphic.character_name=ART;p.graphic.direction=2;p.trigger=0;p.through=false
    p.list=[RPG::EventCommand.new(355,0,["MapIDPaldeaLeagueReps.interact"]),RPG::EventCommand.new(0,0,[])]
    e.pages=[p]
    raw.events[id]=e
    begin
      map.events[id]=Game_Event.new(map.map_id,e,map)
    rescue StandardError,ScriptError
      raw.events.delete(id)
      raise
    end
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("MAPID_PALDEA_LEAGUE_REP_MOUNT",e) if defined?(Paldea02)
    false
  end
  module Maps
    def setup(*a,**kw,&b)
      r=super
      MapIDPaldeaLeagueReps.mount!(self)
      r
    end
    def refresh(*a,**kw,&b)
      r=super
      MapIDPaldeaLeagueReps.mount!(self) if MapIDPaldeaLeagueReps::CENTERS.key?(map_id)
      r
    end
  end
  module Director
    def character_name
      base=super
      return base unless (8000..8059).include?(map_id) && base=="PaldeaQAClavell"
      p=instance_variable_get(:@page)
      return base unless p && p.graphic.character_name=="PaldeaQAClavell"
      MapIDPaldeaLeagueReps::DIRECTOR
    end
  end
  def self.install!
    return true if @ready
    return false unless defined?(Game_Map) && defined?(Game_Event) && defined?(PaldeaRouteTrainerR18QA)
    return false unless [ART,DIRECTOR].all?{|x|File.file?("Graphics/Characters/#{x}.png")}
    Game_Map.prepend(Maps) unless Game_Map.ancestors.include?(Maps)
    Game_Event.prepend(Director) unless Game_Event.ancestors.include?(Director)
    @ready=true
    Paldea02.note("MAPID_PALDEA_LEAGUE_REPS_READY centers=#{CENTERS.size} areas=#{AREAS.size}") if defined?(Paldea02)
    true
  end
  def self.ready?;@ready==true;end
  module Boot
    def note(m,*a,&b)
      r=super
      MapIDPaldeaLeagueReps.install! if m.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
      r
    end
  end
  def self.install_boot!
    Paldea02.singleton_class.prepend(Boot) unless Paldea02.singleton_class.ancestors.include?(Boot)
    true
  end
end

