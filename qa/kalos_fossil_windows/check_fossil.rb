# Single hosted Game.exe run; no alternate bag, item seeding, save, or shortcuts.
module KalosFossilRoundtripWindowsProof
  MARKER="KALOS_WINDOWS_STOCK_FOSSIL_OK:SAME_BAG_JAW_CAVE_TO_LAB_TYRUNT20_ONCE"
  COUNTS={"W"=>153,"T"=>5,"R"=>1,"X"=>1,"D"=>1,"L"=>1,"S"=>1}.freeze
  ARITY={"W"=>4,"T"=>9,"R"=>5,"X"=>5,"D"=>5,"L"=>5,"S"=>5}.freeze
  MAPS=%w[CINTILANTE_GALERIA R09 AMBRETTE LAB_FOSSEIS AMBRETTE].freeze
  ACTIONS=%w[R X D L S].freeze
  WINS=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  EARLIER=%w[sycamore_won sycamore_partner r07_snorlax_result].freeze

  def self.check(ok,msg); raise "Kalos fossil roundtrip QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.fossils; %i[JAWFOSSIL SAILFOSSIL].map { |id| @bag.quantity(id) }; end
  def self.op; @op; end

  def self.native_checkpoint
    g=$PokemonGlobal
    [g.pokecenterMapId,g.pokecenterX,g.pokecenterY,g.pokecenterDirection]
  end

  def self.witness
    scientist=BlueKalosGlittering
    lab=BlueKalosAmbrette
    [scientist,lab].each do |npc|
      npc.singleton_class.attr_accessor :qa_messages,:qa_choices,:qa_prompts,:qa_calls
      npc.qa_messages=[]
      npc.qa_choices=[]
      npc.qa_prompts=[]
      npc.qa_calls=[]
      def npc.pbMessage(text,options=nil,*)
        qa_messages<<text
        return nil unless options
        qa_choices<<options
        0
      end
      def npc.pbConfirmMessage(text,*)
        qa_prompts<<text
        %w[R L].include?(KalosFossilRoundtripWindowsProof.op)
      end
    end
    native_receive=scientist.method(:pbReceiveItem)
    native_restore=lab.method(:pbAddToPartySilent)
    check(native_receive.owner==Object && native_restore.owner==Object,"original Bag/party APIs not found")
    scientist.define_singleton_method(:pbReceiveItem) do |item,quantity=1|
      qa=KalosFossilRoundtripWindowsProof
      qa.check(qa.op=="R" && item==:JAWFOSSIL && quantity==1 && qa_calls.empty? && qa.fossils==[0,0],
        "unexpected native fossil delivery")
      before=qa_messages.length
      result=native_receive.call(item,quantity)
      qa_calls<<[item,quantity,qa.fossils,result,qa_messages.length-before]
      result
    end
    lab.define_singleton_method(:pbAddToPartySilent) do |mon|
      qa=KalosFossilRoundtripWindowsProof
      qa.check(qa.op=="L" && qa_calls.empty? && qa.fossils==[0,0] && mon.species==:TYRUNT && mon.level==20,
        "native laboratory party API called without consuming the transported fossil")
      before=$player.party.length
      result=native_restore.call(mon)
      qa_calls<<[mon,before,$player.party.length]
      result
    end
  end

  def self.run
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_FOSSIL_RESULT"))
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosGlittering) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/fossil-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==6 && ids.keys.sort==%w[AMBRETTE CENTRO CINTILANTE_ESCAVACAO CINTILANTE_GALERIA LAB_FOSSEIS R09] &&
      ids.values.uniq.length==6,"wrong isolated Windows-only footprint")
    rows=File.readlines("Data/fossil-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"wrong native route instruction")
      [op,row.map { |s| Integer(s,10) }]
    end
    events=rows.select { |op,_| ACTIONS.include?(op) }
    check(ARITY.keys.all? { |k| rows.count { |op,_| op==k }==COUNTS.fetch(k) } &&
      rows.select { |op,_| op=="T" }.map { |_,r| r[5] }==MAPS.map { |k| ids.fetch(k) } &&
      events.map(&:first)==ACTIONS &&
      events.map { |_,r| [r[0],r[3]] }==[[ids["CINTILANTE_ESCAVACAO"],803]]*2+[[ids["LAB_FOSSEIS"],701]]*3,
      "wrong actual portals or encounters")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb
       KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb].each do |filename|
      load File.join(game,"Data",filename)
    end
    witness
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass native passability")
    $game_system.encounter_disabled=true
    # Regions.rb supplies its real state model; no menu/install hook is called.
    check($PokemonGlobal.respond_to?(:blue_regions) && $PokemonGlobal.blue_regions.nil?,
      "fresh native regional metadata is missing or already initialized")
    $PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    @bag=$bag
    @player=$player
    @party=$player.party
    @party.clear
    lead=Pokemon.new(:BULBASAUR,10)
    @party<<lead
    check(%i[JAWFOSSIL SAILFOSSIL].all? { |id| GameData::Item.try_get(id) } && GameData::Species.try_get(:TYRUNT) &&
      fossils==[0,0] && flags.empty? && $PokemonGlobal.partner.nil? && !BlueKalosGlittering.ready?,
      "invalid native initial bag, flags or readiness")
    seed_story($PokemonGlobal.blue_regions,flags)
    check(fossils==[0,0],"seeding prior story changed the native bag")
    trace("FOSSIL_BAG_EMPTY_AFTER_PROVEN_EARLIER_STORY")
    $map_factory.setup(ids["CENTRO"])
    $game_player.moveto(7,5)
    pbSetPokemonCenter
    checkpoint=native_checkpoint
    check(checkpoint[0,3]==[ids["CENTRO"],7,5],"checkpoint prestate missing")
    home=[ids["CINTILANTE_ESCAVACAO"],10,19]
    $map_factory.setup(home[0])
    $game_player.moveto(*home[1,2])
    native=self
    scene,old=Scene_Map.new,$scene
    visits=0
    @expected=[0,0]
    tyrunt=nil
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && @bag.equal?($bag) && @player.equal?($player) && @party.equal?($player.party) &&
          fossils==@expected && native_checkpoint==checkpoint,"step changed coordinate/party/Bag or item continuity")
        @op=op
        case op
        when "W"
          native.walk(scene,*row)
        when "T"
          native.transfer(scene,row)
          trace("ENTER #{MAPS.fetch(visits)} BAG=#{fossils.inspect}")
          visits+=1
        else
          native.action(scene,row)
          tyrunt=verify_action(op,flags,lead,tyrunt)
        end
        check(@bag.equal?($bag) && fossils==@expected,"owned Bag or fossil count changed outside source reward/restore")
      end
    ensure
      @op=nil
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(visits==5 && at==[ids["AMBRETTE"],18,8] && tyrunt && @party==[lead,tyrunt] && fossils==[0,0] &&
      native_checkpoint==checkpoint && !BlueKalosGlittering.ready? && $PokemonGlobal.partner.nil? &&
      flags.keys.sort==(WINS+EARLIER+["glittering_fossil"]).sort &&
      BlueRegions.local_achievements($PokemonGlobal.blue_regions,"KALOS")==["BUG"],
      "return, receipt, party or unrelated story state wrong")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.seed_story(state,flags)
    # Only evidence already obtained on hosted native profiles. No bag item,
    # victory action, partner, installer or readiness receipt is fabricated.
    check(BlueKalosOpening.regional_state.equal?(state),"Kalos regional metadata is not the authoritative state")
    check(!BlueKalosPostViola.r04_open? && BlueKalosCamphrier.flags.nil? &&
      !BlueKalosRouteSeven.bridge_open? && BlueKalosGlittering.flags.nil?,
      "progress appeared before seeding previously observed prerequisites")
    check(BlueRegions.award(state,"KALOS","BUG"),"real regional registry rejected prior BUG")
    check(BlueKalosPostViola.r04_open?,"BUG did not open the actual R04 predicate")
    check(BlueKalosCamphrier.flags.equal?(flags) && !BlueKalosCamphrier.r05_open?,
      "Camphrier prior-state chain is invalid or already unlocked")
    trace("PRIOR_NATIVE_VIOLA_BUG_SEEDED_R04_OPEN")
    flags["sycamore_won"]=true
    flags["sycamore_partner"]="BULBASAUR"
    check(BlueKalosCamphrier.r05_open?,"proved Sycamore win + Bulbasaur did not open R05")
    check(BlueKalosRouteSeven.flags.equal?(flags) && !BlueKalosRouteSeven.bridge_open?,
      "Route 7 prior-state chain is invalid or already unlocked")
    trace("PRIOR_NATIVE_SYCAMORE_AND_GIFT_SEEDED_R05_OPEN")
    flags["r07_snorlax_result"]="defeated"
    check(BlueKalosRouteSeven.bridge_open?,"proved prior Route 7 encounter outcome did not open its bridge")
    check(BlueKalosConnecting.flags.equal?(flags),"Connecting bypassed or did not accept the actual bridge predicate")
    check(BlueKalosAmbrette.flags.equal?(flags),"Ambrette did not share the actual Connecting state")
    check(BlueKalosGlittering.flags.equal?(flags),"Glittering did not share the actual Ambrette state")
    check(!BlueKalosGlittering.deep_open?,"excavation opened before the proved first Flare win")
    trace("PRIOR_NATIVE_R07_OUTCOME_SEEDED_ACTUAL_BRIDGE_AND_SHARED_FLAGS")
    WINS.each { |key| flags[key]=true }
    check(BlueKalosGlittering.deep_open?,"proved first Flare win did not open the excavation predicate")
    check(!BlueKalosGlittering.ready? && !BlueKalosConnecting.ready?,"unrelated readiness appeared")
    trace("THREE_PRIOR_NATIVE_FLARE_WINS_SEEDED_GAME_GATES_CONSISTENT")
  end

  def self.verify_action(op,flags,lead,tyrunt)
    scientist=BlueKalosGlittering
    lab=BlueKalosAmbrette
    case op
    when "R","X"
      @expected=[1,0]
      check(scientist.qa_calls==[[:JAWFOSSIL,1,[1,0],true,2]] && scientist.qa_choices.length==1 &&
        scientist.qa_choices.first.length==3 && scientist.qa_prompts.length==1 && flags["glittering_fossil"]=="JAWFOSSIL" &&
        fossils==@expected && @party==[lead],"native cave reward missing or duplicated")
      trace(op=="R" ? "CAVE_NATIVE_SINGLE_JAW_IN_ORIGINAL_EMPTY_BAG" : "CAVE_REWARD_DOES_NOT_DUPLICATE")
    when "D"
      check(fossils==[1,0] && @party==[lead] && lab.qa_choices.length==1 && lab.qa_choices.first.length==2 &&
        lab.qa_prompts.length==1 && lab.qa_calls.empty?,"declining laboratory restoration consumed or delivered prematurely")
      trace("LAB_DECLINED_PRESERVES_TRANSPORTED_JAW")
    when "L","S"
      @expected=[0,0]
      tyrunt=@party.last
      check(tyrunt && @party==[lead,tyrunt] && tyrunt.species==:TYRUNT && tyrunt.level==20 &&
        lab.qa_calls.length==1 && lab.qa_calls.first[0].equal?(tyrunt) && lab.qa_calls.first[1,2]==[1,2] &&
        lab.qa_choices.length==2 && lab.qa_prompts.length==2 && scientist.qa_calls.length==1,
        "true source party restoration missing or duplicated")
      trace(op=="L" ? "LAB_RESTORED_TRANSPORTED_JAW_NATIVE_TYRUNT_LEVEL20" : "LAB_NO_DUPLICATE_WITHOUT_FOSSIL")
    end
    tyrunt
  end
  # Native scene inputs: no movie, direct teleports, or fabricated outcomes.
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
  def self.action(scene,row)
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
