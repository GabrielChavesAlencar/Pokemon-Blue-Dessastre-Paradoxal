# Native authored regional map events and the first Flare battle, hosted fixture only.
module KalosGlitteringEntranceWindowsProof
  MARKER="KALOS_GLITTERING_ENTRANCE_NATIVE_OK:R09_FLARE_SINGLE_DEEP_GATE_FOSSIL_DENIED"
  COUNTS={"W"=>244,"T"=>6,"D"=>1,"A"=>3,"N"=>1,"F"=>1}.freeze
  ARITY={"W"=>4,"T"=>9,"D"=>9,"A"=>5,"N"=>5,"F"=>5}.freeze
  MAPS=%w[R09 CINTILANTE_GALERIA CINTILANTE_ESCAVACAO CINTILANTE_GALERIA R09 AMBRETTE].freeze
  SOURCE=[:BLUE_KALOS_GLITTERING_FLARE,"Recruta",1].freeze
  AUTHORED=[[:HOUNDOUR,18],[:ZUBAT,18]].freeze
  FAMILY=[[:HOUNDOUR,:HOUNDOOM],[:ZUBAT,:GOLBAT,:CROBAT]].freeze
  LOADED=[]
  BATTLES=[]

  def self.check(ok,msg); raise "Kalos Glittering entrance QA: #{msg}" unless ok; end
  def self.active?; @active==true; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end

  module SourceWitness
    def generate_foes(*args)
      teams,_items,party,_entries=result=super
      if KalosGlitteringEntranceWindowsProof.active?
        native=teams.map { |source| [source.trainer_type,source.name,source.version] }
        roster=party.map { |p| [p.species,p.level] }
        LOADED << [native,roster]
        KalosGlitteringEntranceWindowsProof.trace("FLARE_ENTRANCE_SOURCE #{LOADED.last.inspect}")
      end
      result
    end
  end

  module SceneSelection
    def create_battle_scene
      scene=super
      return scene unless KalosGlitteringEntranceWindowsProof.active?
      KalosGlitteringEntranceWindowsProof.check(scene.is_a?(Battle::Scene) &&
        %i[pbUpdateSubstituteSprite pbAnimateSubstitute pbForceEndSpeech].all? { |m| scene.respond_to?(m,true) },
        "actual native battle scene unavailable")
      scene.extend(NativeInputs)
    end
  end

  module NativeInputs
    def pbStartBattle(battle)
      super
      @foes=battle.pbParty(1).compact
      @used=0
      actual=@foes.map { |p| [p.species,p.level,p.hp] }
      KalosGlitteringEntranceWindowsProof.trace("FLARE_ENTRANCE_EFFECTIVE #{actual.inspect}")
      KalosGlitteringEntranceWindowsProof.check(battle.decision==0 && battle.singleBattle? &&
        @foes.length==2 && @foes.each_with_index.all? { |p,i| p.hp>0 && FAMILY.fetch(i).include?(p.species) },
        "wrong live native foes")
      KalosGlitteringEntranceWindowsProof.check(LOADED==[[[SOURCE],AUTHORED]],"wrong native trainer loader/roster")
    end
    def pbCommandMenu(*); 0; end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled native Flare battle choice"; end
    def pbFightMenu(idx,_mega=false)
      foe=@foes.find { |m| m.hp>0 }
      wanted=foe && FAMILY[0].include?(foe.species) ? :SURF : :THUNDERBOLT
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==wanted }
      KalosGlitteringEntranceWindowsProof.check(pick && (@used+=1)<=12 && yield(pick),"native fight command not accepted")
    end
    def pbEndBattle(result)
      BATTLES << [result,@battle.decision,@used,@foes.map(&:hp)]
      KalosGlitteringEntranceWindowsProof.trace("FLARE_ENTRANCE_END #{BATTLES.last.inspect}")
      super
    end
  end

  def self.run
    root=File.realpath(ENV.fetch("KALOS_GLITTERING_ENTRANCE_OVERLAY"))
    check(File.basename(root)=="kalos-glittering-entrance-native-overlay" && !defined?(BlueKalosGlittering),
      "new detached profile required")
    @trace=File.join(root,"stages.txt")
    trace("BOOT")
    manifest=BlueSinnohQA.parse_json(File.binread(File.join(root,"manifest.qa.json")))
    ids=manifest.fetch("ids")
    check(ids.length==31 && ids.values.uniq.length==31 && manifest["transfers"]==MAPS &&
       manifest["walk"]==COUNTS && manifest["start"]==[ids["AMBRETTE"],26,1] &&
       !ids.key?("CYLLAGE"),"wrong authored Glittering manifest")
    rows=File.readlines(File.join(root,"steps.txt"),chomp:true).map do |line|
      op,*r=line.split(",")
      check(r.length==ARITY[op],"malformed native itinerary")
      [op,r.map { |s| Integer(s,10) }]
    end
    check(ARITY.keys.all? { |key| rows.count { |op,_| op==key }==COUNTS[key] } &&
       rows.select { |op,_| op=="T" }.map { |_,r| r[5] }==MAPS.map { |key| ids.fetch(key) },"wrong planned transfers")
    load File.join(root,"movement_qa.rb")
    %w[KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb].each do |p|
      load File.join(root,p)
    end
    BlueKalosGlittering.singleton_class.attr_accessor :fixture_messages,:fixture_prompts
    BlueKalosGlittering.fixture_messages=[]
    BlueKalosGlittering.fixture_prompts=[]
    def BlueKalosGlittering.pbMessage(text,*); fixture_messages<<text; nil; end
    def BlueKalosGlittering.pbConfirmMessage(text,*); fixture_prompts<<text; true; end
    def BlueKalosGlittering.pbReceiveItem(*); raise "Unexpected fossil or other item grant in entrance-only stage"; end
    SaveData.initialize_bootup_values
    check(BlueRegionStart.request_initial("DECADES"),"neutral official base didn't start")
    Game.start_new
    check(!Input.press?(Input::CTRL),"cannot bypass passability or battle")
    $game_system.encounter_disabled=true
    state=BlueRegions.new_state("KALOS")
    $PokemonGlobal.blue_regions=state
    check(BlueRegions.award(state,"KALOS","BUG"),"previous BUG proof unavailable")
    flags=BlueKalosOpening.flags
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","shabboneau_briefed"=>true,
                 "palace_flute_loan"=>true,"r07_snorlax_result"=>"defeated")
    check(BlueKalosGlittering.flags.equal?(flags) && !BlueKalosGlittering.ready? &&
          !BlueKalosGlittering.deep_open? && flags.keys.none? { |key| key.start_with?("glittering_") },
          "earlier progress changed the new story scope")
    $player.party.clear
    lead=Pokemon.new(:DRAGONITE,100)
    lead.learn_move(:SURF)
    lead.learn_move(:THUNDERBOLT)
    $player.party<<lead
    lead.hp=1
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      check(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_glittering.txt"),"native PBS incomplete")
      Compiler.send("compile_#{kind}",*paths)
    end
    check(GameData::Trainer.get(*SOURCE).pokemon.map { |p| [p[:species],p[:level]] }==AUTHORED,
       "wrong authored Flare compiled PBS")
    TrainerBattle.singleton_class.prepend(SourceWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneSelection)
    $map_factory.setup(ids["CENTRO"])
    $game_player.moveto(7,5)
    pbSetPokemonCenter
    checkpoint=BlueRegionalRespawn.checkpoint
    check(checkpoint[0,3]==[ids["CENTRO"],7,5],"checkpoint prestate missing")
    home=manifest["start"]
    $map_factory.setup(home[0])
    $game_player.moveto(*home[1,2])
    native=KalosConnectingWindowsProof
    marker=BlueKalosGlittering::READY_FILE
    check(!File.exist?(marker) && !File.symlink?(marker),"unexpected preexisting local readiness")
    scene,old=Scene_Map.new,$scene
    visits=attendance=0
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
          if at[0]==ids["CINTILANTE_ESCAVACAO"]
            x,y=at[1,2]
            tile=$game_map.data[x,y,0]
            check(tile==610 && ($game_map.passages[tile]&15)==0 && BlueKalosGlittering.deep_open?,"wrong excavation floor or gate")
          end
          visits+=1
        when "A"
          before=BlueKalosGlittering.fixture_messages.length
          native.action(scene,row)
          check(BlueRegionalRespawn.checkpoint==checkpoint && BlueKalosGlittering.fixture_messages.length==before+1,
            "authored NPC failed or changed the separate checkpoint")
          case attendance
          when 0
            check(row[0]==ids["AMBRETTE"] && row[3]==701,"wrong town guide")
            trace("TOWN_GUIDE_NATIVE")
          when 1
            check(row[0]==ids["R09"] && row[3]==801 && lead.hp==lead.totalhp &&
              BlueKalosGlittering.fixture_prompts.length==1,"ranger did not heal")
            trace("R09_RANGER_HEALED_CHECKPOINT_UNCHANGED")
          when 2
            check(row[0]==ids["CINTILANTE_ESCAVACAO"] && row[3]==803 &&
               BlueKalosGlittering.fixture_prompts.length==1 && !flags.key?("glittering_fossil") &&
               !$bag.has?(:JAWFOSSIL) && !$bag.has?(:SAILFOSSIL),"fossil was offered without all three native wins")
            trace("FOSSIL_DENIED_WITH_ONLY_FIRST_WIN")
          end
          attendance+=1
        when "D"
          check(!BlueKalosGlittering.deep_open? && BATTLES.empty?,"new gate begins unlocked")
          denied(scene,native,row)
          trace("NATIVE_EXCAVATION_GATE_DENIED_BEFORE_FIRST_WIN")
        when "N"
          check(at[0]==ids["CINTILANTE_GALERIA"] && row[3]==801,"not the authored entrance Grunt")
          native.action(scene,row)
          check(!BlueKalosGlittering.ready? && BATTLES.empty? && LOADED.empty? &&
            !BlueKalosGlittering.deep_open?,"authored Grunt started without local readiness")
          trace("AUTHORED_TRAINER_DENIED_NO_LOCAL_READINESS")
        when "F"
          check(at[0]==ids["CINTILANTE_GALERIA"] && row[3]==801 && !BlueKalosGlittering.deep_open?,
            "invalid first battle prestate")
          # The detached map/PBS fixture is physically mounted. Only this
          # scope receives the author-required readiness file, never source/public.
          File.open(marker,"wx") { |f| f.write(BlueKalosGlittering::READY_VALUE) }
          check(BlueKalosGlittering.ready?,"detached readiness not recognized")
          action_battle(scene,native,row)
          check(LOADED.length==1 && BATTLES.length==1 && BATTLES[0][0,2]==[1,1] && BATTLES[0][2]>=2 &&
            BATTLES[0][3]==[0,0] && flags["glittering_flare_entrance"]==true && BlueKalosGlittering.deep_open?,
            "only a native win should open the authored gate")
          # Exact same native interact: no duplicate battles after first win.
          native.action(scene,row)
          check(LOADED.length==1 && BATTLES.length==1,"entrance grunt rematched after win")
          trace("FIRST_NATIVE_FLARE_WIN_OPENED_EXCAVATION_NO_REMATCH")
        end
      end
    ensure
      File.delete(marker) if File.file?(marker) && !File.symlink?(marker)
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check([visits,attendance]==[6,3] && at==[ids["AMBRETTE"],33,14] &&
       BlueRegionalRespawn.checkpoint==checkpoint && !BlueKalosGlittering.ready? &&
       flags.keys.grep(/^glittering_/)==["glittering_flare_entrance"],"wrong return or unrelated progression written")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.action_battle(scene,native,row)
    e=native.event(row,0)
    $game_player.turn_generic(row[4])
    check($game_player.check_event_trigger_there([0]) && e.starting,"actual entrance event did not start")
    @active=true
    due=System.uptime+115
    loop do
      native.frame(scene)
      break if !e.starting && !$game_system.map_interpreter.running?
      check(System.uptime<due,"battle event did not return")
    end
    check(at==row[0,3],"entrance battle unexpectedly transferred player")
  ensure
    @active=false
  end

  def self.denied(scene,native,row)
    map,x,y,_id,d,*_=row
    e=native.event(row,1)
    before=BlueKalosGlittering.fixture_messages.length
    $game_map.events.each_value(&:clear_starting)
    $game_player.move_generic(d,true)
    due=System.uptime+4
    until e.starting || System.uptime>=due
      break unless $game_player.moving? || $game_player.jumping?
      Graphics.update
      $game_player.update
    end
    check(e.starting,"did not step on authored gate")
    due=System.uptime+8
    loop do
      native.frame(scene)
      check(at[0]==map,"guarded gate transferred before battle")
      break if BlueKalosGlittering.fixture_messages.length==before+1 && !e.starting &&
        !$game_system.map_interpreter.running? && !$game_player.moving?
      check(System.uptime<due,"gate refusal did not settle")
    end
    unless at==[map,x,y]
      dx,dy=native::DIR.fetch(d)
      check(at==[map,x+dx,y+dy],"gate refusal advanced beyond trigger tile")
      native.walk(scene,map,x+dx,y+dy,{2=>8,4=>6,6=>4,8=>2}.fetch(d))
    end
  end
end
