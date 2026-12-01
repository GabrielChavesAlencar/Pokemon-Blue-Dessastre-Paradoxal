# Original gate, HM pickup, dry path, sealed paths and native return, Windows only.
module KalosRouteTenWindowsProof
  MARKER="KALOS_WINDOWS_R10_NATIVE_OK:HM04_CLIFF_NORTH_GATE_MENHIR_RETURN"
  COUNTS={"W"=>120,"T"=>2,"D"=>1,"B"=>2,"H"=>1,"S"=>1,"P"=>1,"R"=>1}.freeze
  ARITY={"W"=>4,"T"=>9,"D"=>9,"B"=>5,"H"=>5,"S"=>5,"P"=>5,"R"=>5}.freeze
  MAPS=%w[R10 CYLLAGE].freeze
  ACTIONS=%w[H S P R].freeze
  WINS=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  PREVIOUS=%w[sycamore_won sycamore_partner r07_snorlax_result glittering_fossil].freeze

  def self.check(ok,msg); raise "Kalos Route 10 Windows QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.op; @op; end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_R10_RESULT"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCyllageField) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/r10-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==%w[CYLLAGE R10] && ids.values.uniq.length==2,
      "wrong isolated Windows-only footprint")
    rows=File.readlines("Data/r10-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"wrong native route instruction")
      [op,row.map { |s| Integer(s,10) }]
    end
    acts=rows.select { |op,_| ACTIONS.include?(op) }
    check(ARITY.keys.all? { |key| rows.count { |op,_| op==key }==COUNTS.fetch(key) } &&
      rows.select { |op,_| op=="T" }.map { |_,r| r[5] }==MAPS.map { |area| ids.fetch(area) } &&
      acts.map(&:first)==ACTIONS &&
      acts.map { |_,r| [r[0],r[3]] }==[[ids["CYLLAGE"],1001],[ids["R10"],1003],
        [ids["R10"],1001],[ids["CYLLAGE"],1001]],"wrong authored Grant guide, route sign, or boulder")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb
       KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb
       KalosCyllage.rb KalosCyllageField.rb].each { |file| load File.join(game,"Data",file) }
    npc=BlueKalosCyllageField
    original=npc.method(:pbReceiveItem)
    check(original.owner==Object,"original Windows item receiver missing")
    npc.singleton_class.attr_accessor :qa_messages,:qa_rewards
    npc.qa_messages=[]
    npc.qa_rewards=[]
    def npc.pbMessage(text,*); qa_messages<<text; nil; end
    npc.define_singleton_method(:pbReceiveItem) do |item,quantity=1|
      KalosRouteTenWindowsProof.check(KalosRouteTenWindowsProof.op=="H" && item==:HM04 && quantity==1 &&
        qa_rewards.empty? && $bag.quantity(:HM04)==0,"unexpected or repeat field reward")
      native=original.call(item,quantity)
      qa_rewards<<[item,quantity,$bag.quantity(:HM04),native]
      native
    end
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass native passability")
    $game_system.encounter_disabled=true
    check($PokemonGlobal.respond_to?(:blue_regions) && $PokemonGlobal.blue_regions.nil?,"wrong fresh native game")
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags.empty? && !npc.route_open? && !BlueKalosCyllage.battle_ready? &&
      !BlueKalosGlittering.ready?,"Cyllage or road already initialized")
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior native BUG didn't open R04")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","r07_snorlax_result"=>"defeated")
    check(BlueKalosCamphrier.r05_open? && BlueKalosRouteSeven.bridge_open? &&
      BlueKalosGlittering.flags.equal?(flags),"wrong previous native route predicates")
    WINS.each { |key| flags[key]=true }
    flags["glittering_fossil"]="JAWFOSSIL" # Proven in the previous Windows-only fossil/city trail.
    check(BlueKalosCyllage.coast_open? && npc.flags.equal?(flags) && !npc.route_open? &&
      BlueRegions.local_achievements(state,"KALOS")==["BUG"],"wrong native prior city access or premature route approval")
    bag=$bag
    badges=$player.badges.dup
    party=$player.party
    party.clear
    partner=Pokemon.new(:BULBASAUR,10)
    party<<partner
    item=GameData::Item.get(:HM04)
    check(item.id==:HM04 && item.is_HM? && item.move==:STRENGTH && item.field_use==4 && item.consumable==false &&
      !$bag.has?(:HM04) && GameData::Item.try_get(:HMSTRENGTH).nil? && !$bag.has?(:TM73) && !partner.hasMove?(:STRENGTH),
      "wrong native HM or duplicate initial stock")
    trace("ORIGINAL_HM04_STRENGTH_AND_NO_CLIFF_PRESTATE")
    $map_factory.setup(ids["CYLLAGE"])
    $game_player.moveto(24,7)
    scene,old=Scene_Map.new,$scene
    visits=walls=0
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && bag.equal?($bag) && party.equal?($player.party) && $player.badges==badges &&
          !$bag.has?(:TM73) && !flags.key?("r10_boulder_moved"),"continuity or unrelated state changed before #{op}")
        @op=op
        case op
        when "W"
          walk(scene,*row)
        when "T"
          transfer(scene,row)
          if visits.zero?
            check(at==[ids["R10"],16,25] && npc.route_open?,"wrong arrival at south Route 10")
            trace("R10_SOUTH_ARRIVAL_FROM_CYLLAGE_NORTH")
          end
          trace("ENTER "+MAPS.fetch(visits))
          visits+=1
        when "D"
          check(row==[ids["CYLLAGE"],17,1,5,8,ids["R10"],16,25,8] &&
            !npc.route_open? && bag.quantity(:HM04)==1,"wrong negative gate conditions")
          deny(scene,row,npc)
          check(!npc.route_open? && BlueRegions.local_achievements(state,"KALOS")==["BUG"],
            "holding Strength alone unlocked the road")
          trace("NATIVE_NORTH_GATE_REFUSES_HM04_WITHOUT_CLIFF")
          # 46679343115 proved the native Grant win and one regional CLIFF.
          check(BlueRegions.award(state,"KALOS","CLIFF") && npc.route_open?,
            "reproducing prior native CLIFF did not open original gate")
          trace("ONLY_PREVIOUSLY_PROVEN_GRANT_CLIFF_SEEDED_NO_REMATCH")
        when "B"
          want=[[ids["CYLLAGE"],30,8,6,809],[ids["R10"],17,3,8,809]].fetch(walls)
          check(row==want,"incorrect later wall")
          wall(scene,row)
          trace(walls.zero? ? "NORTHEAST_CAVE_STILL_SEALED" : "R10_FUTURE_GEOSENGE_FRONTIER_SEALED")
          walls+=1
        else
          messages=npc.qa_messages.length
          native_action(scene,row)
          check(at==row[0,3] && bag.equal?($bag),"authorized action unexpectedly moved player or changed Bag")
          case op
          when "H"
            check(npc.qa_rewards==[[:HM04,1,1,true]] && bag.quantity(:HM04)==1 &&
              flags["cyllage_strength_hm"]=="HM04" && !npc.route_open? && npc.qa_messages.length>messages,
              "native HM grant did not write the exact original receipt")
            trace("CYLLAGE_NATIVE_STRENGTH_HM_GRANTED_ONCE")
          when "S"
            check(npc.qa_messages.length==messages+1 && npc.route_open?,"native Menhir sign did not respond")
            trace("R10_MENHIR_SIGN_NATIVE")
          when "P"
            boulder=$game_map.events[1001]
            check(npc.qa_messages.length==messages+1 && boulder &&
              [boulder.x,boulder.y,boulder.name,boulder.character_name]==
                [24,12,"KALOS_R10_STRENGTH_BOULDER","Object boulder"] && !$PokemonMap.strengthUsed &&
              !partner.hasMove?(:STRENGTH) && !$game_player.passable?(24,13,8) && !flags.key?("r10_boulder_moved"),
              "authored boulder unexpectedly moved or was passable without a learner")
            trace("NATIVE_R10_BOULDER_DENIED_NO_STRENGTH_LEARNER")
          when "R"
            check(npc.qa_rewards==[[:HM04,1,1,true]] && bag.quantity(:HM04)==1 &&
              npc.qa_messages.length==messages+1,"the exact native guide duplicated the item")
            trace("CYLLAGE_GUIDE_REPEAT_NO_HM_DUPLICATE")
          end
        end
      end
    ensure
      @op=nil
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(visits==2 && walls==2 && at==[ids["CYLLAGE"],24,7] && party==[partner] &&
      BlueRegions.local_achievements(state,"KALOS")==["BUG","CLIFF"] &&
      $player.badges==badges && bag.quantity(:HM04)==1 && !bag.has?(:TM73) &&
      flags.keys.sort==(PREVIOUS+WINS+["cyllage_strength_hm"]).sort,
      "wrong native return, duplicated HM or unrelated unlock")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.deny(scene,row,npc)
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
    check(e.starting,"failed to step onto the authored north gateal gate")
    due=System.uptime+8
    loop do
      frame(scene)
      check(at[0]==map,"north gate unlocked without CLIFF")
      break if npc.qa_messages.length==messages+1 && !e.starting &&
        !$game_system.map_interpreter.running? && !$game_player.moving?
      check(System.uptime<due,"north gate refusal did not finish")
    end
    unless at==[map,x,y]
      dx,dy=DIR.fetch(d)
      check(at==[map,x+dx,y+dy],"gate refusal moved past trigger")
      walk(scene,map,x+dx,y+dy,{2=>8,4=>6,6=>4,8=>2}.fetch(d))
    end
  end

  def self.wall(scene,row)
    map,x,y,d,expected=row
    dx,dy=DIR.fetch(d)
    next_pos=[x+dx,y+dy]
    tile=$game_map.data[*next_pos,0]
    check(tile==expected && ($game_map.passages[tile]&15)==15 && !$game_player.passable?(x,y,d) &&
      !$game_player.can_move_in_direction?(d) &&
      $game_map.events.values.none? { |e| [e.x,e.y]==next_pos },"authored future frontier unexpectedly passable")
    $game_player.move_generic(d,true)
    due=System.uptime+3
    loop do
      check(at==[map,x,y] && !$game_player.jumping?,"sealed wall moved actual player")
      break unless $game_player.moving?
      frame(scene)
      check(System.uptime<due,"wall bump animation stalled")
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
  def self.native_action(scene,row)
    e=event(row,0)
    $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"native NPC action did not start")
    due=System.uptime+8
    loop do
      frame(scene)
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"NPC action did not return")
    end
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
