# Authored Ambrette and the two dry elevations of Route 8, in hosted QA only.
module KalosAmbretteWindowsProof
  MARKER="KALOS_AMBRETTE_NATIVE_OK:UPPER_TOWN_LAB_AQUARIUM_COAST_ROUNDTRIP_FOSSIL_FRONTIERS"
  COUNTS={"W"=>176,"T"=>8,"A"=>8,"B"=>2}.freeze
  ARITY={"W"=>4,"T"=>9,"A"=>5,"B"=>5}.freeze
  MAPS=%w[AMBRETTE LAB_FOSSEIS AMBRETTE AQUARIO_AMBRETTE R08_BAIXA AQUARIO_AMBRETTE AMBRETTE R08_ALTA].freeze
  PEOPLE=%w[AMBRETTE LAB_FOSSEIS LAB_FOSSEIS LAB_FOSSEIS LAB_FOSSEIS LAB_FOSSEIS AQUARIO_AMBRETTE R08_BAIXA].freeze

  def self.check(ok,msg); raise "Kalos Ambrette QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end

  def self.run
    root=File.realpath(ENV.fetch("KALOS_AMBRETTE_OVERLAY"))
    check(File.basename(root)=="kalos-ambrette-native-overlay" && !defined?(BlueKalosAmbrette),
      "new detached profile required")
    @trace=File.join(root,"stages.txt")
    trace("BOOT")
    manifest=BlueSinnohQA.parse_json(File.binread(File.join(root,"manifest.qa.json")))
    ids=manifest.fetch("ids")
    check(ids.length==28 && ids.values.uniq.length==28 && manifest["transfers"]==MAPS &&
       manifest["walk"]==COUNTS && manifest["start"]==[ids["R08_ALTA"],11,17] &&
       !ids.key?("R09") && !ids.key?("CYLLAGE"),"wrong authored Ambrette manifest")
    rows=File.readlines(File.join(root,"steps.txt"),chomp:true).map do |line|
      op,*r=line.split(",")
      check(r.length==ARITY[op],"malformed Ambrette itinerary")
      [op,r.map { |s| Integer(s,10) }]
    end
    check(ARITY.keys.all? { |key| rows.count { |op,_| op==key }==COUNTS[key] } &&
       rows.select { |op,_| op=="T" }.map { |_,r| r[5] }==MAPS.map { |key| ids.fetch(key) } &&
       rows.select { |op,_| op=="A" }.map { |_,r| [r[0],r[3]] }==
         PEOPLE.map { |area| [ids.fetch(area),701] },"wrong planned maps/actions")
    load File.join(root,"movement_qa.rb")
    %w[KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb].each do |p|
      load File.join(root,p)
    end
    BlueKalosAmbrette.singleton_class.attr_accessor :fixture_messages,:fixture_prompts,:fixture_confirm,:fixture_choice
    BlueKalosAmbrette.fixture_messages=[]
    BlueKalosAmbrette.fixture_prompts=[]
    def BlueKalosAmbrette.pbMessage(text,*args); fixture_messages<<text; args.empty? ? nil : fixture_choice; end
    def BlueKalosAmbrette.pbConfirmMessage(text,*); fixture_prompts<<text; fixture_confirm; end
    SaveData.initialize_bootup_values
    check(BlueRegionStart.request_initial("DECADES"),"neutral official base didn't start")
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass passability or games")
    $game_system.encounter_disabled=true
    state=BlueRegions.new_state("KALOS")
    $PokemonGlobal.blue_regions=state
    check(BlueRegions.award(state,"KALOS","BUG"),"previous BUG proof unavailable")
    flags=BlueKalosOpening.flags
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","shabboneau_briefed"=>true,
                 "palace_flute_loan"=>true,"r07_snorlax_result"=>"defeated")
    check(BlueKalosRouteSeven.bridge_open? && BlueKalosAmbrette.flags.equal?(flags) &&
        !BlueKalosConnecting.ready? && !defined?(BlueKalosGlittering),"wrong independent progression prestate")
    $player.party.clear
    $player.party<<Pokemon.new(:BULBASAUR,10)
    check([:OLDROD,:JAWFOSSIL,:SAILFOSSIL].all? { |id| GameData::Item.try_get(id) } &&
       GameData::Species.try_get(:TYRUNT) && !$bag.has?(:JAWFOSSIL) && !$bag.has?(:SAILFOSSIL),
       "exact native item or species missing; no new data injected")
    # Test the no-duplicate service, not how the rod was obtained.
    check($bag.has?(:OLDROD) || $bag.add(:OLDROD,1),"native pre-owned rod setup failed")
    rod_qty=$bag.quantity(:OLDROD)
    $map_factory.setup(ids["CENTRO"])
    $game_player.moveto(7,5)
    pbSetPokemonCenter
    checkpoint=BlueRegionalRespawn.checkpoint
    check(checkpoint[0,3]==[ids["CENTRO"],7,5],"checkpoint prestate missing")
    home=manifest["start"]
    $map_factory.setup(home[0])
    $game_player.moveto(*home[1,2])
    native=KalosConnectingWindowsProof
    scene,old=Scene_Map.new,$scene
    visits=attendance=walls=0
    begin
      $scene=scene
      scene.send(:createSpritesets)
      rows.each do |op,row|
        check(at==row[0,3],"coordinate continuity lost before #{op}")
        case op
        when "W" then native.walk(scene,*row)
        when "T"
          native.transfer(scene,row)
          trace("ENTER "+MAPS.fetch(visits))
          visits+=1
        when "A"
          before=BlueKalosAmbrette.fixture_messages.length
          BlueKalosAmbrette.fixture_choice=attendance==2 ? 1 : 0
          BlueKalosAmbrette.fixture_confirm=(attendance==4)
          native.action(scene,row)
          check(BlueRegionalRespawn.checkpoint==checkpoint && BlueKalosAmbrette.fixture_messages.length>before,
            "authored NPC failed or overwrote the independent checkpoint")
          case attendance
          when 0
            trace("AMBRETTE_GUIDE_NATIVE")
          when 1
            check($player.party.size==1 && !$bag.has?(:JAWFOSSIL) &&
                BlueKalosAmbrette.fixture_prompts.empty?,"lab proceeded to restoration without a fossil")
            # Supply one genuine base item only after the no-fossil check.
            check($bag.add(:JAWFOSSIL,1) && $bag.quantity(:JAWFOSSIL)==1,"one-fossil prestate failed")
            trace("LAB_REFUSES_NO_FOSSIL_THEN_SEEDS_NATIVE_JAW_ITEM")
          when 2
            check($player.party.size==1 && $bag.quantity(:JAWFOSSIL)==1 &&
                BlueKalosAmbrette.fixture_prompts.empty?,"lab cancellation consumed or produced an item")
            trace("LAB_CANCEL_KEEPS_FOSSIL")
          when 3
            check($player.party.size==1 && $bag.quantity(:JAWFOSSIL)==1 &&
                BlueKalosAmbrette.fixture_prompts.length==1,"lab confirmation declined but consumed")
            trace("LAB_DECLINE_KEEPS_FOSSIL")
          when 4
            check($player.party.size==2 && $player.party.last.species==:TYRUNT && $player.party.last.level==20 &&
                !$bag.has?(:JAWFOSSIL) && BlueKalosAmbrette.fixture_prompts.length==2 &&
                !flags.key?(BlueKalosAmbrette::REFUND),"lab native party restoration did not deliver Tyrunt")
            trace("LAB_ONE_NATIVE_JAW_RESTORED_TYRUNT_LEVEL20")
          when 5
            check($player.party.size==2 && !$bag.has?(:JAWFOSSIL) && BlueKalosAmbrette.fixture_prompts.length==2,
                "repeat restoral without a fossil duplicated party")
            trace("LAB_REPEAT_WITHOUT_FOSSIL_REFUSED")
          when 6
            check($bag.quantity(:OLDROD)==rod_qty && !flags.key?("ambrette_rod_received"),
                "native fisherman duplicated pre-owned rod")
            trace("AQUARIUM_PREOWNED_ROD_NOT_DUPLICATED")
          when 7
            trace("R08_COAST_SIGN_NATIVE")
          end
          attendance+=1
        when "B"
          expect=[[ids["AMBRETTE"],33,14,6,808],[ids["R08_BAIXA"],10,3,8,808]].fetch(walls)
          check(row==expect,"wrong authored frontier")
          wall(scene,native,row)
          trace(walls.zero? ? "R09_PHYSICAL_WALL_SEALED" : "CYLLAGE_PHYSICAL_WALL_SEALED")
          walls+=1
        end
      end
    ensure
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check([visits,attendance,walls]==[8,8,2] && at==home &&
       BlueRegionalRespawn.checkpoint==checkpoint && !flags.key?(BlueKalosAmbrette::STONE_RECEIPT) &&
       !File.exist?(BlueKalosConnecting::READY_FILE),"wrong return or activation of future content")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.wall(scene,native,row)
    map,x,y,d,expected_tile=row
    dx,dy=native::DIR.fetch(d)
    next_pos=[x+dx,y+dy]
    tile=$game_map.data[*next_pos,0]
    check(tile==expected_tile && ($game_map.passages[tile]&15)==15 && !$game_player.passable?(x,y,d) &&
         !$game_player.can_move_in_direction?(d) &&
         $game_map.events.values.none? { |e| [e.x,e.y]==next_pos },"future frontier gate changed")
    bumps=$stats.bump_count
    $game_player.move_generic(d,true)
    due=System.uptime+3
    loop do
      check(at==[map,x,y] && !$game_player.jumping?,"sealed frontier changed true coordinates")
      break unless $game_player.moving?
      native.frame(scene)
      check(System.uptime<due,"frontier animation didn't settle")
    end
    check($stats.bump_count==bumps+1,"frontier registered wrong collision count")
  end
end
