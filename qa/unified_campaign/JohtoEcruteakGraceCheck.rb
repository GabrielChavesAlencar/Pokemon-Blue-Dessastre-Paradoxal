# Disposable one-room native Grace trial; prior Georgina callback remains staged.
load "Data/blue-johto-ecruteak-previous-medium.rb"
module JohtoEcruteakGraceCheck
  O=JohtoOpeningNativeCheck
  H=JohtoEcruteakBurnedVestibuleCheck
  TYPE=:JOHTOIAN_HGSS_MEDIUM
  NAME="Grace".freeze
  VERSION=91
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  ECR="Data/blue-johto-r36-r37-ecruteak.rb".freeze
  MARK="Data/blue-johto-ecruteak-grace-qa-ready.txt".freeze
  LIT="NPC_HGSS_Medium_Candles".freeze
  UNLIT="NPC_HGSS_Medium".freeze
  LF=10.chr.freeze
  CALL="JohtoEcruteakGraceCheck.challenge".freeze

  def self.need(ok,msg); O.require!(ok,"Grace QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end
  def self.armed?; @armed==true; end
  def self.outcomes; @outcomes; end
  def self.note_scene; @native_scenes+=1; end
  def self.lit?(id=5); !$game_self_switches[[@room,id,"A"]]; end

  def self.challenge
    @calls+=1
    return false unless $game_map.map_id==@room && O.position==[@room,19,31] && lit? && !lit?(4) &&
        BlueJohtoEcruteak.earned?("PLAIN") && BlueJohtoEcruteak.progress["burned_tower_beasts_awakened"]==true &&
        File.binread(MARK,32)=="JOHTO_GRACE_QA_ONLY" &&
        $player.able_pokemon_count>0 && !BattleCreationHelperMethods.skip_battle?
    TrainerBattle.start(TYPE,NAME,VERSION)==true
  end

  module Picker
    def create_battle_scene
      scene=super
      q=JohtoEcruteakGraceCheck
      q.note_scene
      return scene unless q.armed?
      q.need(scene.is_a?(Battle::Scene) && scene.respond_to?(:pbUpdateSubstituteSprite,true) &&
             scene.respond_to?(:pbForceEndSpeech,true),"Não é cena gráfica nativa ou luta iniciou cedo")
      scene.extend(Controls)
      scene
    end
  end

  module Controls
    def pbStartBattle(battle)
      super
      q=JohtoEcruteakGraceCheck
      tr=Array(battle.opponent).first
      @qa_foes=battle.pbParty(1).compact
      @qa_inputs=0
      ally=battle.pbParty(0).compact
      q.need(tr && battle.singleBattle? && Array(battle.opponent).length==1 &&
        [tr.trainer_type,tr.name,tr.version]==[TYPE,NAME,VERSION] && tr.items.empty? &&
        @qa_foes.map { |p| [p.species,p.level] }==[[:HAUNTER,20]]*2 &&
        @qa_foes.all? { |p| !p.item_id && !p.moves.empty? && p.hp==p.totalhp } &&
        ally.map { |p| [p.species,p.level,p.ability_id,p.moves.map(&:id)] }==[[:HAXORUS,100,:MOLDBREAKER,[:DRAGONCLAW]]] &&
        battle.decision==0 && q.lit?,"Tipo, roster ou início não correspondem")
    end
    def pbCommandMenu(*); 0; end
    def pbFightMenu(idx,*)
      q=JohtoEcruteakGraceCheck
      q.phase("ECRUTEAK_GRACE_NATIVE_MOVES")
      i=@battle.battlers.fetch(idx).moves.index { |m| m && m.id==:DRAGONCLAW }
      q.need(idx==0 && @qa_inputs<6 && i && (yield i),"Motor recusou ataque real")
      @qa_inputs+=1
    end
    def pbDisplayPausedMessage(text,&animation)
      pbDisplayMessage(text,true,&animation)
    end
    def pbDisplayConfirmMessage(text,*)
      JohtoEcruteakGraceCheck.need(text.include?("Will you switch your Pokémon?"),"Confirmação inesperada")
      false
    end
    def pbEndBattle(result)
      q=JohtoEcruteakGraceCheck
      q.phase("ECRUTEAK_GRACE_NATIVE_OUTCOME")
      q.need(q.lit?,"Vela apagou antes do motor concluir")
      q.outcomes << [result,@battle.decision,*@qa_foes.map(&:hp),@qa_inputs]
      super
    end
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(raw.bytesize<=240 && ls.size==4 && ls[0]=="JOHTO_ECR_GRACE_CONFIG_V1" &&
         ls[3]=="" && ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],3)
    need(ids.uniq.size==3 && ids.all? { |i| (800...1000).cover?(i) },"IDs fora da fixture")
    [ls[1],ids]
  end

  def self.actor(lit)
    e=$game_map.events.fetch(5)
    expected=lit ? LIT : UNLIT
    need([e.x,e.y,e.direction,e.trigger]==[19,30,4,0] && !e.through && lit? == lit && e.character_name==expected,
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
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"A não iniciou Grace")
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
    home=[room,16,39]; stance=[room,19,31]; foyer=[room,16,50]; street=[city,25,56]
    phase("ECRUTEAK_GRACE_NATIVE_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !$DEBUG,"Spawn fora da revisão")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load ECR
    story=BlueJohtoEcruteak
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Música fora da revisão")
    BattleCreationHelperMethods.singleton_class.prepend(Picker)
    @room=room; @calls=0; @outcomes=[]; @native_scenes=0; @armed=false
    JohtoEcruteakMediumCheck.instance_variable_set(:@room,room)
    JohtoEcruteakMediumCheck.instance_variable_set(:@calls,0)
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
         ($player.autosave_steps||0)==0 && !$game_switches[96] && !$game_switches[97] &&
         !Input.press?(Input::CTRL) && Dir.empty?(SaveData::SAVE_DIR) &&
         !story.trainers_ready? && File.binread(MARK,32)=="JOHTO_GRACE_QA_ONLY" &&
         [$game_map.width,$game_map.height]==[22,55] && $game_map.events.keys.sort==[1,2,3,4,5] &&
         File.binread(JohtoEcruteakMediumCheck::MARK,32)=="JOHTO_GEORGINA_QA_ONLY",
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
    need((2..8).step(2).reject { |d| d==4 }.none? { |d| $game_player.passable?(19,31,d) },"Entrou em outra ala")

    ally=Pokemon.new(:HAXORUS,100)
    ally.ability_index=6 # Same legal stock specimen as the first candle proof.
    ally.moves.clear
    ally.learn_move(:DRAGONCLAW)
    $player.party.replace([ally])
    need(ally.ability_id==:MOLDBREAKER && ally.hp==ally.totalhp && $player.able_pokemon_count==1 &&
         !BattleCreationHelperMethods.skip_battle?,"Time sintético não pode lutar")

    phase("ECRUTEAK_GRACE_REFUSES_BEFORE_FIRST_CANDLE")
    confirm(scene,actor(true),stance,false)
    first=$game_map.events.fetch(4)
    need(@calls==1 && @native_scenes==0 && @outcomes.empty? && lit? && lit?(4) && first.character_name==LIT &&
         first.list[0].parameters==[12,"JohtoEcruteakMediumCheck.challenge"] &&
         JohtoEcruteakMediumCheck.instance_variable_get(:@calls)==0 &&
         $stats.trainer_battles_won==wins && flags==old,"Acesso antecipado alterou as velas")
    denial=[*O.position,@outcomes.size,(lit?(4) ? 0 : 1),(lit? ? 0 : 1)]

    phase("ECRUTEAK_GRACE_NATIVE_BATTLE")
    $game_self_switches[[room,4,"A"]]=true # Exact native V32 prior state only; Grace remains lit.
    $game_map.refresh
    need(!lit?(4) && lit? && first.character_name==UNLIT && first.list.map(&:code)==[0],"Recibo anterior não foi isolado")
    @armed=true
    confirm(scene,actor(true),stance,true)
    @armed=false
    b=@outcomes.fetch(0)
    need(@calls==2 && @native_scenes==1 && @outcomes.length==1 && b.take(4)==[1,1,0,0] &&
        (2..6).cover?(b[4]) && $stats.trainer_battles_won==wins+1 && pbGet(1)==1 && !lit?,
        "Motor não produziu dois KOs antes de apagar a vela")

    phase("ECRUTEAK_GRACE_CANDLE_AND_RETURN")
    $game_map.refresh
    e=actor(false)
    $game_player.turn_generic(8)
    $game_player.check_event_trigger_there([0]) # Native detection can return true for a non-starting empty page.
    need(!e.starting && !pbMapInterpreter.running? && @calls==2 && @native_scenes==1 && @outcomes.length==1,"Reabriu batalha após a vitória")
    candle=[*O.position,@outcomes.size,(lit?(4) ? 0 : 1),(lit? ? 0 : 1)]
    need(first.character_name==UNLIT && JohtoEcruteakMediumCheck.instance_variable_get(:@calls)==0,"Repetiu ou alterou Georgina")
    legs<<O.dry_walk(foyer)
    legs<<H.step_check(2,[room,16,51])
    H.interpret_without_transfer($game_map.events.fetch(2))
    out=O.cross(scene,{"source"=>room,"event"=>1,"threshold"=>[16,53],"destination"=>city,"arrival"=>[25,56]},dry:true)
    legs<<out["steps"]
    audit=O.autosave_audit
    need(O.position==street && legs==[11,22,1,2] &&
         [audit[:steps],audit[:walk],$stats.distance_walked-distance,$player.autosave_steps]==[36]*4 &&
         [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]],"Saída ou passos divergiram")
    need(flags==old && !story.fog_earned? && !story.surf_allowed?(true) && !story.trainers_ready? &&
         $player.badges==badges && $player.money>=cash && Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
         $game_self_switches.instance_variable_get(:@data)=={[room,4,"A"]=>true,[room,5,"A"]=>true} &&
         Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==audit[:save_count],"Mudou prêmios, estado ou save")
    data=[home,legs,denial,b,candle,[*out["touched"],*out["arrived"]],
          [audit[:steps],audit[:walk],@outcomes.length,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_ECR_GRACE_RESULT_V1",token]+data.map { |p| p.join(",") }).join(LF)+LF)
  ensure
    @armed=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
