# encoding: UTF-8
# Event atlas 2026-12-26: 40 directional travel, 3 front interactions, 3 NPCs.
# Native event objects and interpreter commands stay intact; no saves/terrain/IDs/flags edited.
module MapIDPaldeaEventFixes
  ROWS = [
    [[8073,1].freeze,[13,24,13,23,8074,31,18,2,:kit,"Paldea: Kitakami Hall path toward Reveler's Road [QA]","PaldeaKitakamiSigns.on_transfer?(@event_id,get_character(0),:hall_reveler)",:hall_reveler].freeze],
    [[8074,2].freeze,[31,17,31,18,8073,13,23,8,:kit,"Paldea: Reveler's Road path toward Kitakami Hall [QA]","PaldeaKitakamiSigns.on_transfer?(@event_id,get_character(0),:reveler_hall)",:reveler_hall].freeze],
    [[8004,110].freeze,[31,0,31,1,8021,75,3,4,:integrated,"Paldea: 8004 > 8021","PaldeaIntegrated.cross?(@event_id,get_character(0))",nil].freeze],
    [[8005,116].freeze,[46,0,46,1,8023,88,29,4,:integrated,"Paldea: 8005 > 8023","PaldeaIntegrated.cross?(@event_id,get_character(0))",nil].freeze],
    [[8005,115].freeze,[0,61,1,61,8022,40,7,6,:integrated,"Paldea: 8005 > 8022","PaldeaIntegrated.cross?(@event_id,get_character(0))",nil].freeze],
    [[8008,120].freeze,[0,21,1,21,8038,15,47,8,:integrated,"Paldea: 8008 > 8038","PaldeaIntegrated.cross?(@event_id,get_character(0))",nil].freeze],
    [[8008,119].freeze,[55,27,54,27,8023,1,39,6,:integrated,"Paldea: 8008 > 8023","PaldeaIntegrated.cross?(@event_id,get_character(0))",nil].freeze],
    [[8010,129].freeze,[0,26,1,26,8017,11,40,6,:integrated,"Paldea: 8010 > 8017","PaldeaIntegrated.cross?(@event_id,get_character(0))",nil].freeze],
    [[8011,137].freeze,[8,0,8,1,8040,14,1,2,:integrated,"Paldea: 8011 > 8040","PaldeaIntegrated.cross?(@event_id,get_character(0))",nil].freeze],
    [[8018,126].freeze,[52,80,52,79,8017,35,5,2,:integrated,"Paldea: 8018 > 8017","PaldeaIntegrated.cross?(@event_id,get_character(0))",nil].freeze],
    [[8023,122].freeze,[15,0,15,1,8024,14,51,6,:integrated,"Paldea: 8023 > 8024","PaldeaIntegrated.cross?(@event_id,get_character(0))",nil].freeze],
    [[8023,118].freeze,[0,39,1,39,8008,54,27,4,:integrated,"Paldea: 8023 > 8008","PaldeaIntegrated.cross?(@event_id,get_character(0))",nil].freeze],
    [[8038,121].freeze,[15,48,15,47,8008,1,21,6,:integrated,"Paldea: 8038 > 8008","PaldeaIntegrated.cross?(@event_id,get_character(0))",nil].freeze],
    [[8039,133].freeze,[0,34,1,34,8020,81,31,4,:integrated,"Paldea: 8039 > 8020","PaldeaIntegrated.cross?(@event_id,get_character(0))",nil].freeze],
    [[8040,136].freeze,[14,0,14,1,8011,8,1,2,:integrated,"Paldea: 8040 > 8011","PaldeaIntegrated.cross?(@event_id,get_character(0))",nil].freeze],
    [[8103,2].freeze,[0,16,1,16,8105,12,14,8,:l5,"Paldea L5 pass 8103:2","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8110,1].freeze,[25,27,25,26,8008,1,17,6,:l5,"Paldea L5 pass 8110:1","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8111,1].freeze,[34,11,33,11,8040,2,18,6,:l5,"Paldea L5 pass 8111:1","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8111,2].freeze,[0,12,1,12,8036,79,12,4,:l5,"Paldea L5 pass 8111:2","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8112,2].freeze,[0,15,1,15,8037,38,30,2,:l5,"Paldea L5 pass 8112:2","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8112,1].freeze,[35,26,35,25,8036,58,2,2,:l5,"Paldea L5 pass 8112:1","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8113,1].freeze,[15,23,15,22,8025,29,21,6,:l5,"Paldea L5 pass 8113:1","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8114,1].freeze,[13,22,13,21,8024,52,25,2,:l5,"Paldea L5 pass 8114:1","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8115,1].freeze,[0,10,1,10,8007,51,15,4,:l5,"Paldea L5 pass 8115:1","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8115,2].freeze,[31,10,30,10,8019,24,29,6,:l5,"Paldea L5 pass 8115:2","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8116,2].freeze,[30,0,30,1,8040,26,22,8,:l5,"Paldea L5 pass 8116:2","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8116,1].freeze,[10,26,10,25,8020,56,10,2,:l5,"Paldea L5 pass 8116:1","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8117,1].freeze,[40,12,39,12,8112,4,12,6,:l5,"Paldea L5 pass 8117:1","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8118,1].freeze,[19,23,19,22,8036,54,47,2,:l5,"Paldea L5 pass 8118:1","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8119,2].freeze,[35,6,34,6,8092,2,33,6,:l5,"Paldea L5 pass 8119:2","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8119,1].freeze,[0,14,1,14,8018,43,74,8,:l5,"Paldea L5 pass 8119:1","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8120,2].freeze,[29,7,28,7,8017,17,3,6,:l5,"Paldea L5 pass 8120:2","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8120,1].freeze,[0,15,1,15,8017,16,18,6,:l5,"Paldea L5 pass 8120:1","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8131,982].freeze,[54,35,53,35,8134,1,35,6,:l5,"Paldea L5 pass 8131:982","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8132,983].freeze,[0,35,1,35,8141,19,15,4,:l5,"Paldea L5 pass 8132:983","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8133,984].freeze,[0,21,1,21,8135,40,21,4,:l5,"Paldea L5 pass 8133:984","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8134,985].freeze,[41,15,40,15,8034,2,15,6,:l5,"Paldea L5 pass 8134:985","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8134,976].freeze,[0,35,1,35,8131,53,35,4,:l5,"Paldea L5 pass 8134:976","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8135,978].freeze,[41,21,40,21,8133,1,21,6,:l5,"Paldea L5 pass 8135:978","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze],
    [[8135,987].freeze,[24,43,24,42,8024,24,2,2,:l5,"Paldea L5 pass 8135:987","PaldeaL5ExpansionQA.cross?(@event_id,get_character(0))",nil].freeze]
  ].to_h.freeze
  FRONT = {
    [8075,2]=>[12,9,13,9,"Paldea: First sign: Loyalty Plaza [QA]","PaldeaKitakamiSigns.on_sign(@event_id,get_character(0),:loyalty_sign)"].freeze,
    [8075,4]=>[10,8,10,9,"Paldea: The Loyalty Plaza memorial awakens [QA]","PaldeaKitakamiRevival.on_act(@event_id,get_character(0),:memorial)"].freeze,
    [8078,2]=>[10,8,10,9,"Paldea: Search the Dreaded Den [QA]","PaldeaKitakamiDen.on_survey(@event_id,get_character(0))"].freeze
  }.freeze
  NPC = {
    [8003,8]=>[94,9,"Paldea: Cortondo battle escort [QA]","PaldeaKatyCourt.enter?(@event_id,get_character(0))","NPC_B2W2_Baker"].freeze,
    [8003,4]=>[47,15,"Paldea: Cortondo course attendant [QA]","PaldeaCortondoTrial.field(@event_id,get_character(0),:inside)","NPC_DPP_Cowgirl"].freeze,
    [8005,3]=>[115,9,"Paldea: Levincia livestream registration [QA]","PaldeaLevinciaIono.court?(@event_id,get_character(0))","NPC_DPP_Cameraman"].freeze
  }.freeze
  NPC_ASSET_PINS={
    "NPC_B2W2_Baker"=>"f157a1eccffbb4f4fd0642e70d9a612a9ac08d676f0f89fd08f38a22d77d18b6",
    "NPC_DPP_Cowgirl"=>"15f8af9a800f315a74fb57d76282cb3ea733b4d797411e736b39c68c569382e5",
    "NPC_DPP_Cameraman"=>"a6bebd225217f90fa05bef4341168a63ee3cee284a085a49894466ddfb296820"
  }.freeze
  # Native digest preferred; JoiPlay-safe sealed crypto fallback if unavailable.
  def self.sha256_file(path)
    return nil unless File.file?(path)
    if defined?(Digest::SHA256)
      begin
        value=Digest::SHA256.file(path).hexdigest
        return value.downcase if value.is_a?(String) && value.match?(/\A[0-9a-fA-F]{64}\z/)
      rescue StandardError,ScriptError,NotImplementedError
        # Android can lack digest's native extension.
      end
    end
    if defined?(BlueMapIDKalosStartSeal) && BlueMapIDKalosStartSeal.respond_to?(:crypto)
      crypto=BlueMapIDKalosStartSeal.crypto
      value=crypto.sha256(File.binread(path)) if crypto && crypto.respond_to?(:sha256)
      return value.downcase if value.is_a?(String) && value.match?(/\A[0-9a-fA-F]{64}\z/)
    end
    nil
  rescue StandardError,ScriptError,NotImplementedError
    nil
  end
  def self.npc_asset?(name)
    pin=NPC_ASSET_PINS[name]
    return false unless pin
    @npc_assets||={}
    @npc_assets.fetch(name) do
      path="Graphics/Characters/#{name}.png"
      @npc_assets[name]=sha256_file(path)==pin
    end
  rescue StandardError,ScriptError
    false
  end
  SOURCE_PINS={
    "Data/blue-paldea-integrated-qa/Mapas.rb"=>["17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbF4c2f9969ea875bce0f8".downcase].freeze,
    "Data/blue-paldea-l5-expansion-qa/PaldeaL5ExpansionQA.rb"=>["aa818743a2c85b7304126c41f167d8b5d0a5e604eafe72f1200bd13c839201c5","11374cec852f2c3ee7f1877f7595fd9163ae86802c8203829838d5c363b872cd"].freeze,
    "Data/blue-paldea-kitakami-android/MapIDKitakamiSigns.rb.DISABLED"=>["fa974fd7ab8a146047ad618c414d3f9fb64e1850108ada9e5cb24300fcf9df27"].freeze,
    "Data/blue-paldea-kitakami-android/MapIDKitakamiFestival.rb.DISABLED"=>["dadcacda4853f40bee61356ea9ca90d3aa6eeff10c2be2d326e17c204650762b"].freeze,
    "Data/blue-paldea-kitakami-android/MapIDKitakamiFinale.rb.DISABLED"=>["62378d85906733131a914379e30bd80f7518f4cc71c6e75a4a8f190e76377979"].freeze
  }.freeze
  DIRECTIONS={2=>[0,1].freeze,4=>[-1,0].freeze,6=>[1,0].freeze,8=>[0,-1].freeze}.freeze
  def self.key(event); [event.map_id,event.id]; end
  def self.facing_dir(row); DIRECTIONS.key([row[0]-row[2],row[1]-row[3]]); end
  def self.native_row?(key,row)
    mid,eid=key
    case row[8]
    when :integrated
      defined?(PaldeaIntegrated) && PaldeaIntegrated::GATES[eid]==[mid,*row[0,8]]
    when :l5
      old=PaldeaL5ExpansionQA.gate_event(mid,eid) if defined?(PaldeaL5ExpansionQA)
      old && old[0,10]==[mid,eid,*row[0,8]] && old[12]==:dry
    when :kit
      defined?(PaldeaKitakamiSigns) &&
        BLUE_PALDEA_KITAKAMI_SIGNS[row[11]]==[mid,row[2,2],row[9]]
    else false
    end
  end
  def self.page(event)
    p=event.instance_variable_get(:@page)
    return nil unless p && event.instance_variable_get(:@trigger)==0 && p.trigger==0 && p.list.equal?(event.list)
    return nil unless p.graphic.character_name=="" && p.graphic.tile_id==0
    p
  end
  def self.script_bound?(event,code)
    event.list && event.list.any? {|c| [111,355,655].include?(c.code) && c.parameters.include?(code)}
  end
  def self.step_row(event)
    k=key(event)
    r=ROWS[k]; return nil unless r && event.name==r[9] && [event.x,event.y]==r[0,2]
    p=page(event)
    return nil unless p && (r[8]==:kit ? p.through==false : p.through==true) && script_bound?(event,r[10]) && native_row?(k,r)
    transfers=p.list.select{|c|c.code==201}
    return nil unless transfers.length==1 && transfers[0].parameters[0,5]==[0,*r[4,4]]
    # Only the intended native condition + native transfer; no overlapping menu/action.
    return nil unless p.list.all?{|c|[0,111,201,411,412,355,655].include?(c.code)}
    r
  end
  def self.front_row(event)
    r=FRONT[key(event)]
    r && event.name==r[4] && [event.x,event.y]==r[0,2] && !!page(event) && script_bound?(event,r[5]) ? r : nil
  end
  def self.npc_row(event)
    r=NPC[key(event)]
    r && event.name==r[2] && [event.x,event.y]==r[0,2] && !!page(event) && script_bound?(event,r[3]) ? r : nil
  end
  def self.live_context?(hero)
    hero.equal?($game_player) && $game_map && $game_temp && $PokemonGlobal &&
      !$game_temp.in_menu && !$game_temp.in_battle && !$game_temp.message_window_showing &&
      !$game_temp.player_transferring && !$game_temp.in_mini_update &&
      !hero.instance_variable_get(:@move_route_forcing) && !$PokemonGlobal.forced_movement?
  end
  def self.walk_before(hero,dir)
    clear
    return nil unless live_context?(hero) && !hero.moving? && !hero.jumping? && !pbMapInterpreterRunning? && DIRECTIONS[dir]
    # Look up only native anchor at the one next exact x/y for this route.
    x=hero.x; y=hero.y; delta=DIRECTIONS[dir]
    k=ROWS.find{|key,r| key[0]==$game_map.map_id && r[2,2]==[x,y] &&
      r[0,2]==[x+delta[0],y+delta[1]]}
    return nil unless k
    id,r=k[0][1],k[1]
    ev=$game_map.events[id]
    return nil unless ev && step_row(ev).equal?(r)
    [hero,$game_map,ev,r,dir].freeze
  end
  def self.walk_after(ticket)
    return unless ticket
    hero,map,ev,r,dir=ticket
    return unless live_context?(hero) && map.equal?($game_map) && map.events[ev.id].equal?(ev) &&
      hero.direction==dir && [hero.x,hero.y]==r[0,2] && !hero.jumping? &&
      step_row(ev).equal?(r)
    @walk=ticket
  end
  def self.clear
    @walk=nil; @dispatch=nil; @armed=nil
  end
  def self.finish(hero)
    # Movement accounting is external, never serialized and never set from moveto/load.
    walk=@walk
    dispatch=walk && walk[0].equal?(hero) && live_context?(hero) &&
      !hero.moving? && !hero.jumping? && hero.instance_variable_get(:@moved_this_frame) &&
      walk[1].equal?($game_map) && [hero.x,hero.y]==walk[3][0,2] &&
      hero.direction==walk[4] && !pbMapInterpreterRunning?
    if dispatch
      @dispatch=walk
      @walk=nil
      begin
        yield
      ensure
        @dispatch=nil
      end
    else
      @walk=nil if walk && !hero.moving?
      yield
    end
  end
  def self.can_dispatch?(ev,r)
    d=@dispatch
    d && d[2].equal?(ev) && d[3].equal?(r) && d[0].equal?($game_player) &&
      d[1].equal?($game_map) && $game_map.events[ev.id].equal?(ev) && 
      [$game_player.x,$game_player.y]==r[0,2] && $game_player.direction==d[4]
  end
  def self.arm(ev,r)
    @armed=@dispatch if ev.starting && can_dispatch?(ev,r)
  end
  def self.consume(event,r)
    armed=@armed
    @armed=nil if armed && armed[2].equal?(event)
    return false unless armed && armed[2].equal?(event) && armed[3].equal?(r) &&
      armed[0].equal?($game_player) && armed[1].equal?($game_map) &&
      $game_map.events[event.id].equal?(event) && [$game_player.x,$game_player.y]==r[0,2] &&
      $game_player.direction==armed[4] && step_row(event).equal?(r)
    i=pbMapInterpreter
    i && i.running? && i.instance_variable_get(:@event_id)==event.id
  end
  module EventPatch
    def trigger
      return 1 if MapIDPaldeaEventFixes.step_row(self)
      super
    end
    def through
      row=MapIDPaldeaEventFixes.step_row(self)
      return true if row && row[8]==:kit
      super
    end
    def over_trigger?
      return true if MapIDPaldeaEventFixes.step_row(self)
      return false if MapIDPaldeaEventFixes.front_row(self)
      super
    end
    def start
      row=MapIDPaldeaEventFixes.step_row(self)
      return super unless row
      return nil unless MapIDPaldeaEventFixes.can_dispatch?(self,row)
      result=super
      MapIDPaldeaEventFixes.arm(self,row)
      result
    end
    # Also handles Continue with a cached Game_Event whose graphic was blank.
    def character_name
      value=super
      return value unless value==""
      row=MapIDPaldeaEventFixes.npc_row(self)
      row && MapIDPaldeaEventFixes.npc_asset?(row[4]) ? row[4] : value
    end
    def refresh(*args,&block)
      ret=super
      step=MapIDPaldeaEventFixes.step_row(self)
      @through=true if step && step[8]==:kit
      row=MapIDPaldeaEventFixes.npc_row(self)
      if row && @character_name=="" && MapIDPaldeaEventFixes.npc_asset?(row[4]) && pbResolveBitmap("Graphics/Characters/"+row[4])
        @character_name=row[4]
      end
      ret
    end
  end
  module PlayerPatch
    def move_generic(dir,*rest,&block)
      ticket=MapIDPaldeaEventFixes.walk_before(self,dir)
      ret=super
      MapIDPaldeaEventFixes.walk_after(ticket)
      ret
    end
    def moveto(*args,&block)
      MapIDPaldeaEventFixes.clear
      super
    end
    def update_event_triggering(*args,&block)
      MapIDPaldeaEventFixes.finish(self) {super}
    end
  end
  # The pinned source guards originally require the hero on the adjacent origin.
  # The only semantic change is replacing this adjacency check with a one-shot
  # native completed-step receipt. All original owner/approved/access checks remain.
  module IntegratedGuard
    def cross?(eid,event)
      return super unless event && (r=MapIDPaldeaEventFixes.step_row(event)) && r[8]==:integrated
      return false unless eid==event.id && MapIDPaldeaEventFixes.consume(event,r) && $PokemonGlobal
      mid=$game_map.map_id; dest=r[4]
      return false unless approved?(mid) && approved?(dest) &&
        $game_map.events[eid].equal?(event) && [event.x,event.y]==r[0,2] &&
        event.name=="Paldea: #{mid} > #{dest}"
      return true if PaldeaIntegrated::RETURNS.include?(eid)
      return PaldeaIntegrated.campus_open? if mid==8086
      return true if PaldeaTreasureHunt.briefed?($PokemonGlobal)
      pbMessage("Antes de seguir, participe da abertura da Caça ao Tesouro na Academia.")
      false
    end
  end
  module L5Guard
    def cross?(eid,event)
      return super unless event && (r=MapIDPaldeaEventFixes.step_row(event)) && r[8]==:l5
      return false unless eid==event.id && MapIDPaldeaEventFixes.consume(event,r) && @ready && $PokemonGlobal
      mid=$game_map.map_id
      original=@gate_pair[[mid,eid]]
      return false unless original && original[0,10]==[mid,eid,*r[0,8]] &&
        $game_map.events[eid].equal?(event) && event.name==gate_nm(mid,eid) &&
        [event.x,event.y]==r[0,2] && locally_ready?(r[4])
      returning,condition,kind=original[10,3]
      return false if kind==:surf && (!($PokemonGlobal.respond_to?(:surfing) && $PokemonGlobal.surfing) || !campaign_surf_permitted?)
      return true if returning && condition==:none
      return PaldeaTreasureHunt.briefed?($PokemonGlobal) if condition==:treasure_hunt
      defined?(PaldeaL5StoryAccessQA) && PaldeaL5StoryAccessQA.allowed?(condition,$PokemonGlobal)
    end
  end
  module KitGuard
    def transfer?(stage,global:,map:,event:,id:,hero:,bag:)
      return super unless event && (r=MapIDPaldeaEventFixes.step_row(event)) && r[8]==:kit
      return false unless stage==r[11] && id==event.id && map.equal?($game_map) && hero.equal?($game_player) &&
        MapIDPaldeaEventFixes.consume(event,r) &&
        (PaldeaKitakamiSigns::WEST+PaldeaKitakamiSigns::EAST).include?(stage) &&
        PaldeaKitakamiSigns::F.owner?(map,event,id,r[9])
      return false unless PaldeaKitakamiSigns::S.study_ready?(global,bag) && duel?(global)
      return true if PaldeaKitakamiSigns::WEST.include?(stage)
      photos(global).include?(:loyalty_sign)
    end
  end
  def self.pins_match?
    SOURCE_PINS.all?{|path,allowed| allowed.include?(sha256_file(path))}
  end
  def self.install!
    return true if @installed
    return false unless defined?(PaldeaIntegrated) && defined?(PaldeaL5ExpansionQA) &&
      defined?(PaldeaKitakamiSigns) && defined?(Game_Event) && defined?(Game_Player)
    return false unless pins_match?
    Game_Event.prepend(EventPatch)
    Game_Player.prepend(PlayerPatch)
    PaldeaIntegrated.singleton_class.prepend(IntegratedGuard)
    PaldeaL5ExpansionQA.singleton_class.prepend(L5Guard)
    PaldeaKitakamiSigns.singleton_class.prepend(KitGuard)
    @installed=true
  end
  def self.installed?; @installed==true; end
  module Boot
    def note(message)
      result=super
      if message.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
        ok=MapIDPaldeaEventFixes.install!
        Paldea02.note("MAPID_EVENT_AUDIT_PALDEA #{ok ? 'READY' : 'SKIPPED_SOURCE'}")
      end
      result
    end
  end
  def self.install_boot!
    Paldea02.singleton_class.prepend(Boot) unless Paldea02.singleton_class.ancestors.include?(Boot)
  end
end

