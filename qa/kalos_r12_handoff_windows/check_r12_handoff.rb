# Original Shalour rival and isolated Route12 gate, isolated Windows.
module KalosR12HandoffWindowsProof
  MARKER="KALOS_WINDOWS_R12_HANDOFF_NATIVE_OK:NATIVE_HM03_ONCE_UNINSTALLED_FIELD_POLICY_FAILS_CLOSED"
  COUNTS={"W"=>56,"N"=>1,"D"=>1,"M"=>1,"H"=>1,"R"=>1,"P"=>1}.freeze
  ARITY={"W"=>4,"N"=>5,"D"=>9,"M"=>9,"H"=>5,"R"=>5,"P"=>9}.freeze
  WINS=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  PRIOR=%w[sycamore_won sycamore_partner r07_snorlax_result glittering_fossil].freeze

  def self.check(ok,msg); raise "Kalos R12 Native Handoff QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.mode; @mode; end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_R12_HANDOFF_RESULT"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosRoute12Surf) && !defined?(BlueRegionalPolicy) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/r12-handoff-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==%w[R12_OESTE SHALOUR] && ids.values.uniq.length==2,"expected native town and Route12 destination")
    town,route=ids.values_at("SHALOUR","R12_OESTE")
    rows=File.readlines("Data/r12-handoff-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"malformed native itinerary")
      [op,row.map { |s| Integer(s,10) }]
    end
    gate=[town,35,13,5,6,route,1,13,6]
    rival=[town,32,13,1701,8]
    check(rows.reject { |op,_| op=="W" }==[["N",rival],["D",gate],["M",gate],["H",rival],["R",rival],["P",gate]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong gated original Route12 path")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb
      KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb
      KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb
      KalosShalourGym.rb KalosShalourTower.rb KalosTowerMega.rb RegionalPolicy.rb KalosRoute12Surf.rb].each do |file|
      load File.join(game,"Data",file)
    end
    source=BlueKalosRoute12Surf
    tower=BlueKalosTowerMega
    source.singleton_class.attr_accessor :qa_messages
    source.qa_messages=[]
    def source.pbMessage(text,*); qa_messages<<text; nil; end
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass native passability")
    $game_system.encounter_disabled=true
    check($PokemonGlobal.blue_regions.nil?,"region already initialized")
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags.empty? && !source.ready? && !source.route_open?(true),"invalid fresh native prestate")
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior Viola checkpoint rejected")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","r07_snorlax_result"=>"defeated")
    check(BlueKalosCamphrier.r05_open? && BlueKalosRouteSeven.bridge_open?,"prior R05/R07 checkpoint rejected")
    WINS.each { |key| flags[key]=true }
    flags["glittering_fossil"]="JAWFOSSIL"
    check(BlueKalosCyllage.coast_open? && !BlueKalosCyllageField.route_open?,"wrong prior coast state")
    check(BlueRegions.award(state,"KALOS","CLIFF") && BlueKalosCyllageField.route_open?,"prior Grant checkpoint rejected")
    flare=BlueKalosGeosenge::FLARE_KEYS
    flare.each { |key| flags[key]=true }
    flags["geosenge_korrina_won"]=true
    flags[BlueKalosReflection::R11_DUO_WON]=true # Real native receipt from 46699144832.
    flags[BlueKalosShalourTower::RIVAL_WIN]=true
    flags["shalour_korrina_won"]=true
    check(BlueRegions.award(state,"KALOS","RUMBLE") && source.rumble? && tower.stairs_open? &&
      !flags.key?(tower::TRIAL_WIN) && !flags.key?(source::HM_KEY),"invalid prior gym outcomes")
    check(!defined?(BlueRegionTravel) && !File.exist?("Kanto pilot.json") &&
      BlueRegionalPolicy.state.nil? && BlueRegionalPolicy.field_result(:SURF)==:native,"standalone is not installed regional campaign")
    check(source.surf_item?(:HM03) && !source.surf_item?(:HMSURF) &&
      !GameData::Item.get(:HM03).consumable && $bag.quantity(:HM03)==0,"exact stock HM03 Surf source missing")
    hm_key=source::HM_KEY
    base_keys=flags.keys
    badge_bits=$player.badges.dup
    party=$player.party
    party_before=Marshal.dump(party)
    receive=source.method(:pbReceiveItem)
    check(receive.owner==Object,"not native item receiver")
    delivered=[]
    source.define_singleton_method(:pbReceiveItem) do |id,count=1|
      KalosR12HandoffWindowsProof.check(KalosR12HandoffWindowsProof.mode=="H" && id==:HM03 && count==1 &&
        delivered.empty? && $bag.quantity(:HM03)==0 && source.post_tower_complete?(true),"invalid or early Surf HM award")
      result=receive.call(id,count)
      delivered<<[id,count,$bag.quantity(id),result]
      result
    end
    markers={tower::READY_FILE=>tower::READY_VALUE,source::READY_FILE=>source::READY_VALUE}
    check(markers.keys.none? { |p| File.exist?(p) || File.symlink?(p) },"detached source markers preseeded")
    made=[]
    $map_factory.setup(town)
    $game_player.moveto(22,1)
    scene,old=Scene_Map.new,$scene
    before_mega=_INTL("Com a Insígnia Rumble, volte à Torre Mestra e complete o treino de Mega Evolução no terraço.")
    before_hm=_INTL("Fale com seu rival junto à saída leste de Shalour para receber a MO de Surf.")
    begin
      markers.each do |p,value|
        File.open(p,"wx") { |f| f.write(value) }
        made<<p
      end
      check(source.ready? && tower.ready? && !source.post_tower_complete?(true),"detached markers granted story outcome")
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && at[0]==town && $player.badges==badge_bits &&
          $player.party.equal?(party) && Marshal.dump(party)==party_before &&
          !flags.key?("r12_lapras_received") && !source.route_open?(true) &&
          BlueRegionalPolicy.state.nil? && BlueRegionalPolicy.field_result(:SURF)==:native,
          "unrelated story state or gate altered without integration")
        @mode=op
        case op
        when "W"
          walk(scene,*row)
        when "N"
          before=source.qa_messages.length
          native_action(scene,row)
          check(source.qa_messages[before..]==[before_mega] && delivered.empty? && !flags.key?(hm_key),
            "rival ignored native Mega prerequisite")
          trace("R12_RIVAL_REFUSES_BEFORE_MEGA_RECEIPT")
        when "D"
          deny(scene,row,source,before_mega)
          check(!flags.key?(tower::TRIAL_WIN) && delivered.empty?,"door mutated Mega or Surf outcome")
          flags[tower::TRIAL_WIN]=true # Real isolated native run 46730574007.
          check(source.post_tower_complete?(true) && !source.route_open?(true),"prior Mega granted Surf or route")
          trace("R12_PHYSICAL_DOOR_DENIED_BEFORE_MEGA")
        when "M"
          check(!flags.key?(hm_key) && $bag.quantity(:HM03)==0,"setup injected HM")
          deny(scene,row,source,before_hm)
          trace("R12_PHYSICAL_DOOR_DENIED_WITHOUT_RIVAL_HM")
        when "H","R"
          e=event(row,0)
          before=source.qa_messages.length
          check(e.name=="KALOS_R12_RIVAL_SURF","wrong original HM rival identity")
          native_action(scene,row)
          messages=source.qa_messages[before..]
          intro=_INTL("Seu rival: Você venceu Korrina! Esta MO pode ajudar na travessia da Rota 12.")
          check(delivered==[[:HM03,1,1,true]] && flags[hm_key]=="HM03" && $bag.quantity(:HM03)==1 &&
            BlueRegionalPolicy.hm_owned?(:SURF) && messages.first==intro && messages.length==(op=="H" ? 3 : 1),
            "original rival failed native receipt, repeated delivery, or message")
          trace(op=="H" ? "R12_RIVAL_NATIVE_HM03_SURF_ONCE" : "R12_RIVAL_REPEAT_NO_DUPLICATE")
        when "P"
          check(flags[hm_key]=="HM03" && $bag.quantity(:HM03)==1 && source.post_tower_complete?(true) &&
            BlueRegionalPolicy.field_result(:SURF)==:native,"wrong standalone policy prestate")
          deny(scene,row,source,before_hm)
          trace("R12_STANDALONE_PHYSICAL_DOOR_FAILS_CLOSED_POLICY_NATIVE_NOT_ALLOWED")
        end
      end
    ensure
      @mode=nil
      made.each { |p| File.delete(p) if File.file?(p) && !File.symlink?(p) }
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(at==[town,22,1] && $bag.quantity(:HM03)==1 && delivered==[[:HM03,1,1,true]] &&
      flags.keys.sort==(base_keys+[tower::TRIAL_WIN,hm_key]).sort &&
      !source.ready? && !tower.ready? && !source.route_open?(true) &&
      BlueRegionalPolicy.field_result(:SURF)==:native,"wrong return, gate or cleanup")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.deny(scene,row,npc,expected)
    map,x,y,_id,d,*_=row
    e=event(row,1)
    messages=npc.qa_messages.length
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(d,true)
    due=System.uptime+4
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    check(e.starting,"failed to step onto the authored guarded door")
    due=System.uptime+8
    loop do
      frame(scene)
      check(at[0]==map,"native refusal unexpectedly transferred player")
      break if npc.qa_messages.length==messages+1 && !e.starting &&
        !$game_system.map_interpreter.running? && !$game_player.moving?
      check(System.uptime<due,"east gate refusal did not finish")
    end
    check(npc.qa_messages[messages..]==[expected],"wrong native refusal message #{npc.qa_messages[messages..].inspect}")
    unless at==[map,x,y]
      dx,dy=DIR.fetch(d)
      check(at==[map,x+dx,y+dy],"gate refusal moved past trigger")
      walk(scene,map,x+dx,y+dy,{2=>8,4=>6,6=>4,8=>2}.fetch(d))
    end
  end

  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  def self.frame(scene); Graphics.update; Input.update; scene.update; end
  def self.walk(scene,map,x,y,d)
    dx,dy=DIR.fetch(d)
    check($game_player.passable?(x,y,d),"authored step blocked at #{map}/#{x},#{y}")
    $game_player.move_generic(d,true)
    due=System.uptime+3
    while $game_player.moving? || $game_player.jumping?
      frame(scene)
      check(System.uptime<due,"footstep stalled")
    end
    check(at==[map,x+dx,y+dy],"ordinary footstep landed elsewhere")
  end
  def self.event(row,trigger)
    map,x,y,id,d=row
    e=$game_map.events[id]
    dx,dy=DIR.fetch(d)
    check(e && [e.x,e.y,e.trigger]==[x+dx,y+dy,trigger],"missing authored #{map}/#{id}")
    e
  end
  def self.native_action(scene,row,seconds=8)
    e=event(row,0)
    $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native NPC action did not start")
    due=System.uptime+seconds
    loop do
      frame(scene)
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"NPC action did not return")
    end
    check(at==row[0,3],"NPC action moved player")
  end
end
