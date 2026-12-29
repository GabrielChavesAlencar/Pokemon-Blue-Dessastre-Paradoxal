# encoding: UTF-8
# Area Zero visit selector. The only authored external descent keeps its original quest guard
# and transfer command. The player's campaign edition and all fixed battles are untouched.
module MapIDPaldeaAreaZeroVisit
  GATE=8050
  CRATER=8051
  STORE=:@mapid_area_zero_visit_paradox
  ART="NPC_XY_Scientist_Woman"
  DESCENT_NAME="Paldea: Area Zero descent [QA]"
  DESCENT_SCRIPT="PaldeaAreaZeroPhysical.portal?(:descent, @event_id, get_character(0))"
  DEST=[0,8051,38,50,2,0].freeze
  RATE=16
  # Author-approved 2D adaptation: exact existing natural field/rock/deep-sector cells.
  # Source: Area Zero original upper/lower field, rocky habitat and Depths tables.
  # The six cave/depth-exclusive species adapt to the existing deepest outdoor basin.
  # Collision, maps and 2D portals are never changed.
  ZONES={:upper_grass=>{18=>[19,20,21,22,23,35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,63,64],19=>[20,21,22,23,24,25,26,38,39,40,41,42,43,44,45,46,47],20=>[20,21,22,23,24,25,26,40,42,44],21=>[20,21,22,23,24,25,26],22=>[20,21,22,23,24,25,26,27,36,56],23=>[20,21,22,23,24,25,26,27,30,31,32,33,34,35,36,37,55,56,57,58,59,60],24=>[23,30,31,32,33,34,35,36,37,38,39,53,54,55,56,57,58,59,60],25=>[30,31,32,33,34,35,36,37,38,39,52,53,54,55,56,57,58,59,60],26=>[30,31,32,33,34,37,38,52,56,57,58,59,60],27=>[32,33,34],28=>[53],32=>[41,42],33=>[35,38,41,52,53,56,57]},:rocky=>{24=>[24,25,26,27],25=>[24,25,26,27,44,45,46,47,48],26=>[25,26,27,28,42,43,44,45,46,48,49],27=>[26,27,28,29,40,41,42,43,44,45,48,49,50],28=>[29,30,31,32,33,34,35,36,39,40,41,42,43,44,45,47,48,49,50,51],29=>[30,31,32,33,36,37,38,39,40,41,42,48,50,51,52],30=>[30,31,32,33,36,38,39,40,50,51,52],31=>[36,38,49,50,51],32=>[49,50,51],33=>[49,50,51],34=>[48,49,50],35=>[47,48,49],36=>[47,48,49,50],37=>[47,48,49],38=>[46,47,48,49],39=>[46,47,48,49],40=>[45,48],41=>[45,46,47,48],42=>[44,45,46],43=>[43,44,45,46],44=>[42,43,44,45]},:lower_grass=>{34=>[22,38,41,52,53,54,55],35=>[18,19,20,21,22,23,24,26,35,36,37,38,45,46,52,53,54,55,62],36=>[14,15,18,21,22,23,26,29,30,31,35,36,37,45,61,63,64],37=>[14,16,17,18,21,22,23,24,25,26,27,28,29,30,31,33,37,42,43,44,45,61,62,64,65,66],38=>[13,14,15,16,17,18,19,25,26,27,41,42,43,44,45,60,61,62,64,65,66,67,68],39=>[10,11,12,13,14,15,16,17,18,19,38,39,40,41,42,43,44,52,53,54,55,57,58,59,60,61,64,65,66,67],40=>[10,11,12,13,14,15,16,17,18,19,20,21,22,37,38,39,40,41,42,43,44,51,52,53,54,57,58,59,60,61,65,66,67],41=>[10,11,12,13,14,15,16,17,18,20,21,22,23,24,34,35,36,37,38,51,52,53,54,55,56,59,60,61,65],42=>[11,12,13,14,15,16,17,20,21,22,23,24,25,26,27,28,29,30,32,33,34,35,49,50,51,52,53,54,55,56,59,60,62],43=>[11,12,13,14,15,16,18,19,20,22,23,24,25,26,27,28,29,30,31,32,33,48,49,50,51,52,53,54,55,56,57,60,61,62],44=>[11,14,15,16,19,22,23,24,25,26,27,28,29,30,39,40,47,48,52,53,54,55,56,61],45=>[14,15,16,20,21,22,23,24,37,38,39,53,54,55,56],46=>[14,15,16,54,55,57,58],47=>[15,16,24,25,26,28,29,57],48=>[22,23,24,25,26,27,28,29,30,57],49=>[22,23,24,25,26,27,28,29,30,31,57,58,61],50=>[17,19,21,22,23,24,25,26,27,28,29,30,31,57,58,59,60,61,62],51=>[13,14,16,19,24,25,26,27,28,29,30,31,32,57,58,59,60,61,62,63,66],52=>[13,24,25,26,27,28,29,30,31,32,57,58,59,60,61,62,63,66,67],53=>[13,14,26,28,57,58,59,60,61,62,63,64,65,66,67],54=>[13,57,58,59,60,61,62,63,64,65,66,67],55=>[32,57,58,59,60,61,62,63,64,65,66,67],56=>[31,32,58,59,60,61,62,63,64,65,66,67],57=>[15,29,30,31,32,58,59,60,61,62,63,64,65,66,67],58=>[15,18,19,20,21,22,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,58,59,60,61,62,63,64,65,66]},:depth=>{47=>[42,43,44,45,46,47,48,49,51,52,54],48=>[36,37,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56],49=>[35,36,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56],50=>[34,35,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56],51=>[34,35,36,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56],52=>[34,35,36,37,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56],53=>[34,35,36,37,38,39,40,41,42,43,44,45,46,48,49,50,51,52,53,54,55,56],54=>[33,34,35,36,37,38,39,40,41,42,43,44,45,49,51,52,53,54,55,56],55=>[33,34,35,36,37,38,39,40,41,42,43,44,52],56=>[33,34,35,36,37,38,39,40,41,42,43,44,45],57=>[33,34,35,36,37,38,39,40,41,42,43,44]}}.freeze
  PAST=%i[SCREAMTAIL SLITHERWING BRUTEBONNET SANDYSHOCKS GREATTUSK FLUTTERMANE ROARINGMOON].freeze
  FUTURE=%i[IRONBUNDLE IRONHANDS IRONMOTH IRONTHORNS IRONTREADS IRONJUGULIS IRONVALIANT].freeze
  PARADOX=(PAST+FUTURE).freeze
  COMMON={
    upper_grass:[[10,:RAICHU,52,56],[1,:CHANSEY,52,55],[30,:JUMPLUFF,52,56],[1,:ESPEON,52,56],[30,:GIRAFARIG,52,56],[20,:MEDICHAM,52,56],[20,:CORVIKNIGHT,52,56],[10,:PAWMO,52,56],[10,:FARIGIRAF,52,56]],
    lower_grass:[[10,:RAICHU,55,59],[1,:CHANSEY,55,55],[1,:ESPEON,55,59],[30,:GIRAFARIG,55,59],[20,:CORVIKNIGHT,55,59],[10,:PAWMO,55,58],[10,:FARIGIRAF,55,59]],
    rocky:[[30,:DONPHAN,52,59],[30,:TALONFLAME,52,59],[30,:GOGOAT,52,59],[60,:HAWLUCHA,52,59],[30,:LOKIX,52,55],[60,:NACLSTACK,52,59],[10,:GARGANACL,52,59]],
    depth:[[15,:DUGTRIO,57,60],[20,:DUNSPARCE,57,60],[30,:GABITE,57,60],[20,:GARGANACL,57,60],[20,:HYPNO,57,60],[5,:ESPATHRA,57,60],[40,:GLIMMORA,57,60]]
  }.freeze
  GROUPS={
    past:{upper_grass:[[20,:SCREAMTAIL,52,56],[15,:SLITHERWING,52,56]],lower_grass:[[20,:SCREAMTAIL,55,59],[20,:BRUTEBONNET,55,59]],rocky:[[15,:SANDYSHOCKS,52,59]],depth:[[10,:GREATTUSK,57,60],[20,:SCREAMTAIL,57,60],[10,:BRUTEBONNET,57,60],[3,:FLUTTERMANE,57,60],[1,:ROARINGMOON,57,60]]},
    future:{upper_grass:[[20,:IRONBUNDLE,52,56],[20,:IRONHANDS,52,56],[15,:IRONMOTH,52,56]],lower_grass:[[20,:IRONBUNDLE,55,59],[20,:IRONHANDS,55,59]],rocky:[[15,:IRONTHORNS,52,59]],depth:[[10,:IRONTREADS,57,60],[20,:IRONBUNDLE,57,60],[10,:IRONHANDS,57,60],[3,:IRONJUGULIS,57,60],[1,:IRONVALIANT,57,60]]}
  }.freeze
  def self.mode(g=$PokemonGlobal)
    val=g && g.instance_variable_get(STORE)
    [:past,:future].include?(val) ? val : nil
  end
  def self.clear(g=$PokemonGlobal);g.instance_variable_set(STORE,nil) if g;end
  def self.prompt
    pbMessage("Pesquisadora da Área Zero: Qual grupo de Pokémon Paradoxo deseja encontrar nesta visita?",
      ["Passado","Futuro","Cancelar"],3)
  end
  def self.choose(g=$PokemonGlobal)
    return false unless g
    clear(g)
    selection=prompt
    value=selection==0 ? :past : selection==1 ? :future : nil
    return false unless value
    g.instance_variable_set(STORE,value)
    true
  end
  def self.owner?(ev)
    return false unless ev && ev.map_id==GATE && ev.id==3 && ev.name==DESCENT_NAME && [ev.x,ev.y]==[86,22]
    raw=ev.instance_variable_get(:@event); p=ev.instance_variable_get(:@page)
    return false unless raw && p && raw.pages.include?(p) && [raw.x,raw.y]==[86,22] &&
      [0,1].include?(p.trigger) && p.list.equal?(ev.list) && p.list.length==4
    p.list[0].code==111 && p.list[0].parameters==[12,DESCENT_SCRIPT] &&
      p.list[1].code==201 && p.list[1].parameters==DEST &&
      p.list[2].code==412 && p.list[3].code==0
  end
  module Researcher
    def character_name
      return MapIDPaldeaAreaZeroVisit::ART if MapIDPaldeaAreaZeroVisit.owner?(self)
      super
    end
    def trigger
      return 0 if MapIDPaldeaAreaZeroVisit.owner?(self)
      super
    end
    def through
      return false if MapIDPaldeaAreaZeroVisit.owner?(self)
      super
    end
    def over_trigger?
      return false if MapIDPaldeaAreaZeroVisit.owner?(self)
      super
    end
  end
  module Portal
    def portal?(key,id,event)
      # Run the native owner/story gate first. Never allow a selection to grant access.
      legal=super
      return legal unless legal
      if key==:descent
        return false unless MapIDPaldeaAreaZeroVisit.owner?(event) &&
          owned(key,id,event,$game_map,$game_player)
        return MapIDPaldeaAreaZeroVisit.choose
      elsif key==:gate_out
        MapIDPaldeaAreaZeroVisit.clear if owned(key,id,event,$game_map,$game_player)
      end
      legal
    end
  end
  def self.area_map?
    $game_map && $game_map.map_id==CRATER
  end
  def self.zone(x,y)
    ZONES.each{|k,rs|return k if rs[y] && rs[y].include?(x)}
    nil
  end
  def self.valid_zone(map,x,y)
    return nil unless map && map.map_id==CRATER && [map.width,map.height]==[83,61] &&
      map.valid?(x,y)
    z=zone(x,y);return nil unless z
    # Raw collision gate and approved red mask are independent of menu state.
    raw=map.instance_variable_get(:@map)
    return nil unless raw && raw.data[x,y,0]==385 && raw.data[x,y,1]==0 && raw.data[x,y,2]==0
    return nil if PaldeaAtlasAreaZeroP43QA.red?(PaldeaAtlasAreaZeroP43QA::PDF_RED,x,y)
    tag=map.terrain_tag(x,y)
    return nil unless tag && !tag.can_surf && !tag.ice && !tag.ledge
    return nil if map.events.values.any?{|e|(e.x-x).abs+(e.y-y).abs<=2}
    return nil unless [2,4,6,8].any?{|d|map.passable?(x,y,d)}
    z
  end
  def self.rows(z,choice,prior=nil)
    return [] unless GROUPS[choice] && GROUPS[choice][z]
    base=prior && prior[0]==:Land ? prior[2].reject{|r|PARADOX.include?(r[1])} : COMMON.fetch(z)
    (base+GROUPS[choice].fetch(z)).select{|r|GameData::Species.exists?(r[1])}
  end
  def self.here(prior=nil)
    return prior unless area_map? && $game_player && $PokemonGlobal && $player
    choice=mode
    return prior unless choice
    return nil unless $player.party.any?{|mon|mon.able?}
    return nil if $PokemonGlobal.surfing || $PokemonGlobal.diving ||
      ($PokemonGlobal.respond_to?(:forced_movement?) && $PokemonGlobal.forced_movement?)
    z=valid_zone($game_map,$game_player.x,$game_player.y)
    return prior unless z
    pool=rows(z,choice,prior)
    return nil if pool.empty?
    [:Land,prior && prior[0]==:Land ? prior[1] : RATE,pool]
  end
  module Habitat
    def managed?
      MapIDPaldeaAreaZeroVisit.area_map? || super
    end
    def here
      q=MapIDPaldeaAreaZeroVisit
      return super unless q.area_map?
      old=(@maps && @maps.key?(q::CRATER)) ? super : nil
      q.here(old)
    end
    def dex_maps
      (super+[MapIDPaldeaAreaZeroVisit::CRATER]).uniq.freeze
    end
    def dex_methods(mid,variant)
      old=super
      return old unless mid==MapIDPaldeaAreaZeroVisit::CRATER
      q=MapIDPaldeaAreaZeroVisit
      combined=q::ZONES.keys.flat_map{|z|[:past,:future].flat_map{|choice|q.rows(z,choice)}}
      old.merge(:Land=>(old.fetch(:Land,[])+combined).uniq.freeze).freeze
    end
  end
  module Identity
    def scope
      prior=super
      return prior if prior
      q=MapIDPaldeaAreaZeroVisit
      return nil unless q.ready? && BlueCampaign.active? && MapIDPaldeaFieldEncounter.live? && q.area_map? &&
        PaldeaWildNaturalRoutesPilotQA.has_able_party? && q.mode
      context=MapIDPaldeaFieldEncounter.instance_variable_get(:@scope)
      entry=BluePaldeaHabitat.here
      return nil unless context.is_a?(Hash) && entry && context[:method]==:Land &&
        q.valid_zone($game_map,$game_player.x,$game_player.y)
      [context,entry]
    end
  end
  def self.bind!
    return true if @ready
    return false unless defined?(PaldeaAreaZeroPhysical) && defined?(PaldeaAtlasAreaZeroP43QA) &&
      defined?(MapIDPaldeaFieldEncounter) && defined?(BluePaldeaHabitat) &&
      defined?(PaldeaAuthoredWildIdentityQA) && File.file?("Graphics/Characters/#{ART}.png")
    guard=PaldeaAuthoredWildIdentityQA
    source=guard.method(:matches?).source_location
    return false unless source && File.expand_path(source[0])==
      File.expand_path("Data/blue-paldea-integrated-qa/PaldeaAuthoredWildIdentityQA.rb")
    return false unless PARADOX.all?{|id|GameData::Species.exists?(id)}
    pairs=[[PokemonEncounters,guard::Selection],[BlueEvolutionScaling.singleton_class,guard::Evolution],
      [WildBattle.singleton_class,guard::BattleEntry],[Object,guard::Generation],
      [BlueStory.singleton_class,guard::StoryPolicy],[Battle,guard::FinalBattle]]
    pairs.each{|klass,mod|klass.prepend(mod) unless klass.ancestors.include?(mod)}
    guard.singleton_class.prepend(Identity) unless guard.singleton_class.ancestors.include?(Identity)
    BluePaldeaHabitat.singleton_class.prepend(Habitat) unless BluePaldeaHabitat.singleton_class.ancestors.include?(Habitat)
    PaldeaAreaZeroPhysical.singleton_class.prepend(Portal) unless PaldeaAreaZeroPhysical.singleton_class.ancestors.include?(Portal)
    Game_Event.prepend(Researcher) unless Game_Event.ancestors.include?(Researcher)
    @ready=true
    Paldea02.note("MAPID_AREA_ZERO_VISIT_READY zones=#{ZONES.keys.size} cells=#{ZONES.values.sum{|rs|rs.values.sum(&:size)}} past=#{PAST.size} future=#{FUTURE.size}")
    true
  rescue StandardError,ScriptError=>e
    Paldea02.note("MAPID_AREA_ZERO_VISIT_REFUSED #{e.class}: #{e.message}") if defined?(Paldea02)
    false
  end
  def self.ready?;@ready==true;end
  module Boot
    def note(m,*a,&b)
      r=super
      MapIDPaldeaAreaZeroVisit.bind! if m.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
      r
    end
  end
  def self.install_boot!
    return false unless defined?(Paldea02)
    Paldea02.singleton_class.prepend(Boot) unless Paldea02.singleton_class.ancestors.include?(Boot)
    true
  end
end
