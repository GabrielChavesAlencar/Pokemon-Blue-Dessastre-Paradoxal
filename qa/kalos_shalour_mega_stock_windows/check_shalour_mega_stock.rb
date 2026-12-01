# Original terrace callback on exact stock: negative proof and eligibility comparator only.
module KalosShalourMegaStockWindowsProof
  MARKER="KALOS_WINDOWS_SHALOUR_MEGA_STOCK_NATIVE_OK:LUCARIONITE_REJECTED_MEGAITE_FORM_ELIGIBLE_NO_RING_OR_TRIAL"
  COUNTS={"W"=>18,"N"=>1,"F"=>1,"R"=>1}.freeze
  ARITY={"W"=>4,"N"=>5,"F"=>5,"R"=>5}.freeze
  WINS=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  PRIOR=%w[sycamore_won sycamore_partner r07_snorlax_result glittering_fossil].freeze

  def self.check(ok,msg); raise "Kalos Shalour Tower Stock Mega Windows QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.mode; @mode; end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_SHALOUR_MEGA_STOCK_RESULT"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosTowerMega) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/shalour-mega-stock-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==1 && ids.keys==%w[TORRE_MESTRA_TERRACO],
      "not exactly one authored terrace map")
    terrace=ids.fetch("TORRE_MESTRA_TERRACO")
    rows=File.readlines("Data/shalour-mega-stock-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"malformed native itinerary")
      [op,row.map { |s| Integer(s,10) }]
    end
    e=[terrace,12,6,1801,8]
    check(rows.reject { |op,_| op=="W" }==[["N",e],["F",e],["R",e]] &&
      COUNTS.all? { |op,n| rows.count { |k,_| k==op }==n },"wrong original terrace approach")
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
    check(source.flags.equal?(flags) && !flags.key?(rival) && !flags.key?(winner) &&
      !source.ready? && !source.stairs_open? && !source.tutorial_complete?,
      "prior cave route altered Tower upper state")
    flags[rival]=true # Prior native Council result (46711291760).
    gym::TRAINERS.values.each { |row| flags[row[2]]=true } # Prior native rink results (46717507160).
    flags[winner]=true # Prior native Korrina Gym result (46720684993).
    check(BlueRegions.award(state,"KALOS","RUMBLE") && gym.arena_open? &&
      source.stairs_open? && !source.ready? && !source.tutorial_complete? &&
      BlueRegions.local_achievements(state,"KALOS")==["BUG","CLIFF","RUMBLE"],
      "previous real prereqs didn't restore only true terrace access")
    trace("MEGA_STOCK_ONLY_PRIOR_PROVEN_RUMBLE_RIVAL_AND_GYM")
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_tower_mega.txt"),
        "exact native successor roster file missing")
      Compiler.send("compile_#{kind}",*paths)
    end
    successor=GameData::Trainer.get(:BLUE_KALOS_TOWER_SUCCESSOR,"Korrina",0)
    exact=successor.pokemon.map { |m| m.values_at(:species,:level,:gender,:ability,:item,:moves) }
    check(successor.items==[:MEGARING] &&
      exact==[[:LUCARIO,32,0,:STEADFAST,:LUCARIONITE,%i[SWORDSDANCE POWERUPPUNCH METALSOUND BONERUSH]]] &&
      !GameData::Trainer.exists?(:BLUE_KALOS_SHALOUR_LEADER,"Korrina",0),
      "wrong successor roster or mixed Gym leader source #{exact.inspect}")
    items=%i[MEGARING LUCARIONITE MEGAITE MEGAITEZ].map { |id| GameData::Item.get(id) }
    check(items[0].has_flag?("MegaRing") && items.drop(1).all? { |i| i.has_flag?("MegaStone") },
      "stock item registry doesn't match the pinned baseline")
    form1=GameData::Species.get_species_form(:LUCARIO,1)
    form2=GameData::Species.get_species_form(:LUCARIO,2)
    check(form1.mega_stone==:MEGAITE && form2.mega_stone==:MEGAITEZ,
      "stock native Lucario Mega pairing changed")
    p1=Pokemon.new(:LUCARIO,32,$player,false)
    p1.item=:LUCARIONITE
    p2=Pokemon.new(:LUCARIO,32,$player,false)
    p2.item=:MEGAITE
    check(p1.item_id==:LUCARIONITE && p1.getMegaForm==0 && !p1.hasMegaForm? &&
      p2.item_id==:MEGAITE && p2.getMegaForm==1 && p2.hasMegaForm? &&
      p1.form==0 && p2.form==0 && !p1.mega? && !p2.mega? &&
      $player.party.none? { |p| p.equal?(p1) || p.equal?(p2) },
      "stock eligibility comparator doesn't prove the expected exact blocker")
    trace("MEGA_STOCK_NATIVE_ELIGIBILITY_LUCARIONITE_0_MEGAITE_1_NO_EVOLUTION")
    check(!$bag.has?(:MEGARING) && !$bag.has?(:LUCARIONITE) && !$bag.has?(:MEGAITE) &&
      $stats.respond_to?(:mega_evolution_count),"unexpected starting ring/stone or missing stock stats")
    badge_bits=$player.badges.dup
    mega_count=$stats.mega_evolution_count
    initial_bag=Marshal.dump($bag)
    achievements=Marshal.dump(state["achievements"])
    snapshot_flags=Marshal.dump(flags)
    party=$player.party
    party<<Pokemon.new(:PIKACHU,10)
    snapshot=Marshal.dump(party)
    original=source.method(:loan)
    loans=[]
    source.define_singleton_method(:loan) do |trainer|
      KalosShalourMegaStockWindowsProof.check(trainer.equal?($player),"unexpected stock loan owner")
      candidate=original.call(trainer)
      loans<<candidate
      KalosShalourMegaStockWindowsProof.check(candidate.nil?,"canonical loan no longer blocked in exact stock")
      candidate
    end
    %i[give_ring trial offer_lucario pbReceiveItem pbConfirmMessage pbAddToPartySilent].each do |method|
      source.define_singleton_method(method) do |*|
        raise "canonical stock callback unexpectedly reached #{method}"
      end
    end
    marker=source::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"detached readiness preseeded")
    $map_factory.setup(terrace)
    $game_player.moveto(12,15)
    scene,old=Scene_Map.new,$scene
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3] && $player.badges==badge_bits && $stats.mega_evolution_count==mega_count &&
          source.stairs_open? && !source.tutorial_complete? && Marshal.dump(flags)==snapshot_flags &&
          $player.party.equal?(party) && Marshal.dump(party)==snapshot && Marshal.dump($bag)==initial_bag &&
          $PokemonGlobal.partner.nil? && $game_temp.battle_rules.empty?,
          "canonical stock event changed bag, party, flags, or Mega state")
        @mode=op
        case op
        when "W"
          walk(scene,*row)
        when "N"
          check(!source.ready?,"native test starts unready")
          native_action(scene,row)
          check(loans.empty? && source.qa_messages.empty?,"unready original callback attempted progress")
          File.open(marker,"wx") { |file| file.write(source::READY_VALUE) }
          check(source.ready? && source.stairs_open?,"eligibility alone did not load exact stock trainer")
        when "F","R"
          check(source.ready?,"fail-closed stock callback must run with authored readiness")
          native_action(scene,row)
          number=op=="F" ? 1 : 2
          check(loans==[nil]*number && source.qa_messages.empty? &&
            Marshal.dump(flags)==snapshot_flags && Marshal.dump($bag)==initial_bag &&
            Marshal.dump(party)==snapshot && $stats.mega_evolution_count==mega_count,
            "stock rejected callback unexpectedly changed state")
          trace(op=="F" ? "MEGA_STOCK_ORIGINAL_TERRACE_CALLBACK_LOAN_NIL_NO_RING_NO_BATTLE" :
                          "MEGA_STOCK_REPEAT_NO_BAG_PARTY_OR_TRIAL_CHANGE")
        end
      end
    ensure
      @mode=nil
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(at==[terrace,12,15] && loans==[nil,nil] && !source.ready? && source.stairs_open? &&
      !source.tutorial_complete? && $stats.mega_evolution_count==mega_count &&
      Marshal.dump($bag)==initial_bag && Marshal.dump($player.party)==snapshot && Marshal.dump(flags)==snapshot_flags &&
      Marshal.dump(state["achievements"])==achievements,"wrong native return or unproven Mega award")
    File.write(File.join(root,"native-proof.txt"),MARKER)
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
    check(e.name=="KALOS_MEGA_KORRINA","wrong original terrace successor event")
    $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"original successor event did not start")
    due=System.uptime+8
    loop do
      frame(scene)
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"original successor action did not settle")
    end
    check(at==row[0,3],"original successor unexpectedly moved player")
  end
end
