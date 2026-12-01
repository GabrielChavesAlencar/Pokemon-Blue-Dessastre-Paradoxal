# Original Tower physical upper route only. No Gym/Mega battle or reward.
module KalosShalourMegaEntryWindowsProof
  MARKER="KALOS_WINDOWS_SHALOUR_MEGA_ENTRY_NATIVE_OK:THREE_GUARDS_FOUR_TRANSFERS_TERRACE_APPROACH_NO_MEGA"
  COUNTS={"W"=>144,"T"=>4,"D"=>1,"B"=>1,"R"=>1,"A"=>1}.freeze
  ARITY={"W"=>4,"T"=>9,"D"=>9,"B"=>9,"R"=>9,"A"=>5}.freeze
  WINS=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  PRIOR=%w[sycamore_won sycamore_partner r07_snorlax_result glittering_fossil].freeze

  def self.check(ok,msg); raise "Kalos Shalour Tower Upper Entry Windows QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.mode; @mode; end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_SHALOUR_MEGA_ENTRY_RESULT"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosTowerMega) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/shalour-mega-entry-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==3 && ids.keys.sort==%w[TORRE_MESTRA_SUPERIOR TORRE_MESTRA_TERRACO TORRE_MESTRA_TERREO] &&
      ids.values.uniq.length==3,"not exactly three detached authored Tower maps")
    ground,upper,terrace=ids.values_at("TORRE_MESTRA_TERREO","TORRE_MESTRA_SUPERIOR","TORRE_MESTRA_TERRACO")
    rows=File.readlines("Data/shalour-mega-entry-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"malformed native itinerary")
      [op,row.map { |s| Integer(s,10) }]
    end
    stairs=[ground,24,5,2,8,upper,6,18,8]
    approach=[terrace,12,6,1801,8]
    check(rows.reject { |op,_| op=="W" }==[
      ["D",stairs],["B",stairs],["R",stairs],["T",stairs],
      ["T",[upper,8,2,1,8,terrace,12,15,8]],["A",approach],
      ["T",[terrace,12,15,1,2,upper,8,2,2]],["T",[upper,6,18,2,2,ground,24,5,2]]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong physical Tower upper itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb
       KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb
       KalosCyllage.rb KalosCyllageField.rb KalosGeosenge.rb KalosReflection.rb
       KalosShalourGym.rb KalosShalourTower.rb KalosTowerMega.rb].each { |file| load File.join(game,"Data",file) }
    source=BlueKalosTowerMega
    tower=BlueKalosShalourTower
    gym=BlueKalosShalourGym
    source.singleton_class.attr_accessor :qa_messages
    source.qa_messages=[]
    def source.pbMessage(text,*); qa_messages<<text; nil; end
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass native passability")
    $game_system.encounter_disabled=true
    check($PokemonGlobal.blue_regions.nil?,"region already initialized")
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags.empty? && !source.ready? && !source.stairs_open?,"invalid fresh native prestate")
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
    rival=tower::RIVAL_WIN
    winner="shalour_korrina_won"
    skaters=gym::TRAINERS.values.map { |row| row[2] }
    check(source.flags.equal?(flags) && !flags.key?(rival) && !flags.key?(winner) &&
      !source.ready? && !source.stairs_open? && !source.tutorial_complete?,
      "prior cave route altered Tower upper state")
    flags[rival]=true # Prior native Tower Council result (46711291760).
    skaters.each { |key| flags[key]=true } # Prior native rink results (46717507160).
    flags[winner]=true # Prior real Gym leader result (46720684993), isolated missing-badge negative.
    check(gym.arena_open? && !source.stairs_open? &&
      BlueRegions.local_achievements(state,"KALOS")==["BUG","CLIFF"],
      "missing-Rumble fixture improperly opened upper floors")
    trace("TOWER_UPPER_USES_PREVIOUS_NATIVE_COUNCIL_AND_SHALOUR_RECEIPTS")
    check(!GameData::Trainer.exists?(:BLUE_KALOS_TOWER_SUCCESSOR,"Korrina",0) &&
      !$bag.has?(:MEGARING) && !$bag.has?(:LUCARIONITE) &&
      !$bag.has?(:TM47) && $stats.respond_to?(:mega_evolution_count),
      "separate Mega successor or reward unexpectedly installed")
    badge_bits=$player.badges.dup
    mega_count=$stats.mega_evolution_count
    base_keys=flags.keys
    initial_bag=Marshal.dump($bag)
    party=$player.party
    snapshot=Marshal.dump(party)
    $map_factory.setup(ground)
    $game_player.moveto(14,22)
    scene,old=Scene_Map.new,$scene
    traversals=approaches=0
    arrivals=%w[TOWER_UPPER_SOUTH_6_18 TOWER_TERRACE_SOUTH_12_15
                TOWER_UPPER_NORTH_8_2_RETURN TOWER_COUNCIL_24_5_RETURN]
    locked=_INTL("A escada abre após vencer Korrina no ginásio de Shalour.")
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && $player.badges==badge_bits && $stats.mega_evolution_count==mega_count &&
          !source.ready? && !tower.ready? && !gym.ready? && !source.tutorial_complete? &&
          $player.party.equal?(party) && $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?,
          "unrelated route, party or Mega state changed")
        @mode=op
        case op
        when "W"
          walk(scene,*row)
        when "D"
          check(flags[rival]==true && flags[winner]==true && !source.stairs_open? &&
            !BlueRegions.local_achievements(state,"KALOS").include?("RUMBLE"),"wrong missing Rumble guard")
          deny(scene,row,source,locked)
          trace("TOWER_STAIRS_NATIVE_REFUSAL_MISSING_RUMBLE_ONLY")
          check(BlueRegions.award(state,"KALOS","RUMBLE"),"prior real gym award could not be reproduced")
          flags.delete(winner)
        when "B"
          check(flags[rival]==true && !flags.key?(winner) && !source.stairs_open? &&
            BlueRegions.local_achievements(state,"KALOS").include?("RUMBLE"),"wrong missing native Gym winner flag")
          deny(scene,row,source,locked)
          trace("TOWER_STAIRS_NATIVE_REFUSAL_MISSING_KORRINA_WIN_ONLY")
          flags[winner]=true
          flags.delete(rival)
        when "R"
          check(!flags.key?(rival) && flags[winner]==true && !source.stairs_open? &&
            BlueRegions.local_achievements(state,"KALOS").include?("RUMBLE"),"wrong missing Council rival guard")
          deny(scene,row,source,locked)
          trace("TOWER_STAIRS_NATIVE_REFUSAL_MISSING_COUNCIL_RIVAL_ONLY")
          flags[rival]=true
          check(source.stairs_open? && !source.ready? && !source.tutorial_complete?,
            "restoring the actual prior receipts did not open stairs only")
        when "T"
          check(source.stairs_open? && flags[rival]==true && flags[winner]==true && !source.tutorial_complete?,
            "Tower transfer without required prior receipts")
          transfer(scene,row)
          trace(arrivals.fetch(traversals))
          traversals+=1
        when "A"
          e=event(row,0)
          check(traversals==2 && at==[terrace,12,6] && e.name=="KALOS_MEGA_KORRINA" && !e.starting &&
            !$game_system.map_interpreter.running? && !flags.key?(source::TRIAL_WIN),
            "wrong original terrace Korrina approach or unexpected event")
          $game_player.turn_generic(row[4]) # Face only; never invoke the NPC action.
          check(!e.starting && source.qa_messages.length==3,"approaching Korrina unexpectedly activated an event")
          approaches+=1
          trace("TOWER_TERRACE_KORRINA_APPROACH_ONLY_NO_INTERACTION")
        end
      end
    ensure
      @mode=nil
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(traversals==4 && approaches==1 && at==[ground,14,22] && source.stairs_open? &&
      !source.ready? && !source.tutorial_complete? && $stats.mega_evolution_count==mega_count &&
      Marshal.dump($bag)==initial_bag && Marshal.dump($player.party)==snapshot && flags.keys.sort==base_keys.sort &&
      BlueRegions.local_achievements(state,"KALOS")==["BUG","CLIFF","RUMBLE"],
      "wrong native return or unproven Mega award, bag change, or progression")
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
    check(e.starting,"failed to step onto the authored authored guarded door")
    due=System.uptime+8
    loop do
      frame(scene)
      check(at[0]==map,"native refusal unexpectedly transferred player")
      break if npc.qa_messages.length==messages+1 && !e.starting &&
        !$game_system.map_interpreter.running? && !$game_player.moving?
      check(System.uptime<due,"north gate refusal did not finish")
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
  def self.transfer(scene,row)
    _map,x,y,_id,d,dest,tx,ty,facing=row
    e=event(row,1)
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(d,true)
    due=System.uptime+4
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    check(e.starting,"did not step on native author portal at #{x},#{y}")
    due=System.uptime+8
    loop do
      frame(scene)
      break if at==[dest,tx,ty] && $game_player.direction==facing &&
        !$game_player.moving? && !$game_player.jumping?
      check(System.uptime<due,"native author transition did not settle")
    end
  end
end
