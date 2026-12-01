# Disposable one-room native trial; candle asset changes only after real win.
load "Data/blue-johto-burned-b1f-helper.rb"
module JohtoEcruteakMediumCheck
  O=JohtoOpeningNativeCheck
  H=JohtoEcruteakBurnedVestibuleCheck
  TYPE=:JOHTOIAN_HGSS_MEDIUM
  NAME="Georgina".freeze
  VERSION=91
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  ECR="Data/blue-johto-r36-r37-ecruteak.rb".freeze
  MARK="Data/blue-johto-ecruteak-candle-qa-ready.txt".freeze
  LIT="NPC_HGSS_Medium_Candles".freeze
  UNLIT="NPC_HGSS_Medium".freeze
  LF=10.chr.freeze
  CALL="JohtoEcruteakMediumCheck.challenge".freeze

  def self.need(ok,msg); O.require!(ok,"Georgina QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end
  def self.armed?; @armed==true; end
  def self.outcomes; @outcomes; end
  def self.lit?; !$game_self_switches[[@room,4,"A"]]; end

  def self.challenge
    @calls+=1
    return false unless $game_map.map_id==@room && O.position==[@room,16,39] && lit? &&
        BlueJohtoEcruteak.earned?("PLAIN") && BlueJohtoEcruteak.progress["burned_tower_beasts_awakened"]==true &&
        File.binread(MARK,32)=="JOHTO_GEORGINA_QA_ONLY" &&
        $player.able_pokemon_count>0 && !BattleCreationHelperMethods.skip_battle?
    TrainerBattle.start(TYPE,NAME,VERSION)==true
  end

  module Picker
    def create_battle_scene
      scene=super
      q=JohtoEcruteakMediumCheck
      q.need(q.armed? && scene.is_a?(Battle::Scene) && scene.respond_to?(:pbUpdateSubstituteSprite,true) &&
             scene.respond_to?(:pbForceEndSpeech,true),"Não é cena gráfica nativa ou luta iniciou cedo")
      scene.extend(Controls)
      scene
    end
  end

  module Controls
    def pbStartBattle(battle)
      super
      q=JohtoEcruteakMediumCheck
      tr=Array(battle.opponent).first
      @qa_foes=battle.pbParty(1).compact
      @qa_inputs=0
      ally=battle.pbParty(0).compact
      q.need(tr && battle.singleBattle? && Array(battle.opponent).length==1 &&
        [tr.trainer_type,tr.name,tr.version]==[TYPE,NAME,VERSION] && tr.items.empty? &&
        @qa_foes.map { |p| [p.species,p.level] }==[[:GASTLY,16]]*5 &&
        @qa_foes.all? { |p| !p.item_id && !p.moves.empty? && p.hp==p.totalhp } &&
        ally.map { |p| [p.species,p.level,p.ability_id,p.moves.map(&:id)] }==[[:HAXORUS,100,:MOLDBREAKER,[:DRAGONCLAW]]] &&
        battle.decision==0 && q.lit?,"Tipo, roster ou início não correspondem")
    end
    def pbCommandMenu(*); 0; end
    def pbFightMenu(idx,*)
      q=JohtoEcruteakMediumCheck
      q.phase("ECRUTEAK_GEORGINA_NATIVE_MOVES")
      i=@battle.battlers.fetch(idx).moves.index { |m| m && m.id==:DRAGONCLAW }
      q.need(idx==0 && @qa_inputs<10 && i && (yield i),"Motor recusou ataque real")
      @qa_inputs+=1
    end
    def pbDisplayPausedMessage(text,&animation)
      pbDisplayMessage(text,true,&animation)
    end
    def pbDisplayConfirmMessage(text,*)
      JohtoEcruteakMediumCheck.need(text.include?("Will you switch your Pokémon?"),"Confirmação inesperada")
      false
    end
    def pbEndBattle(result)
      q=JohtoEcruteakMediumCheck
      q.phase("ECRUTEAK_GEORGINA_NATIVE_OUTCOME")
      q.need(q.lit?,"Vela apagou antes do motor concluir")
      q.outcomes << [result,@battle.decision,*@qa_foes.map(&:hp),@qa_inputs]
      super
    end
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(raw.bytesize<=240 && ls.size==4 && ls[0]=="JOHTO_ECR_MEDIUM_CONFIG_V1" &&
         ls[3]=="" && ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],3)
    need(ids.uniq.size==3 && ids.all? { |i| (800...1000).cover?(i) },"IDs fora da fixture")
    [ls[1],ids]
  end

  def self.actor(lit)
    e=$game_map.events.fetch(4)
    expected=lit ? LIT : UNLIT
    need([e.x,e.y,e.direction,e.trigger]==[17,39,4,0] && !e.through && lit? == lit && e.character_name==expected,
         "Ator ou estado de vela mudou")
    if lit
      need(e.list.map(&:code)==[111,123,0,412,0] && e.list[0].parameters==[12,CALL] &&
          e.list[1].parameters==["A",0],"Vela não depende do resultado real")
    else
      need(e.list.map(&:code)==[0],"Vela apagada ainda inicia batalha")
    end
    img=AnimatedBitmap.new("Graphics/Characters/"+expected)
    need([img.width,img.height]==[256,256],"Arte da vela não foi carregada no motor")
    img.dispose
    e
  end

  def self.confirm(scene,ev,stance,combat)
    need(O.position==stance && !ev.starting && !pbMapInterpreter.running?,"Interpretação ocupada")
    $game_player.turn_generic(6)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"A não iniciou Georgina")
    n=@calls
    until_time=System.uptime+(combat ? 55 : 5)
    loop do
      Graphics.update
      Input.update
      scene.update
      break unless ev.starting || pbMapInterpreter.running?
      need(System.uptime<until_time && !$game_temp.player_transferring,"A não encerrou no ponto da treinadora")
    end
    need(@calls==n+1 && O.position==stance && !$game_temp.player_transferring,"Não acionou exatamente o evento físico")
  end

  def self.run(cfg,result)
    token,(city,_tower,room)=decode(File.binread(cfg,241))
    home=[room,16,50]; stance=[room,16,39]; street=[city,25,56]
    phase("ECRUTEAK_GEORGINA_NATIVE_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !$DEBUG,"Spawn fora da revisão")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load ECR
    story=BlueJohtoEcruteak
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Música fora da revisão")
    BattleCreationHelperMethods.singleton_class.prepend(Picker)
    @room=room; @calls=0; @outcomes=[]; @armed=false
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
         ($player.autosave_steps||0)==0 && !$game_switches[96] && !$game_switches[97] &&
         !Input.press?(Input::CTRL) && Dir.empty?(SaveData::SAVE_DIR) &&
         !story.trainers_ready? && File.binread(MARK,32)=="JOHTO_GEORGINA_QA_ONLY" &&
         [$game_map.width,$game_map.height]==[22,55] && $game_map.events.keys.sort==[1,2,3,4],
         "Fixture não isolada, incompleta ou bypass ativo")
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=story.progress
    need(flags.empty? && BlueRegions.award(state,"JOHTO","PLAIN"),"Contexto regional incompatível")
    flags.merge!("ecruteak_visited"=>true,"burned_tower_entered"=>true,"burned_tower_rival_defeated"=>true,
                 "burned_tower_beasts_awakened"=>true)
    old=flags.dup; badges=$player.badges.dup; bag=Marshal.dump($bag)
    switches=Marshal.dump($game_switches); cash=$player.money
    distance=$stats.distance_walked; wins=$stats.trainer_battles_won
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    legs=[O.dry_walk(stance)]
    $game_player.update
    need(!$game_player.instance_variable_get(:@moved_this_frame),"Passo antigo ainda presente")
    need(!$game_player.passable?(16,39,8) && !$game_player.passable?(16,39,6),"Entrou em outra ala")

    phase("ECRUTEAK_GEORGINA_REFUSE_NO_PARTY")
    confirm(scene,actor(true),stance,false)
    need(@calls==1 && @outcomes.empty? && lit? && $stats.trainer_battles_won==wins,
         "Sem time já venceu ou apagou vela")
    denial=[*O.position,@outcomes.size,(lit? ? 0 : 1)]

    phase("ECRUTEAK_GEORGINA_NATIVE_BATTLE")
    ally=Pokemon.new(:HAXORUS,100)
    ally.ability_index=6 # Exact stock hidden slot already verified by Silver.
    ally.moves.clear
    ally.learn_move(:DRAGONCLAW)
    $player.party.replace([ally])
    need(ally.ability_id==:MOLDBREAKER && ally.hp==ally.totalhp && $player.able_pokemon_count==1 &&
         !BattleCreationHelperMethods.skip_battle?,"Time sintético não pode lutar")
    @armed=true
    confirm(scene,actor(true),stance,true)
    @armed=false
    b=@outcomes.fetch(0)
    need(@calls==2 && @outcomes.length==1 && b.take(7)==[1,1,0,0,0,0,0] &&
        (5..10).cover?(b[7]) && $stats.trainer_battles_won==wins+1 && pbGet(1)==1 && !lit?,
        "Motor não produziu cinco KOs antes de apagar a vela")

    phase("ECRUTEAK_GEORGINA_CANDLE_AND_RETURN")
    $game_map.refresh
    e=actor(false)
    $game_player.turn_generic(6)
    $game_player.check_event_trigger_there([0]) # Native detection can return true for a non-starting empty page.
    need(!e.starting && !pbMapInterpreter.running? && @calls==2 && @outcomes.length==1,"Reabriu batalha após a vitória")
    candle=[*O.position,@outcomes.size,(lit? ? 0 : 1)]
    legs<<O.dry_walk(home)
    legs<<H.step_check(2,[room,16,51])
    H.interpret_without_transfer($game_map.events.fetch(2))
    out=O.cross(scene,{"source"=>room,"event"=>1,"threshold"=>[16,53],"destination"=>city,"arrival"=>[25,56]},dry:true)
    legs<<out["steps"]
    audit=O.autosave_audit
    need(O.position==street && legs==[11,11,1,2] &&
         [audit[:steps],audit[:walk],$stats.distance_walked-distance,$player.autosave_steps]==[25]*4 &&
         [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]],"Saída ou passos divergiram")
    need(flags==old && !story.fog_earned? && !story.surf_allowed?(true) && !story.trainers_ready? &&
         $player.badges==badges && $player.money>=cash && Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
         $game_self_switches.instance_variable_get(:@data)=={[room,4,"A"]=>true} &&
         Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==audit[:save_count],"Mudou prêmios, estado ou save")
    data=[home,legs,denial,b,candle,[*out["touched"],*out["arrived"]],
          [audit[:steps],audit[:walk],@outcomes.length,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_ECR_MEDIUM_RESULT_V1",token]+data.map { |p| p.join(",") }).join(LF)+LF)
  ensure
    @armed=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
