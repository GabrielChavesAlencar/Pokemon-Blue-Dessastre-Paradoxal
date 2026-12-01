# Native detached Professor battle and Kanto starter gift. Only dialogue
# and legitimate fight commands are automated; no prize/milestones injected.
module KalosSycamoreWindowsProof
  MARKER="KALOS_SYCAMORE_NATIVE_OK:3_FOES_DEFER_FULL_PARTY_GIFT_ONCE_R05_PREDICATE"
  SOURCE=[:BLUE_KALOS_SYCAMORE,"Sycamore",0].freeze
  AUTHORED=[[:BULBASAUR,10,[:TACKLE,:GROWL,:LEECHSEED,:VINEWHIP]],
            [:CHARMANDER,10,[:SCRATCH,:GROWL,:EMBER,:SMOKESCREEN]],
            [:SQUIRTLE,10,[:TACKLE,:TAILWHIP,:WATERGUN,:WITHDRAW]]].freeze
  FAMILIES=[[:BULBASAUR,:IVYSAUR,:VENUSAUR],[:CHARMANDER,:CHARMELEON,:CHARIZARD],
            [:SQUIRTLE,:WARTORTLE,:BLASTOISE]].freeze
  LOADED=[]
  BATTLES=[]

  def self.need(ok,reason)
    raise "Kalos Sycamore QA: #{reason}" unless ok
  end
  def self.active?; @active==true; end
  def self.trace(s)
    File.open(@trace,"a") { |log| log.puts(s) }
  end

  module SourceWitness
    def generate_foes(*args)
      teams,items,party,entries=result=super
      if KalosSycamoreWindowsProof.active?
        native=teams.map { |source| [source.trainer_type,source.name,source.version] }
        roster=party.map { |p| [p.species,p.level,p.moves.map(&:id)] }
        LOADED << [native,roster]
        KalosSycamoreWindowsProof.trace("SYCAMORE_SOURCE #{LOADED.last.inspect}")
      end
      result
    end
  end

  module SceneSelection
    def create_battle_scene
      scene=super
      return scene unless KalosSycamoreWindowsProof.active?
      KalosSycamoreWindowsProof.need(scene.is_a?(Battle::Scene) &&
        %i[pbUpdateSubstituteSprite pbAnimateSubstitute pbForceEndSpeech].all? { |m| scene.respond_to?(m,true) },
        "expected actual rendering battle scene")
      scene.extend(NativeInputs)
    end
  end

  module NativeInputs
    def pbStartBattle(battle)
      super
      @foes=battle.pbParty(1).compact
      @used=0
      actual=@foes.map { |p| [p.species,p.level,p.hp] }
      KalosSycamoreWindowsProof.trace("SYCAMORE_EFFECTIVE #{actual.inspect}")
      KalosSycamoreWindowsProof.need(battle.decision==0 && battle.singleBattle? &&
        @foes.length==3 && @foes.each_with_index.all? { |p,i| p.hp>0 && FAMILIES.fetch(i).include?(p.species) },
        "wrong living native foes")
      KalosSycamoreWindowsProof.need(LOADED==[[[SOURCE],AUTHORED]], "wrong native trainer loader/roster: #{LOADED.inspect}")
    end
    def pbCommandMenu(*); 0; end
    def pbDisplayPausedMessage(text,&block); pbDisplayMessage(text,false,&block); end
    def pbDisplayConfirmMessage(*); false; end
    def pbShowCommands(*); raise "Unmodeled battle choice"; end
    def pbFightMenu(idx,_mega=false)
      foe=@foes.find { |m| m.hp>0 }
      wanted=foe && FAMILIES[0].include?(foe.species) ? :FLAMETHROWER : :THUNDERBOLT
      pick=@battle.battlers[idx].moves.index { |m| m && m.id==wanted }
      KalosSycamoreWindowsProof.need(pick && (@used+=1)<=14 && yield(pick),"native battle input not accepted")
    end
    def pbEndBattle(result)
      BATTLES << [result,@battle.decision,@used,@foes.map(&:hp)]
      KalosSycamoreWindowsProof.trace("SYCAMORE_COMBAT_END #{BATTLES.last.inspect}")
      super
    end
  end

  def self.run
    root=File.realpath(ENV.fetch("KALOS_SYCAMORE_OVERLAY"))
    need(File.basename(root)=="kalos-sycamore-overlay" && !defined?(BlueKalosPostViola),"wrong rehearsal scope")
    @trace=File.join(root,"stages.txt")
    trace("BOOT")
    review=BlueSinnohQA.parse_json(File.binread(File.join(root,"manifest.qa.json")))
    map=review.fetch("map")
    steps=(5..15).to_a.reverse.map { |y| [10,y,8] }
    need(review["event"]==302 && review["start"]==[10,15] && review["desk"]==[10,4] &&
      review["steps"]==steps && review["private_ids"].include?(map),"native 11-step desk approach changed")
    %w[KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb].each { |p| load File.join(root,p) }
    BlueKalosPostViola.singleton_class.attr_accessor :fixture_pick,:fixture_accept,:fixture_messages,:fixture_prompts
    BlueKalosPostViola.fixture_messages=[]
    BlueKalosPostViola.fixture_prompts=[]
    def BlueKalosPostViola.pbMessage(text,options=nil,*)
      fixture_messages << text
      return nil unless options
      fixture_prompts << options
      fixture_pick
    end
    def BlueKalosPostViola.pbConfirmMessage(_text); fixture_accept; end
    SaveData.initialize_bootup_values
    need(BlueRegionStart.request_initial("DECADES"),"neutral product startup failed")
    Game.start_new
    need(!Input.press?(Input::CTRL),"debug movement/battle bypass disabled")
    $game_system.encounter_disabled=true
    state=BlueRegions.new_state("KALOS")
    $PokemonGlobal.blue_regions=state
    flags=BlueKalosOpening.flags
    $player.party.clear
    lead=Pokemon.new(:DRAGONITE,100)
    lead.learn_move(:FLAMETHROWER)
    lead.learn_move(:THUNDERBOLT)
    $player.party<<lead
    %w[trainer_types trainers].each do |kind|
      paths=Dir.glob("PBS/#{kind}{,_*}.txt").select { |p| File.file?(p) && !File.symlink?(p) }.sort
      need(paths.include?("PBS/#{kind}.txt") && paths.include?("PBS/#{kind}_kalos_post_viola.txt"),"native PBS incomplete")
      Compiler.send("compile_#{kind}",*paths)
    end
    raw=GameData::Trainer.get(*SOURCE)
    need(raw.pokemon.map { |p| [p[:species],p[:level],p[:moves]] }==AUTHORED,"wrong authored compiled PBS")
    TrainerBattle.singleton_class.prepend(SourceWitness)
    BattleCreationHelperMethods.singleton_class.prepend(SceneSelection)
    marker=BlueKalosPostViola::READY_FILE
    need(!File.exist?(marker) && !File.symlink?(marker),"unexpected preexisting readiness")
    $map_factory.setup(map)
    $game_player.moveto(10,15)  # one QA initial placement at the real entrance
    scene,old=Scene_Map.new,$scene
    begin
      $scene=scene
      scene.send(:createSpritesets)
      steps.each do |x,y,d|
        need(at==[map,x,y] && $game_player.passable?(x,y,d),"actual Lab approach blocked")
        $game_player.move_generic(d,true)
        tick_until(scene,3) { !$game_player.moving? && !$game_player.jumping? }
        need(at==[map,x,y-1],"footstep did not advance on authored tiles")
      end
      trace("WALK_LABORATORY_TO_NATIVE_EVENT_302")
      action(scene)
      need(LOADED.empty? && BATTLES.empty? && flags.empty? && !BlueKalosCamphrier.r05_open?,
           "event granted progress without local badge")
      # Previous R04 scenario actually proved Viola's badge. Seed only this
      # prerequisite in the disposable phase; do not seed the Professor win.
      need(BlueRegions.award(state,"KALOS","BUG") && BlueKalosPostViola.r04_open?,
           "could not set earlier QA prerequisite")
      action(scene)
      need(LOADED.empty? && BATTLES.empty? && flags.empty? && !BlueKalosCamphrier.r05_open?,
           "event started without required scoped PBS readiness")
      trace("NO_BADGE_AND_NO_READINESS_DENIED")
      File.open(marker,"wx") { |f| f.write(BlueKalosPostViola::READY_VALUE) }
      need(BlueKalosPostViola.ready?,"local authored marker not recognized")
      BlueKalosPostViola.fixture_pick=3
      BlueKalosPostViola.fixture_accept=false
      action(scene)
      need(LOADED.length==1 && BATTLES.length==1 && BATTLES[0][0,2]==[1,1] &&
           BATTLES[0][2]>=3 && BATTLES[0][3]==[0,0,0] && flags["sycamore_won"]==true &&
           !flags.key?("sycamore_partner") && $player.party==[lead] && !BlueKalosCamphrier.r05_open?,
           "native win was not recorded, or postponed choice opened the next gate")
      trace("WIN_RETAINED_WITH_GIFT_POSTPONED")
      # Do not require a second battle when party management postpones gift.
      extras=Array.new(5) { Pokemon.new(:PIDGEY,3) }
      $player.party.concat(extras)
      need($player.party_full?,"expected naturally full native party")
      BlueKalosPostViola.fixture_pick=0
      BlueKalosPostViola.fixture_accept=true
      action(scene)
      need($player.party==[lead,*extras] && BATTLES.length==1 &&
           !flags.key?("sycamore_partner") && !BlueKalosCamphrier.r05_open?,"full party consumed the gift")
      $player.party.reject! { |p| extras.include?(p) }
      trace("FULL_PARTY_RETAINED_GIFT")
      BlueKalosPostViola.fixture_accept=false
      action(scene)
      need($player.party==[lead] && !flags.key?("sycamore_partner") &&
           BATTLES.length==1 && !BlueKalosCamphrier.r05_open?,"canceled confirmation bypassed the reward gate")
      BlueKalosPostViola.fixture_accept=true
      action(scene)
      partner=$player.party.last
      need($player.party==[lead,partner] && partner.species==:BULBASAUR && partner.level==10 &&
           flags["sycamore_partner"]=="BULBASAUR" && BlueKalosCamphrier.r05_open? &&
           BATTLES.length==1,"native post-win gift or actual future predicate wrong")
      need(BlueKalosPostViola.fixture_prompts.all? { |opts| opts.length==4 } &&
           BlueKalosPostViola.fixture_prompts.length==3,"wrong three-choice-plus-later dialogue")
      trace("NATIVE_BULBASAUR_L10_R05_STORY_PREDICATE_ONLY")
      action(scene)
      need($player.party==[lead,partner] && flags["sycamore_partner"]=="BULBASAUR" &&
           LOADED.length==1 && BATTLES.length==1,"Professor duplicated gift or restarted native battle")
      trace("GIFT_ONCE_NO_REMATCH")
    ensure
      File.delete(marker) if File.file?(marker)
      scene.send(:disposeSpritesets)
      $scene=old
    end
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end

  def self.tick_until(scene,limit)
    deadline=System.uptime+limit
    loop do
      Graphics.update
      Input.update
      scene.update
      break if yield
      need(System.uptime<deadline,"native event did not settle")
    end
  end

  def self.action(scene)
    original=at
    event=$game_map.events[302]
    need(event && [event.x,event.y,event.trigger]==[10,3,0],"not the authored action event")
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && event.starting,"desk interaction did not start")
    @active=true
    tick_until(scene,105) { !event.starting && !$game_system.map_interpreter.running? }
    need(at==original,"lab action unexpectedly transferred player")
  ensure
    @active=false
  end
end
