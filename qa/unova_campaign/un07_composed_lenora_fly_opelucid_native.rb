module BlueUnovaLenoraStoneQA
  CUE="RELIC_JUNIPER_CALLED_AFTER_EXIT".freeze
  PAID="UNOVA_BW1_NEUTRAL_STONE_CUSTODY".freeze
  ITEM=:UNOVA_QA_SEALED_STONE
  def self.deliver
    return false if @busy || $DEBUG || !$game_map || $game_map.map_id!=4035 || !$game_player ||
      [$game_player.x,$game_player.y]!=[20,8] || $game_player.direction!=8 || !GameData::Item.exists?(ITEM)
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE")
    flags=state.fetch("field_events")
    marks=flags.fetch("UNOVA",[])
    return false unless marks.include?(CUE) && !marks.include?(PAID)
    @busy=true
    begin
      return false unless $bag.add_all(ITEM,1)
      flags["UNOVA"]=marks+[PAID]
      true
    ensure
      @busy=false
    end
  end
end

module BlueUnovaCustodyFlight
  DEST=[4024,20,32].freeze
  def self.route?
    state=BlueUnovaFennelCut.regional_state
    !$DEBUG && $game_map && $game_map.map_id==4024 &&
      [$game_player.x,$game_player.y]==[43,15] && state &&
      state.fetch("field_events").fetch("UNOVA",[]).include?("ICIRRUS_ARRIVED_FROM_TWIST")
  end
  def self.fly_to_visited(destination,diagnostic=false)
    reasons=[]
    reasons<<"debug" if $DEBUG
    reasons<<"outdoor=#{($game_map && $game_map.metadata&.outdoor_map).inspect}" unless $game_map && $game_map.metadata&.outdoor_map
    reasons<<"wrong origin" unless $game_map && $game_map.map_id==4035
    reasons<<"follower" unless $game_player && $game_player.can_map_transfer_with_follower?
    reasons<<"wrong destination" if destination!=DEST
    reasons<<"unvisited" unless $PokemonGlobal.visitedMaps[4024]
    state=BlueUnovaFennelCut.regional_state
    reasons<<"not Unova" unless state
    if state
      reasons<<"missing Jet" unless BlueRegions.local_achievements(state,"UNOVA").include?("JET")
      required=[BlueUnovaLenoraStoneQA::PAID,"ICIRRUS_ARRIVED_FROM_TWIST","FLY_LOCAL"]
      reasons<<"missing marks #{(required-state.fetch('field_events').fetch('UNOVA',[])).inspect}" unless
        required.all? { |m| state.fetch("field_events").fetch("UNOVA",[]).include?(m) }
      access=BlueRegions.field_access(state,"UNOVA","FLY",true)
      reasons<<"regional field access #{access.inspect}" unless access==:allowed
    end
    pkmn=$player.get_pokemon_with_move(:FLY)
    reasons<<"HM02 quantity=#{$bag.quantity(:HM02)} or active Fly user absent" unless $bag.quantity(:HM02)>0 && pkmn && pkmn.able?
    unless reasons.empty?
      raise "qualified Fly unexpectedly refused: #{reasons.join(', ')}" if diagnostic
      return false
    end
    $game_temp.fly_destination=destination.dup
    pbFlyToNewLocation(pkmn)
  end
end

module BlueUnovaTubelineGateQA
  QA=BlueMapIDComposedQA
  CUSTODY="UNOVA_BW1_NEUTRAL_STONE_CUSTODY".freeze
  TALK="TUBELINE_GHETSIS_AFTER_CUSTODY".freeze
  ARRIVED="OPELUCID_ARRIVED_FROM_ROUTE9".freeze
  STATEMENT="Ghetsis: Sua busca já chegou até esta ponte. Em Opelucid, você vai ouvir outra parte da história."
  E=[
    [4053,1,[43,15],4068,[1,13]],[4068,2,[49,13],4054,[1,13]],
    [4054,2,[39,13],4041,[1,18]],[4041,1,[0,18],4054,[38,13]],
    [4054,1,[0,13],4068,[48,13]],[4068,1,[0,13],4053,[42,15]]
  ].map { |a,i,pt,b,to| {"source"=>a,"event"=>i,"threshold"=>pt,"destination"=>b,"arrival"=>to} }.freeze
  def self.open?(mid,x,y)
    return false if $DEBUG || QA.position!=[mid,x,y]
    state=BlueUnovaFennelCut.regional_state
    state && BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE") &&
      state.fetch("field_events").fetch("UNOVA",[]).include?(CUSTODY)
  end
  def self.story_state
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE")
    events=state.fetch("field_events")
    events if events.fetch("UNOVA",[]).include?(CUSTODY)
  end
  def self.east?
    e=story_state
    open?(4068,49,13) && e && e.fetch("UNOVA",[]).include?(TALK)
  end
  def self.plaza?
    e=story_state
    open?(4054,39,13) && e && e.fetch("UNOVA",[]).include?(TALK)
  end
  def self.ghetsis
    return false unless !$DEBUG && QA.position==[4068,26,13] && $game_player.direction==8
    e=story_state
    return false unless e && !e.fetch("UNOVA",[]).include?(TALK)
    pbMessage(STATEMENT)
    e["UNOVA"]=e.fetch("UNOVA",[])+[TALK]
    true
  end
  def self.arrival
    e=story_state
    return false unless !$DEBUG && QA.position==[4041,6,18] && e
    f=e.fetch("UNOVA",[])
    return false if !f.include?(TALK) || f.include?(ARRIVED)
    e["UNOVA"]=f+[ARRIVED]
    true
  end
  def self.talk
    QA.path_to([26,13]).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(3).starting,"Tubeline Ghetsis cannot be faced")
    it=QA.start_interpreter(3)
    max=System.uptime+5
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<max,"Ghetsis speech skipped the bridge")
      Graphics.update if it.running?
    end
  end
  def self.closed(edge)
    QA.start_door(edge)
    it=QA.start_interpreter(edge.fetch("event"))
    max=System.uptime+4
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<max,"gate opened or stalled without custody")
      Graphics.update if it.running?
    end
    QA.require!(QA.position==[edge.fetch("source"),*edge.fetch("threshold")],"closed gate moved a player")
    QA.step(4)
  end
  R8={"source"=>4024,"event"=>1,"threshold"=>[43,15],"destination"=>4053,"arrival"=>[1,15]}.freeze
  R8_BACK={"source"=>4053,"event"=>2,"threshold"=>[0,15],"destination"=>4024,"arrival"=>[42,15]}.freeze
  def self.lenora
    QA.path_to([20,8]).each { |d| QA.step(d) }
    $game_player.turn_up
    $game_player.check_event_trigger_there([0])
    QA.require!($game_map.events.fetch(1).starting,"Lenora was unreachable at the Nacrene museum steps")
    it=QA.start_interpreter(1)
    limit=System.uptime+5
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<limit,"the Lenora scene unexpectedly transferred")
      Graphics.update if it.running?
    end
  end
  def self.prove(profile)
    saves=File.realpath(File.join(profile,"saves"))
    QA.require!(Dir.empty?(saves),"scratch save profile not empty")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-tubeline-entry-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-tubeline-entry-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    infos=load_data("Data/MapInfos.rxdata")
    QA.require!(infos.size==213 && [4024,4035,4041,4053,4054,4068].all? { |id| infos.key?(id) } &&
      ![4017,4034,4040,4042,4045,4046].any? { |id| infos.key?(id) },"fixture exceeded corridor scope")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4035,40,17]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    state=BlueRegions.new_state("UNOVA")
    $PokemonGlobal.blue_regions=state
    marks=state.fetch("field_events")
    QA.require!(BlueRegions.award(state,"UNOVA","FREEZE") && BlueRegions.award(state,"UNOVA","JET"),
      "incoming Fly and Freeze antecedents unavailable")
    GameData::MapMetadata.register({id:4035,outdoor_map:true})
    GameData::MapMetadata.register({id:4024,outdoor_map:true})
    item=BlueUnovaLenoraStoneQA::ITEM
    GameData::Item.register({id:item,real_name:"Relíquia selada de Unova (QA)",pocket:8,price:0,
      field_use:0,consumable:false,flags:["KeyItem"],real_description:"A natureza da relíquia não foi revelada."})
    QA.require!($bag.add_all(:HM02,1),"HM02 antecedent unavailable")
    mon=Pokemon.new(:PIDGEOT,36)
    mon.moves.replace([Pokemon::Move.new(:FLY)])
    $player.party.replace([mon])
    baseline=[BlueUnovaLenoraStoneQA::CUE,"ICIRRUS_ARRIVED_FROM_TWIST","FLY_LOCAL"]
    marks["UNOVA"]=baseline.dup
    start_count=$stats.fly_count
    $PokemonGlobal.visitedMaps[4024]=true
    dest=BlueUnovaCustodyFlight::DEST
    QA.require!(!BlueUnovaCustodyFlight.fly_to_visited(dest) && $stats.fly_count==start_count &&
      $game_temp.fly_destination.nil?,"flight went ahead without custody")
    lenora
    lenora
    QA.require!(marks["UNOVA"]==baseline+[CUSTODY] && $bag.quantity(item)==1,"Nacrene did not produce real custody")
    QA.require!(!BlueUnovaCustodyFlight.fly_to_visited([4040,1,1]),"reserved Castle became a Fly destination")
    $PokemonGlobal.visitedMaps[4024]=false
    QA.require!(!BlueUnovaCustodyFlight.fly_to_visited(dest),"proof accepted an unvisited destination")
    $PokemonGlobal.visitedMaps[4024]=true
    # Discard blocking narration only; the hidden move animation and Fly transfer are stock.
    def BlueUnovaCustodyFlight.pbMessage(line); $blue_qa_fly_lines<<line; end
    $blue_qa_fly_lines=[]
    status=File.join(profile,"progress.txt")
    File.binwrite(status,"custody earned; calling stock Fly")
    # This stock fork does not advance its general Fly counter for the field move.
    # Observe native Scene_Map dispatch instead, without replacing the transfer.
    $blue_qa_native_fly_trace=[]
    def scene.transfer_player(*args,&block)
      if $blue_qa_track_fly
        $blue_qa_native_fly_trace<<[$game_map.map_id,$game_temp.player_new_map_id,
          $game_temp.player_new_x,$game_temp.player_new_y]
      end
      super(*args,&block)
    end
    begin
      $blue_qa_track_fly=true
      result=BlueUnovaCustodyFlight.fly_to_visited(dest,true)
    ensure
      $blue_qa_track_fly=false
    end
    File.binwrite(status,"stock Fly returned #{result.inspect} at #{QA.position.inspect}; native transfer #{$blue_qa_native_fly_trace.inspect}")
    QA.require!(result && QA.position==dest && $blue_qa_native_fly_trace==[[4035,*dest]] &&
      $game_temp.fly_destination.nil? && $PokemonGlobal.blue_regions.equal?(state),
      "stock Fly did not perform exactly one native Nacrene-to-Icirrus transfer with custody")
    proof=[QA.cross(scene,R8),QA.cross(scene,E[0])]
    closed(E[1])
    $blue_tubeline_lines=[]
    def BlueUnovaTubelineGateQA.pbMessage(line); $blue_tubeline_lines<<line; end
    talk
    talk
    QA.require!(marks["UNOVA"]==baseline+[CUSTODY,TALK] && $blue_tubeline_lines==[STATEMENT],
      "Ghetsis scene duplicated or rewrote the dragon choice")
    proof<<QA.cross(scene,E[1])
    proof<<QA.cross(scene,E[2])
    QA.start_door({"source"=>4041,"event"=>2,"threshold"=>[6,18]})
    it=QA.start_interpreter(2)
    max=System.uptime+5
    while it.running?
      it.update
      QA.require!(!$game_temp.player_transferring && System.uptime<max,"arrival skipped the city threshold")
      Graphics.update if it.running?
    end
    QA.require!(marks["UNOVA"]==baseline+[CUSTODY,TALK,ARRIVED] && [2,4,6,8].none? { |d| $game_map.passableStrict?(23,0,d) },
      "Opelucid arrival was not earned, or Route 10 opened")
    marks["UNOVA"]=[]
    [3,4,5].each { |i| proof<<QA.cross(scene,E[i]) }
    proof<<QA.cross(scene,R8_BACK)
    QA.require!(proof.length==8 && proof.all? { |row| row.fetch("steps")>0 } &&
       QA.position==[4024,42,15] && (Dir.children(saves)-["Auto 1.rxdata"]).empty?,"unsafe neutral Tubeline roundtrip")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n1:1|8|1:1|"+Dir.children(saves).length.to_s)
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaTubelineGateQANoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaTubelineGateQANoModal)
  PluginManager.runPlugins
  BlueUnovaTubelineGateQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
