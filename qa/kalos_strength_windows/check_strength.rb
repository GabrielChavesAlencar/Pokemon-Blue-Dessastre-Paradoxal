# Genuine stock Windows HM teaching, field event push and native annex reward.
module KalosStrengthWindowsProof
  MARKER="KALOS_WINDOWS_STRENGTH_NATIVE_OK:HM_LEARN_CLIFF_REAL_PUSH_TM73_ONCE"
  COUNTS={"W"=>84,"T"=>2,"H"=>1,"B"=>1,"L"=>1,"N"=>1,"P"=>1,"G"=>1,"X"=>1}.freeze
  ARITY={"W"=>4,"T"=>9,"H"=>5,"B"=>5,"L"=>5,"N"=>5,"P"=>5,"G"=>5,"X"=>5}.freeze
  ACTIONS=%w[H B L N P G X].freeze
  MAPS=%w[R10 CYLLAGE].freeze
  PREVIOUS=%w[sycamore_won sycamore_partner r07_snorlax_result glittering_fossil].freeze
  FLARE=%w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze
  ORIGIN=[24,12].freeze
  TARGET=[24,11].freeze
  ANNEX=[25,12].freeze
  MACHOP_BEFORE=%i[DYNAMICPUNCH BULLETPUNCH STONEEDGE BULKUP].freeze
  MACHOP_AFTER=%i[STRENGTH BULLETPUNCH STONEEDGE BULKUP].freeze
  FIELD_PROMPTS=[]
  FIELD_MESSAGES=[]

  def self.check(ok,msg); raise "Kalos Strength Windows QA: #{msg}" unless ok; end
  def self.at; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.trace(s); File.open(@trace,"a") { |f| f.puts(s) }; end
  def self.op; @op; end

  module LearningDialog
    class << self
      attr_reader :messages,:prompts,:choices
    end
    def self.pbMessage(text,*); @messages<<text; nil; end
    def self.pbConfirmMessage(text,*)
      want=case @prompts.length
      when 0 then _INTL("Do you want to teach {1} to {2}?",GameData::Move.get(:STRENGTH).name,@learner.name)
      when 1 then _INTL("Should {1} forget a move to learn {2}?",@learner.name,GameData::Move.get(:STRENGTH).name)
      end
      KalosStrengthWindowsProof.check(text==want,"unexpected original HM teach/forget confirmation: #{text.inspect}")
      @prompts<<text
      @accept
    end

    def self.pbForgetMove(mon,move)
      qa=KalosStrengthWindowsProof
      qa.check(@accept && mon.equal?(@learner) && move==:STRENGTH && mon.moves.map(&:id)==MACHOP_BEFORE &&
        @choices.empty?,"unexpected native Pokémon or learn-menu candidate")
      native=Object.instance_method(:pbForgetMove).bind(self)
      stock_input=Input.method(:trigger?)
      consumed=false
      Input.define_singleton_method(:trigger?) do |key|
        caller=caller_locations(1,1).first
        if !consumed && key==Input::USE && caller && caller.base_label=="pbChooseMoveToForget"
          # Only a single Use click, on the original scene's selected first
          # slot. The scene and stock progression still return the index.
          consumed=true
          true
        else
          stock_input.call(key)
        end
      end
      begin
        picked=native.call(mon,move)
      ensure
        Input.define_singleton_method(:trigger?,stock_input)
      end
      qa.check(consumed && picked==0 && mon.moves.map(&:id)==MACHOP_BEFORE,"no real native selection of Dynamic Punch")
      @choices << [picked,mon.moves[picked].id]
      picked
    end

    def self.use(mon,accept)
      native=method(:pbUseItemOnPokemon)
      KalosStrengthWindowsProof.check(native.owner==Object && $bag.quantity(:HM04)==1,
        "native party-screen HM method or carried item missing")
      @messages,@prompts,@choices,@accept,@learner=[],[],[],accept,mon
      # The actual party-screen item API is called against a real party screen
      # and selected Pokémon. QA answers text/slot input, not move state.
      screen=PokemonPartyScreen.new(PokemonParty_Scene.new,$player.party)
      native.call(:HM04,mon,screen)
    ensure
      @learner=nil
    end
  end

  module InterpreterDialog
    def pbConfirmMessage(text,*args,&block)
      return super unless %w[N P].include?(KalosStrengthWindowsProof.op) && @event_id==1001
      KalosStrengthWindowsProof.check(text==_INTL("Would you like to use Strength?"),
        "unrecognized stock strength confirmation")
      FIELD_PROMPTS<<text
      KalosStrengthWindowsProof.op=="P"
    end
    def pbMessage(text,*args,&block)
      return super unless %w[N P].include?(KalosStrengthWindowsProof.op) && @event_id==1001
      FIELD_MESSAGES<<text
      nil
    end
  end

  def self.run
    work=File.realpath(ENV.fetch("RUNNER_TEMP"))
    root=File.realpath(ENV.fetch("KALOS_WINDOWS_STRENGTH_RESULT"))
    game=File.realpath(Dir.pwd)
    check(ENV.fetch("GITHUB_ACTIONS")=="true" && ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted" &&
      root==File.join(work,"Kalos-Windows-QA-result") && game==File.join(work,"Kalos-Windows-Stock") &&
      !defined?(BlueKalosCyllageField) && !defined?(BlueRegions),"new standalone Windows QA only")
    @trace=File.join(root,"stages.txt")
    trace("STOCK_WINDOWS_BOOT_GAME_SETUP_COMPLETE")
    id_rows=File.readlines("Data/strength-windows-ids.txt",chomp:true).map do |line|
      key,id,*extra=line.split(",")
      check(key.match?(/\A[A-Z0-9_]+\z/) && id.match?(/\A[1-9][0-9]{0,2}\z/) && extra.empty?,"bad fixture alias")
      [key,Integer(id,10)]
    end
    ids=id_rows.to_h
    check(id_rows.length==2 && ids.keys.sort==%w[CYLLAGE R10] && ids.values.uniq.length==2,"wrong minimal cycle")
    itinerary=File.readlines("Data/strength-windows-steps.txt",chomp:true).map do |line|
      op,*row=line.split(",")
      check(row.length==ARITY[op],"malformed native route action")
      [op,row.map { |s| Integer(s,10) }]
    end
    acts=itinerary.select { |op,_| ACTIONS.include?(op) }
    check(COUNTS.all? { |op,n| itinerary.count { |k,_| k==op }==n } &&
      itinerary.select { |op,_| op=="T" }.map { |_,r| r[5] }==MAPS.map { |m| ids.fetch(m) } &&
      acts.map(&:first)==ACTIONS &&
      acts.map { |_,r| [r[0],r[3]] }==[[ids["CYLLAGE"],1001]]+[[ids["R10"],1001]]*4+[[ids["R10"],1002]]*2,
      "wrong local puzzle and reward")
    %w[RegionsData.rb Regions.rb KalosOpeningStory.rb KalosPostViola.rb KalosCamphrier.rb
       KalosRouteSeven.rb KalosConnecting.rb KalosAmbrette.rb KalosGlittering.rb KalosCyllage.rb
       KalosCyllageField.rb].each { |p| load File.join(game,"Data",p) }
    npc=BlueKalosCyllageField
    reward=npc.method(:pbReceiveItem)
    check(reward.owner==Object,"actual stock item receipt method is missing")
    npc.singleton_class.attr_accessor :qa_messages,:qa_receipts
    npc.qa_messages=[]
    npc.qa_receipts=[]
    def npc.pbMessage(text,*); qa_messages<<text; nil; end
    npc.define_singleton_method(:pbReceiveItem) do |item,quantity=1|
      stage=KalosStrengthWindowsProof.op
      expected={"H"=>:HM04,"G"=>:TM73}.fetch(stage,nil)
      KalosStrengthWindowsProof.check(item==expected && quantity==1 && $bag.quantity(item)==0,
        "wrong or duplicated stock item receipt")
      result=reward.call(item,quantity)
      qa_receipts<<[item,quantity,$bag.quantity(item),result]
      result
    end
    Game.start_new
    check(!$DEBUG && !Input.press?(Input::CTRL) && $PokemonGlobal.respond_to?(:blue_regions) &&
      $PokemonGlobal.blue_regions.nil?,"not a stock non-debug fresh state")
    $game_system.encounter_disabled=true
    state=$PokemonGlobal.blue_regions=BlueRegions.new_state("KALOS")
    flags=BlueKalosOpening.flags
    check(flags.empty? && !npc.route_open? && BlueRegions.award(state,"KALOS","BUG") &&
      BlueKalosPostViola.r04_open?,"earlier native badge not accepted")
    flags.merge!("sycamore_won"=>true,"sycamore_partner"=>"BULBASAUR","r07_snorlax_result"=>"defeated")
    check(BlueKalosCamphrier.r05_open? && BlueKalosRouteSeven.bridge_open? && BlueKalosGlittering.flags.equal?(flags),
      "earlier native source chain not present")
    FLARE.each { |key| flags[key]=true }
    flags["glittering_fossil"]="JAWFOSSIL"
    check(BlueKalosCyllage.coast_open? && npc.flags.equal?(flags) && !npc.route_open? &&
      BlueRegions.field_access(state,"KALOS","STRENGTH",true)==:badge,"regional Strength should require CLIFF")
    # Prior native Grant win from 46679343115 supplies only the regional
    # record. Never modify native badge bits nor override the stock badge API.
    check(BlueRegions.award(state,"KALOS","CLIFF") && npc.route_open? &&
      BlueRegions.field_access(state,"KALOS","STRENGTH",true)==:allowed &&
      BlueRegions.field_access(state,"KALOS","STRENGTH",false)==:tool,"wrong regional CLIFF/tool behavior")
    badges=$player.badges.dup
    check($player.badge_count==0 && Settings::FIELD_MOVES_COUNT_BADGES==true &&
      Settings::BADGE_FOR_STRENGTH==0 && pbCheckHiddenMoveBadge(Settings::BADGE_FOR_STRENGTH,false),
      "original Windows field badge conflicts with the real regional flag")
    trace("REGIONAL_CLIFF_REQUIRED_AND_STOCK_STRENGTH_BADGES_ZERO_NO_OVERRIDE")
    bag=$bag
    items=%i[HM04 TM73].map { |k| GameData::Item.get(k) }
    check(items[0].id==:HM04 && items[0].is_HM? && items[0].move==:STRENGTH &&
      !items[0].consumed_after_use? && items[1].id==:TM73 && items[1].is_TR? &&
      items[1].move==:THUNDERWAVE && bag.quantity(:HM04)==0 && bag.quantity(:TM73)==0,
      "stock authored rewards differ or are preseeded")
    party=$player.party
    party.clear
    learner=Pokemon.new(:MACHOP,1)
    party<<learner
    trace("STOCK_MACHOP species=#{learner.species.inspect} level=#{learner.level} "+
      "compatible=#{learner.compatible_with_move?(:STRENGTH)} known=#{learner.hasMove?(:STRENGTH)} "+
      "moves=#{learner.moves.map(&:id).inspect} slots=#{learner.numMoves}/#{Pokemon::MAX_MOVES}")
    check(learner.species==:MACHOP && learner.level==1 && !learner.fainted? && !learner.egg?,
      "not the original stock living Machop")
    check(learner.compatible_with_move?(:STRENGTH) && !learner.hasMove?(:STRENGTH),
      "stock Machop Strength compatibility/presence drifted")
    check(learner.numMoves==Pokemon::MAX_MOVES && learner.moves.map(&:id)==MACHOP_BEFORE,
      "stock Machop no longer has the original full four-slot moveset")
    push_count=$stats.strength_push_count
    $map_factory.setup(ids["CYLLAGE"])
    $game_player.moveto(24,7)
    scene,old=Scene_Map.new,$scene
    visits=0
    seen_annex=false
    begin
      $scene=scene
      scene.send(:createSpritesets)
      itinerary.each do |op,row|
        check(at==row[0,3] && bag.equal?($bag) && $player.party.equal?(party) &&
          $player.badges==badges && $player.badge_count==0,"unexpected state before #{op}")
        @op=op
        case op
        when "W"
          if at==[ids["R10"],*ANNEX]
            check(flags["r10_boulder_moved"]==true && $game_map.events[1001].x==24 &&
              $game_map.events[1001].y==11,"annex reached without actual native movement")
            seen_annex=true
            trace("WALKED_INTO_ACTUAL_OPEN_R10_ANNEX")
          end
          walk(scene,*row)
        when "T"
          transfer(scene,row)
          trace("ENTER "+MAPS.fetch(visits))
          visits+=1
        when "L"
          check(!LearningDialog.use(learner,false) && LearningDialog.prompts.length==1 &&
            LearningDialog.choices.empty? && learner.moves.map(&:id)==MACHOP_BEFORE &&
            bag.quantity(:HM04)==1,"declining teaching changed move or HM")
          trace("NATIVE_PARTY_HM_TEACH_DECLINE_NO_EFFECT")
          check(LearningDialog.use(learner,true) && LearningDialog.prompts.length==2 &&
            LearningDialog.choices==[[0,:DYNAMICPUNCH]] && learner.moves.map(&:id)==MACHOP_AFTER &&
            bag.quantity(:HM04)==1 && $player.get_pokemon_with_move(:STRENGTH).equal?(learner),
            "original party HM action did not replace exactly one selected move")
          trace("NATIVE_SUMMARY_REPLACED_DYNAMIC_PUNCH_WITH_STRENGTH_HM_RETAINED")
        else
          messages=npc.qa_messages.length
          if %w[N P].include?(op)
            interpreter=$game_system.map_interpreter
            interpreter.singleton_class.prepend(InterpreterDialog) unless interpreter.singleton_class.ancestors.include?(InterpreterDialog)
          end
          native_action(scene,row)
          check(at==row[0,3],"action moved the player rather than only the authored rock")
          case op
          when "H"
            check(!flags.key?("r10_boulder_moved") && npc.qa_receipts==[[:HM04,1,1,true]] &&
              flags["cyllage_strength_hm"]=="HM04","original local guide did not deliver HM04")
            trace("NATIVE_LOCAL_HM04_SOURCE_GUIDE")
          when "B"
            check(npc.qa_messages.length==messages+1 && !learner.hasMove?(:STRENGTH) &&
              boulder_pos==ORIGIN && !$PokemonMap.strengthUsed && FIELD_PROMPTS.empty? &&
              !flags.key?("r10_boulder_moved") && $stats.strength_push_count==push_count,
              "boulder was not refused before teaching")
            trace("NO_MOVE_REFUSED_REAL_ROCK")
          when "N"
            check(FIELD_PROMPTS.length==1 && FIELD_MESSAGES.empty? && boulder_pos==ORIGIN &&
              !$PokemonMap.strengthUsed && !flags.key?("r10_boulder_moved") &&
              $stats.strength_push_count==push_count,"declined native push changed geometry")
            trace("NATIVE_STRENGTH_PROMPT_DECLINED_STONE_UNMOVED")
          when "P"
            entry=$PokemonMap.movedEvents[[ids["R10"],1001]]
            check(FIELD_PROMPTS.length==2 && FIELD_MESSAGES.length==1 && boulder_pos==TARGET &&
              $PokemonMap.strengthUsed && entry.is_a?(Array) && entry.first(2)==TARGET &&
              flags["r10_boulder_moved"]==true && $stats.strength_push_count==push_count+1 &&
              $game_player.passable?(24,13,8),"native move/stats/physical passability do not agree")
            trace("NATIVE_R10_BOULDER_MOVED_24_12_TO_24_11_WITH_MOVED_EVENT_RECORD")
          when "G","X"
            check(seen_annex && npc.qa_receipts==[[:HM04,1,1,true],[:TM73,1,1,true]] &&
              bag.quantity(:TM73)==1 && flags["r10_tm73_received"]==true && $stats.strength_push_count==push_count+1,
              "original annex reward missing or duplicated")
            trace(op=="G" ? "NATIVE_TM73_THUNDER_WAVE_ONCE" : "NATIVE_ANNEX_REPEAT_NO_REWARD_DUPLICATE")
          end
        end
      end
    ensure
      @op=nil
      scene.send(:disposeSpritesets)
      $scene=old
    end
    check(visits==2 && at==[ids["CYLLAGE"],24,7] && seen_annex && party==[learner] &&
      learner.hasMove?(:STRENGTH) && $player.badges==badges && $stats.strength_push_count==push_count+1 &&
      flags.keys.sort==(PREVIOUS+FLARE+%w[cyllage_strength_hm r10_boulder_moved r10_tm73_received]).sort &&
      !BlueKalosCyllage.battle_ready? && !BlueKalosGlittering.ready?,
      "wrong return, native badges changed or unrelated state activated")
    File.write(File.join(root,"native-proof.txt"),MARKER)
  end

  def self.boulder_pos
    event=$game_map.events[1001]
    check(event && event.name=="KALOS_R10_STRENGTH_BOULDER" && event.character_name=="Object boulder",
      "authored native boulder identity changed")
    [event.x,event.y]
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
