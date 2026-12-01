# Genuine geography, native guard, and services on stock Windows only.
module KalosCyllageWindowsProof
  MARKER="KALOS_WINDOWS_CYLLAGE_NATIVE_OK:AQUARIUM_R08_SOUTH_GATE_CENTER_GYM_RETURN"
  COUNTS={"W"=>275,"T"=>10,"D"=>1,"B"=>2,"P"=>1,"S"=>1,"G"=>1,"N"=>1,"H"=>1,"K"=>1}.freeze
  ARITY={"W"=>4,"T"=>9,"D"=>9,"B"=>5,"P"=>5,"S"=>5,"G"=>5,"N"=>5,"H"=>5,"K"=>5}.freeze
  MAPS=%w[AQUARIO_AMBRETTE R08_BAIXA CYLLAGE CENTRO_CYLLAGE CYLLAGE GINASIO_CYLLAGE
          CYLLAGE R08_BAIXA AQUARIO_AMBRETTE AMBRETTE].freeze
  WINS=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  PREVIOUS=%w[sycamore_won sycamore_partner r07_snorlax_result].freeze
  ACTIONS=%w[P S G N H K].freeze

  def self.check(ok,msg); raise "Kalos Cyllage Windows QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.checkpoint
    g=$PokemonGlobal
    [g.pokecenterMapId,g.pokecenterX,g.pokecenterY,g.pokecenterDirection]
  end
  def self.op; @op; end

  module NoBattle
    def start_core(*)
      raise "A battle was started in a coast/entrance-only native proof"
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_CYLLAGE_RESULT"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosGlittering) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/cyllage-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==7 && ids.keys.sort==%w[AMBRETTE AQUARIO_AMBRETTE CENTRO CENTRO_CYLLAGE CYLLAGE GINASIO_CYLLAGE R08_BAIXA] &&
      ids.values.uniq.length==7,"wrong isolated Windows-only footprint")
    rows=File.readlines("Data/cyllage-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"wrong native route instruction")
      [op,row.map { |s| Integer(s,10) }]
    end
    acts=rows.select { |op,_| ACTIONS.include?(op) }
    check(ARITY.keys.all? { |key| rows.count { |op,_| op==key }==COUNTS.fetch(key) } &&
      rows.select { |op,_| op=="T" }.map { |_,r| r[5] }==MAPS.map { |area| ids.fetch(area) } &&
      acts.map(&:first)==ACTIONS &&
      acts.map { |_,r| [r[0],r[3]] }==[[ids["R08_BAIXA"],701]]*2+[[ids["CYLLAGE"],901]]+
        [[ids["CENTRO_CYLLAGE"],901]]*2+[[ids["GINASIO_CYLLAGE"],905]],
      "wrong authored coast, city, or dialogue itinerary")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb
       KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb].each do |filename|
      load File.join(game,"Data",filename)
    end
    npc=BlueKalosCyllage
    npc.singleton_class.attr_accessor :qa_messages,:qa_prompts
    npc.qa_messages=[]
    npc.qa_prompts=[]
    def npc.pbMessage(text,options=nil,*)
      raise "Unexpected Cyllage trade/battle UI" if options
      qa_messages<<text
      nil
    end
    def npc.pbConfirmMessage(text,*)
      qa_prompts<<text
      KalosCyllageWindowsProof.op=="H"
    end
    def npc.pbReceiveItem(*)
      raise "Unexpected item delivery in a terrain-only native proof"
    end
    TrainerBattle.singleton_class.prepend(NoBattle)
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass native passability")
    $game_system.encounter_disabled=true
    check($PokemonGlobal.respond_to?(:blue_regions) && $PokemonGlobal.blue_regions.nil?,"wrong fresh native game")
    state=BlueRegions.new_state("KALOS")
    $PokemonGlobal.blue_regions=state
    flags=BlueKalosOpening.flags
    check(!npc.coast_open? && !npc.battle_ready? && !BlueKalosGlittering.ready? && flags.empty?,
      "fresh coast, flags, or Grant unexpectedly active")
    check(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,"prior native BUG could not open R04")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR")
    check(BlueKalosCamphrier.r05_open?,"prior native Sycamore gift could not open R05")
    flags["r07_snorlax_result"]="defeated"
    check(BlueKalosRouteSeven.bridge_open? && npc.flags.equal?(flags),"actual authored bridge/state chain did not open")
    WINS.each { |key| flags[key]=true }
    check(BlueKalosGlittering.deep_open? && !npc.coast_open? && !flags.key?("glittering_fossil"),
      "Flare wins must not substitute for the fossil receipt")
    trace("PREVIOUSLY_PROVEN_FIGHT_GATES_READY_BUT_NO_FOSSIL_RECEIPT")
    bag=$bag
    player=$player
    party=player.party
    party.clear
    partner=Pokemon.new(:BULBASAUR,10)
    party<<partner
    partner.hp=1
    check(!bag.has?(:JAWFOSSIL) && !bag.has?(:SAILFOSSIL),"no native fossil item should be funded")
    $map_factory.setup(ids["CENTRO"])
    $game_player.moveto(7,5)
    pbSetPokemonCenter
    before=checkpoint
    check(before[0,3]==[ids["CENTRO"],7,5],"unrelated prior Santalune checkpoint did not initialize")
    $map_factory.setup(ids["AMBRETTE"])
    $game_player.moveto(18,8)
    scene,old=Scene_Map.new,$scene
    visits=walls=0
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && bag.equal?($bag) && player.equal?($player) && party.equal?(player.party) &&
          !bag.has?(:JAWFOSSIL) && !bag.has?(:SAILFOSSIL) && checkpoint==before,
          "continuity, stock checkpoint or Bag changed before #{op}")
        @op=op
        case op
        when "W" then walk(scene,*row)
        when "T"
          transfer(scene,row)
          if visits==2
            check(at==[ids["CYLLAGE"],16,25] && npc.coast_open?,"did not arrive via southern Cyllage gate")
            trace("CYLLAGE_SOUTH_ARRIVAL_FROM_R08_NORTH")
          end
          trace("ENTER "+MAPS.fetch(visits))
          visits+=1
        when "D"
          check(row==[ids["R08_BAIXA"],10,1,2,8,ids["CYLLAGE"],16,25,8] && !npc.coast_open?,"wrong before-fossil gate")
          deny(scene,row,npc)
          check(!npc.coast_open? && !flags.key?("glittering_fossil"),"failed gate granted progression")
          trace("COAST_NATIVE_GATE_REFUSES_WITHOUT_FOSSIL_RECEIPT")
          # 46669698661 actually awarded Jaw Fossil and then consumed it
          # at the lab. Only its saved story receipt is seeded here.
          flags["glittering_fossil"]="JAWFOSSIL"
          check(npc.coast_open? && !bag.has?(:JAWFOSSIL),"source incorrectly requires holding the restored fossil")
          trace("ONLY_PREVIOUSLY_PROVEN_FOSSIL_RECEIPT_SEEDED_EMPTY_BAG")
        when "B"
          wanted=[[ids["CYLLAGE"],17,1,8,809],[ids["CYLLAGE"],30,8,6,809]].fetch(walls)
          check(row==wanted,"wrong authored wall approach")
          wall(scene,row)
          trace(walls.zero? ? "R10_NORTH_WALL_SEALED" : "NORTHEAST_CAVE_APPROACH_SEALED")
          walls+=1
        else
          messages=npc.qa_messages.length
          confirms=npc.qa_prompts.length
          native_action(scene,row)
          check(at==row[0,3] && checkpoint==before,"NPC changed map or Santalune checkpoint")
          case op
          when "P","S"
            check(npc.qa_messages.length==messages+2 && npc.qa_prompts.length==confirms && !flags.key?(npc::DOWSING_RECEIPT),
              "wrong native coastal dialogue or unapproved field gift")
            trace(op=="P" ? "NATIVE_COAST_CONTACT_PRE_RECEIPT" : "NATIVE_COAST_CONTACT_POST_RECEIPT")
          when "G"
            check(npc.qa_messages.length==messages+1,"native town guide didn't respond")
            trace("NATIVE_CYLLAGE_TOWN_GUIDE")
          when "N"
            check(partner.hp==1 && npc.qa_prompts.length==confirms+1 && npc.qa_messages.length==messages,
              "declining treatment healed or failed to prompt")
            trace("CYLLAGE_NURSE_DECLINE_HP1")
          when "H"
            check(partner.hp==partner.totalhp && npc.qa_prompts.length==confirms+1 && npc.qa_messages.length==messages+1,
              "actual native nurse didn't heal")
            trace("CYLLAGE_NURSE_HEALS_WITHOUT_CHECKPOINT_REPLACEMENT")
          when "K"
            check(npc.qa_messages.length==messages+1 && !npc.battle_ready? && !flags.key?("cyllage_grant_won") &&
              !BlueRegions.local_achievements(state,"KALOS").include?("CLIFF"),
              "Grant battle or badge triggered without a proven fight")
            trace("REACHED_NATIVE_GRANT_EVENT_NO_BATTLE_OR_BADGE")
          end
        end
      end
    ensure
      @op=nil
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(visits==10 && walls==2 && at==[ids["AMBRETTE"],9,8] && checkpoint==before &&
      party==[partner] && partner.hp==partner.totalhp && !npc.battle_ready? && !BlueKalosGlittering.ready? &&
      flags.keys.sort==(PREVIOUS+WINS+["glittering_fossil"]).sort &&
      BlueRegions.local_achievements(state,"KALOS")==["BUG"] && !bag.has?(:JAWFOSSIL) && !bag.has?(:SAILFOSSIL),
      "wrong native return or unrelated progression")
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
    check(e.starting,"failed to step onto the authored coastal gate")
    due=System.uptime+8
    loop do
      frame(scene)
      check(at[0]==map,"coast unlocked without fossil receipt")
      break if npc.qa_messages.length==messages+1 && !e.starting &&
        !$game_system.map_interpreter.running? && !$game_player.moving?
      check(System.uptime<due,"coast refusal did not finish")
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
