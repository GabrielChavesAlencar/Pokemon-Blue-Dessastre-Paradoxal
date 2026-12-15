# Windows test only. Native movement, map events, transfers and save/load are not stubbed.
module PaldeaApprovedIntroNative
  MARKER="PALDEA_APPROVED_NATIVE_FAREWELL_ROUNDTRIP_OK".freeze
  DELTA={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  FACTS={"none"=>[false,false,false],"mom"=>[true,false,false],
         "gear"=>[true,true,false],"intro"=>[true,true,true],
         "declined"=>[true,true,true],"partner"=>[true,true,true],"beach"=>[true,true,true],"gift"=>[true,true,true]}.freeze
  CHOICES={"Quer escolher Quaxly?"=>1,"Quer escolher Fuecoco?"=>0}.freeze

  module AutoClose
    private
    def pbMessage(line,*args,&block)
      answer=PaldeaApprovedIntroNative.dialogue_answer(line,args,block)
      return answer unless answer.nil?
      super
    end
  end

  def self.dialogue_answer(line,args,block)
    return nil unless @messages
    if CHOICES.key?(line)
      need(args==[["Sim","Não"],2] && !block && @choice_prompt==line,
           "Unexpected native starter choice: #{line.inspect}")
      @choice_prompt=nil
      @messages<<line
      return CHOICES.fetch(line)
    end
    allowed=PaldeaOpeningIntro::LINES.values+["Fale com sua mãe primeiro.",*BEACH_TALK,GATE_BLOCKED,MOM_GIFT]
    need(args.empty? && !block && allowed.include?(line),"Unexpected dialogue from native interpreter: #{line.inspect}")
    @messages<<line
    0
  end

  BEACH_TALK=["Nemona: Vamos experimentar o que nossos parceiros conseguem fazer?",
              "Nemona: Adicionei a Pokédex ao seu Rotom Phone. Ela vai ajudar na sua jornada.",
              "Nemona: Vamos nos encontrar perto da saída."].freeze

  GATE_BLOCKED="Ainda falta falar com a sua mae depois da praia.".freeze
  MOM_GIFT="Mãe: Leve um sanduíche, cinco Poções e dinheiro para o primeiro dia. Cuide bem do seu parceiro!".freeze

  def self.rewards
    [$bag.quantity(:POTION),$bag.quantity(PaldeaOpeningFarewell::ITEM),$player.money]
  end

  def self.battle_scope?
    @battle_armed==true
  end

  def self.trace
    @battle_trace
  end

  module RealBattleMenus
    def pbStartBattle(battle)
      super
      test=PaldeaApprovedIntroNative
      rival=Array(battle.opponent)
      foes=battle.pbParty(1).compact
      hero=battle.pbParty(0).compact
      test.need(rival.size==1 && rival[0].name=="Nemona" &&
        rival[0].trainer_type==PaldeaOpeningBeachBattle::TYPE &&
        foes.map { |m| [m.species,m.level,m.ability_id,m.moves.map(&:id)] }==
          [[:SPRIGATITO,5,:OVERGROW,[:SCRATCH,:TAILWHIP,:LEAFAGE]]] &&
        hero.map { |m| [m.species,m.level] }==[[:FUECOCO,5]] &&
        battle.canLose && battle.decision==0,
        "Native beach battle did not receive the correct rival, starter or rules")
      test.trace[:starts]+=1
    end

    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(line,&animation)
      pbDisplayMessage(line,true,&animation)
    end

    def pbFightMenu(index,*)
      trace=PaldeaApprovedIntroNative.trace
      moves=@battle.battlers.fetch(index).moves
      choice=[:EMBER,:TACKLE,:ROUND].filter_map { |id| moves.index { |m| m && m.id==id && m.pp>0 } }.first
      choice ||= moves.index { |m| m && m.pp>0 && m.damagingMove? }
      PaldeaApprovedIntroNative.need(choice && trace[:moves]<35 && (yield choice),
        "Native Fight menu had no safe damaging choice or timed out")
      trace[:moves]+=1
    end

    def pbEndBattle(result)
      hero=@battle.pbParty(0).compact.map(&:hp)
      foe=@battle.pbParty(1).compact.map(&:hp)
      PaldeaApprovedIntroNative.trace[:finished]<<[result,@battle.decision,hero,foe]
      super
    end
  end

  module NativeBeachScene
    def create_battle_scene
      scene=super
      if PaldeaApprovedIntroNative.battle_scope?
        PaldeaApprovedIntroNative.need(scene.is_a?(Battle::Scene),"Native battle scene missing")
        scene.extend(RealBattleMenus)
      end
      scene
    end
  end

  def self.need(check,msg)
    raise msg unless check
  end

  def self.pos
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.flags(state)
    rows=PaldeaOpeningStarter.current_state($PokemonGlobal)
    now=%w[mom_met gear_ready intro].map { |k| rows[k]==true }
    need(now==FACTS.fetch(state),"Intro facts are #{now.inspect}, expected #{state} at #{pos.inspect}")
    has_dex=%w[beach gift].include?(state)
    chosen=has_dex || state=="partner"
    fact=PaldeaOpeningStarter::Fact.fact_species(rows)
    hero=$player.party
    party_ok=chosen ? (hero.size==1 && hero[0].species==:FUECOCO && (has_dex ? hero[0].level>=5 : hero[0].level==5)) : hero.empty?
    need(fact==(chosen ? "FUECOCO" : nil) && party_ok,
         "Unexpected native starter award at #{pos.inspect}: #{fact.inspect}")
    if has_dex
      need(%w[win loss].include?(rows["nemona_beach_result"]) && rows["nemona_beach_dex"]==true &&
           $player.has_pokedex && $player.pokedex.owned?(:FUECOCO) && hero[0].hp==hero[0].totalhp &&
           (rows["mom_farewell"]==true)==(state=="gift"),"Native beach state mismatch at #{pos.inspect}: "+
           "rows=#{rows.inspect}; dex=#{$player.has_pokedex.inspect}/#{$player.pokedex.owned?(:FUECOCO).inspect}; "+
           "hp=#{hero[0].hp}/#{hero[0].totalhp}; trace=#{@battle_trace.inspect}; "+
           "sprigatito_abilities=#{GameData::Species.get(:SPRIGATITO).abilities.inspect}; "+
           "debug=#{$DEBUG.inspect}; dialogues=#{@messages.last(3).inspect}")
    else
      need(!rows["nemona_beach_result"] && !rows["nemona_beach_dex"] && !rows["mom_farewell"],
           "Beach or farewell ran too early")
    end
    @pre_gift=rewards if state=="beach"
    if state=="gift"
      p,l,cash=@pre_gift
      registered=GameData::Item.get(PaldeaOpeningFarewell::ITEM)
      need(l==0 && rewards==[p+5,1,cash+10000] && registered.is_key_item? &&
           registered.has_flag?("PaldeaOpeningLunch"),"Farewell reward duplicated, incomplete, or not regional: #{rewards.inspect}")
    end
    if $game_map.map_id==8000
      actors=$game_map.events.values.select { |e| PaldeaOpeningStarter::ACTORS.include?(e.name) }
      need(actors.map(&:name).sort==PaldeaOpeningStarter::ACTORS.sort &&
           actors.all? { |e| !!$game_self_switches[[8000,e.id,"A"]]==chosen },
           "Starter actors did not retain the expected visibility state")
      need(actors.all? { |e| e.character_name.to_s.empty? },
           "Claimed starter still exposes its action sprite") if chosen
    end
  end

  def self.frame
    Graphics.update
    Input.update
    $scene.update
  end

  def self.wait_engine
    limit=System.uptime+(@battle_armed ? 150 : 7)
    idle=0
    loop do
      frame
      event_queued=$game_map.events.values.any? { |event| event.starting }
      stopped=!($game_player.moving? || $game_player.jumping? || $game_temp.player_transferring ||
                pbMapInterpreter.running? || event_queued)
      idle=stopped ? idle+1 : 0
      return if idle>=2
      need(System.uptime<limit,"Native queue timed out near #{pos.inspect}")
    end
  end

  def self.motion(d)
    need(!$DEBUG && !$game_player.through && !pbMapInterpreter.running? &&
         $game_player.passable?($game_player.x,$game_player.y,d),"Native path obstructed at #{pos.inspect}, #{d}")
    $game_player.move_generic(d,true)
    wait_engine
  end

  def self.reopen(saves,expected)
    before=PaldeaOpeningStarter.current_state($PokemonGlobal).dup
    need(SaveData::FILE_PATH==File.join(saves,"QA.rxdata") && Dir.empty?(saves),"Unexpected save destination")
    SaveData.save_to_file(SaveData::FILE_PATH)
    need(File.file?(SaveData::FILE_PATH) && File.size(SaveData::FILE_PATH)>64,"No native file written")
    old_global=$PokemonGlobal
    count=@messages.length
    data=SaveData.read_from_file(SaveData::FILE_PATH)
    $scene.send(:dispose)
    SaveData.mark_values_as_unloaded
    Game.load(data)
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    wait_engine
    need(!$PokemonGlobal.equal?(old_global) && pos==expected && @messages.length==count &&
         PaldeaOpeningStarter.current_state($PokemonGlobal)==before,
         "Intro didn't survive a true save/reload")
    flags("gift")
  end

  def self.run
    profile=File.realpath(ENV.fetch("PALDEA_NATIVE_PROFILE"))
    nonce=ENV.fetch("PALDEA_NATIVE_NONCE")
    saves=File.realpath(File.join(profile,"saves"))
    need(File.basename(profile)=="paldea-native-profile" && nonce.match?(/\A[0-9a-f]{24}\z/) &&
         File.dirname(saves).downcase==profile.downcase && Dir.empty?(saves),"Not a throwaway Windows profile")
    {FILE_PATH:File.join(saves,"QA.rxdata"),SAVE_DIR:saves}.each do |name,value|
      SaveData.send(:remove_const,name) if SaveData.const_defined?(name,false)
      SaveData.const_set(name,value.freeze)
    end
    System.define_singleton_method(:data_directory) { saves }
    load "Data/paldea-native-raster.rb"
    Spriteset_Map.prepend(PaldeaApprovedRasterQA)
    load "Data/paldea-native-paldea-opening-starter.rb"
    Object.prepend(AutoClose)
    BattleCreationHelperMethods.singleton_class.prepend(NativeBeachScene)
    @messages=[]
    @battle_trace={starts:0,moves:0,finished:[]}
    rows=File.binread(File.join(profile,"intro.tsv")).lines.map { |s| s.chomp.split("\t") }
    need(rows.count { |r| r.first=="action" }==9 && rows.count { |r| r.first=="touch" }==10 &&
         rows.count { |r| r.first=="save" }==1,"Incomplete verified itinerary")
    SaveData.initialize_bootup_values
    # Adjust only the entry coordinates of this isolated New Game. No story flags, inventory or party fabricated.
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=8027,13,13
    Game.start_new
    $DEBUG=false
    need(pos==[8027,13,13] && $player.party.empty?,"New Game did not begin upstairs with an empty party")
    flags("none")
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    wait_engine
    walked=triggers=loaded=0
    rows.each do |op,*cols|
      File.binwrite(File.join(profile,"stage.txt"),"#{op} #{pos.inspect} #{cols.inspect}")
      case op
      when "walk"
        d,*expected=cols.map { |s| Integer(s,10) }
        motion(d)
        need(pos==expected,"Missed native route waypoint #{expected.inspect}, got #{pos.inspect}")
        walked+=1
      when "action","touch"
        d,mid,x,y,owner,eid,ex,ey=cols.first(8).map { |s| Integer(s,10) }
        label,state=cols.last(2)
        e=$game_map.events[eid]
        dx,dy=DELTA.fetch(d)
        need($game_map.map_id==owner && [$game_player.x+dx,$game_player.y+dy]==[ex,ey] &&
             e && [e.x,e.y]==[ex,ey] && e.name==label && e.trigger==(op=="action" ? 0 : 1),
             "Fixture did not target the deployed event #{label}")
        @choice_prompt={"declined"=>"Quer escolher Quaxly?","partner"=>"Quer escolher Fuecoco?"}[state] if owner==8000 && PaldeaOpeningStarter::ACTORS.include?(label)
        @battle_armed=(label==PaldeaOpeningBeachBattle::NAME)
        if op=="action"
          $game_player.turn_generic(d)
          need($game_player.check_event_trigger_there([0]),"Native interact didn't queue #{label}")
          wait_engine
        else
          motion(d)
        end
        @battle_armed=false
        need(pos==[mid,x,y],"Transfer for #{label} reached #{pos.inspect}, expected #{[mid,x,y].inspect}")
        need(@choice_prompt.nil?,"Native partner offer did not present its choice")
        flags(state)
        triggers+=1
      when "save"
        flags("gift")
        reopen(saves,cols.map { |s| Integer(s,10) })
        loaded+=1
      else
        raise "Unknown fixture step"
      end
    end
    flags("gift")
    verdict=PaldeaOpeningStarter.current_state($PokemonGlobal).fetch("nemona_beach_result")
    native_code=verdict=="win" ? 1 : 2
    finished=@battle_trace.fetch(:finished)
    need(@battle_trace.fetch(:starts)==1 && @battle_trace.fetch(:moves)>0 && finished.size==1 &&
      finished[0].first(2)==[native_code,native_code] &&
      (verdict=="win" ? finished[0][3]==[0] : finished[0][2]==[0]),
      "The live battle did not resolve naturally exactly once: #{finished.inspect}")
    need(@messages==["Fale com sua mãe primeiro.",*[:mom,:gear,:clavell].map { |k| PaldeaOpeningIntro::LINES.fetch(k) },
                     GATE_BLOCKED,*CHOICES.keys,*BEACH_TALK,MOM_GIFT] && walked>30 && triggers==19 && loaded==1 && Dir.children(saves)==["QA.rxdata"],
         "Incomplete native sequence: #{@messages.inspect} #{walked}/#{triggers}/#{loaded}")
    line=[nonce,MARKER,walked,triggers,loaded,@messages.length,verdict,@battle_trace.fetch(:moves)].join("\t")
    File.binwrite("Data/paldea-native-intro-witness.tsv",line+"\n")
    puts "#{MARKER} #{walked} #{triggers} #{loaded} #{verdict}"
  end
end
