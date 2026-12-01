# Regional-only proposed guard; story handlers and interpreter are not simulated.
module JohtoWellGateNativeCheck
  O=JohtoOpeningNativeCheck
  STEPS=[16,40,29,1,1,29,29,1,1,14,3,4,14,1,14,3,4,14,14,16].freeze
  ACCESS='BlueJohtoAzalea.earned?(BlueJohtoAzalea::PREVIOUS_BADGE) && BlueJohtoAzalea.progress&.fetch("azalea_kurt_met", false) == true'.freeze
  SOURCE_FILES=%w[registry regions pilot azalea].freeze

  module StoryWitness
    def kurt
      answer=super
      JohtoWellGateNativeCheck.kurt_results << answer
      answer
    end

    def well_entrance
      answer=super
      JohtoWellGateNativeCheck.entrance_results << answer
      answer
    end

    def pbMessage(text,*args)
      if JohtoWellGateNativeCheck.active?
        JohtoWellGateNativeCheck.messages << text.to_s
      else
        super
      end
    end
  end

  def self.active?; @active == true; end
  def self.kurt_results; @kurt_results; end
  def self.entrance_results; @entrance_results; end
  def self.messages; @messages; end
  def self.denied
    O.require!(active?,"Bloqueio fora do ensaio regional")
    @denials += 1
  end

  def self.actor_run(scene, a)
    at=[a,24,20]
    ev=$game_map.events.fetch(2)
    O.require!(O.position==at && [ev.x,ev.y]==[24,19] && ev.trigger==0 &&
               ev.character_name=="NPC_HGSS_Kurt" &&
               ev.list.map(&:code)==[355,0] && ev.list.first.parameters==["BlueJohtoAzalea.kurt"] &&
               !ev.starting && !pbMapInterpreter.running?,
               "Kurt ausente, sem arte nativa ou evento de ação no lugar errado")
    $game_player.turn_generic(8)
    O.require!($game_player.check_event_trigger_there([0]) && ev.starting,
               "O botão de ação não iniciou a conversa com Kurt")
    finish_event(scene, ev, at)
  end

  def self.finish_event(scene, ev, at)
    interpreter=pbMapInterpreter
    interpreter.setup_starting_event
    O.require!(interpreter.running? && interpreter.instance_variable_get(:@event_id)==ev.id,
               "Interpretador não iniciou o evento escolhido")
    deadline=System.uptime+4
    while interpreter.running?
      interpreter.update
      O.require!(!$game_temp.player_transferring && System.uptime<deadline,
                 "Um evento bloqueado/de diálogo pediu transferência ou não terminou")
      Graphics.update
    end
    O.require!(!ev.starting && O.position==at,"Evento mudou a posição ou ficou pendente")
  end

  def self.check_guard(ev, warp)
    ops=ev.list
    O.require!(ops.map(&:code)==[111,355,201,0,411,355,0,412,0] &&
               ops.map(&:indent)==[0,1,1,1,0,1,1,0,0] &&
               ops[0].parameters==[12,ACCESS] &&
               ops[1].parameters==["BlueJohtoAzalea.well_entrance"] &&
               ops[2].parameters==warp &&
               ops[5].parameters==["JohtoWellGateNativeCheck.denied"],
               "A porta não separa a permissão repetível do diálogo de primeira visita")
  end

  def self.deny_trial(scene,a,c,badge,kurt,steps,expected_walk)
    ev=$game_map.events.fetch(1)
    check_guard(ev,[0,c,23,14,2,0])
    O.require!(BlueJohtoAzalea.earned?(BlueJohtoAzalea::PREVIOUS_BADGE)==badge &&
               (BlueJohtoAzalea.progress["azalea_kurt_met"]==true)==kurt &&
               !BlueJohtoAzalea.progress.key?("azalea_well_entered") &&
               !BlueJohtoAzalea.progress.key?("slowpoke_well_cleared") &&
               @entrance_results.empty?,
               "Ensaio negativo não isolou exatamente os pré-requisitos esperados")
    before=@denials
    moves=O.path_to([49,20],dry:true)
    O.require!(moves.length==expected_walk,"Caminhada para o bloqueio mudou")
    moves.each { |dir| O.step(dir); O.on_foot! }
    O.require!(ev.trigger==1 && ev.starting && O.position==[a,49,20],
               "A passagem nativa não iniciou pelo toque")
    finish_event(scene,ev,[a,49,20])
    O.require!(@denials==before+1 && @entrance_results.empty? &&
               !BlueJohtoAzalea.progress.key?("azalea_well_entered"),
               "O bloqueio chamou o roteiro ou não passou pela ramificação negativa")
    steps << moves.length
    [a,49,20,badge ? 1 : 0,kurt ? 1 : 0]
  end

  def self.cross_native(scene, src, n, threshold, dest, arrival, face, steps, guarded: false)
    ev=$game_map.events.fetch(n)
    warp=[0,dest,*arrival,face,0]
    if guarded
      check_guard(ev,warp)
    else
      O.require!(ev.list.map(&:code)==[201,0] && ev.list.first.parameters==warp,
                 "Soleira interna mudou ou executa progresso")
    end
    data={"source"=>src,"event"=>n,"threshold"=>threshold,"destination"=>dest,"arrival"=>arrival}
    actual=O.cross(scene,data,dry:true)
    O.require!(actual["steps"]==steps && actual["touched"]==[src,*threshold] &&
               $game_player.direction==face,"Porta, passos ou direção divergente")
    [src,n,*actual["touched"][1,2],*actual["arrived"],face,steps]
  end

  def self.loop_well(scene,a,c,b,steps)
    into_chamber=cross_native(scene,a,1,[49,20],c,[23,14],2,1,guarded:true)
    steps << 1
    into_floor=cross_native(scene,c,1,[15,16],b,[34,30],8,14)
    steps << 14
    landmark=[b,33,28]
    steps << O.dry_walk(landmark)
    O.require!(O.position==landmark && $game_map.events.keys==[1],
               "Marco ou escopo B1F incorreto")
    out_floor=cross_native(scene,b,1,[34,31],c,[15,17],2,4)
    steps << 4
    out_chamber=cross_native(scene,c,2,[23,13],a,[49,21],2,14)
    steps << 14
    [into_chamber,into_floor,landmark,out_floor,out_chamber]
  end

  def self.run(config,result)
    input=File.binread(config,400).split("\n",-1)
    O.require!(input.length==4 && input[0]=="JOHTO_SLOWPOKE_WELL_STORY_CONFIG_V1" &&
               input[1].match?(/\A[a-f0-9]{24}\z/) && input[3]=="","Wire regional inválido")
    ids=O.integers(input[2],4)
    r,a,c,b=ids
    spawn,edge_r,edge_a=[[r,12,31],[r,0,35],[a,57,27]]
    O.require!(ids.uniq.length==4 && ids.all? { |id| (800...1000).cover?(id) } &&
               [$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==spawn &&
               !defined?(BlueRegions) && !defined?(BlueJohtoPilot) && !defined?(BlueJohtoAzalea),
               "Fixture efêmero inválido ou já contém plugins de integração")
    SOURCE_FILES.each { |name| load "Data/blue-johto-well-#{name}.rb" }
    BlueJohtoAzalea.singleton_class.prepend(StoryWitness)
    @kurt_results=[]; @entrance_results=[]; @messages=[]; @denials=0
    @active=true
    O.start_new
    initial=O.position
    O.require!(initial==spawn && !$DEBUG && !$game_switches[96] && $player.party.empty? &&
               ($player.autosave_steps || 0)==0 && Dir.empty?(SaveData::SAVE_DIR) &&
               $game_map.events.empty? && $PokemonGlobal.blue_regions.nil?,
               "Estado inicial, mapa ou save não está isolado")
    native_badges=$player.badges.dup
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=BlueJohtoPilot.progress
    O.require!(flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,
               "O estado inicial já contém progresso")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    steps=[O.dry_walk(edge_r)]
    west=O.cross_pbs(scene,edge_r,edge_a,4)
    O.require!($game_map.data[49,20,2]==2625 && $game_map.events.keys.sort==[1,2],
               "Arte da escada exterior ou eventos auditados mudaram")
    stance=[a,24,20]
    steps << O.dry_walk(stance)
    actor_run(scene,a)
    O.require!(@kurt_results==[false] && flags.empty? && @messages.length==1,
               "A conversa anterior à Zephyr não deve liberar Kurt")
    checks=[deny_trial(scene,a,c,false,false,steps,29)]

    # Só a insígnia prévia é fixture: não se disputa Falkner neste jogo isolado.
    O.require!(BlueRegions.award(state,"JOHTO","ZEPHYR")==true &&
               BlueRegions.local_achievements(state,"JOHTO")==["ZEPHYR"] &&
               $player.badges==native_badges && flags.empty?,
               "A insígnia sintética não ficou isolada no registro de Johto")
    steps << O.dry_walk([a,49,21])
    checks << deny_trial(scene,a,c,true,false,steps,1)
    steps << O.dry_walk(stance)
    actor_run(scene,a)
    O.require!(@kurt_results==[false,true] && flags=={"azalea_kurt_met"=>true} &&
               @messages.length==2,"O handler real de Kurt não liberou a missão")
    # Somente retira/restaura a pré-condição sintética. Kurt não é semeado.
    synthetic=state.fetch("achievements").delete("JOHTO")
    O.require!(synthetic==["ZEPHYR"],"Insígnia sintética não pôde ser isolada")
    begin
      checks << deny_trial(scene,a,c,false,true,steps,29)
    ensure
      O.require!(BlueRegions.local_achievements(state,"JOHTO").empty?,
                 "O negativo teve uma concessão não esperada")
      state.fetch("achievements")["JOHTO"]=synthetic
    end
    steps << O.dry_walk([a,49,21])
    circuits=loop_well(scene,a,c,b,steps)
    O.require!(@entrance_results==[true] && flags=={"azalea_kurt_met"=>true,"azalea_well_entered"=>true} &&
               @messages.length==3,"Primeira entrada não chamou o handler real uma única vez")
    circuits.concat(loop_well(scene,a,c,b,steps))
    O.require!(@entrance_results==[true,false] && @messages.length==3 && @denials==3 &&
               flags=={"azalea_kurt_met"=>true,"azalea_well_entered"=>true} &&
               BlueRegions.local_achievements(state,"JOHTO")==["ZEPHYR"] && $player.badges==native_badges,
               "Callback de primeira visita interferiu na reentrada ou alterou o progresso")

    steps << O.dry_walk(edge_a)
    east=O.cross_pbs(scene,edge_a,edge_r,6)
    steps << O.dry_walk(spawn)
    audit=O.autosave_audit
    O.require!(steps==STEPS && initial==O.position &&
               [audit[:steps],audit[:walk],audit[:bumps],audit[:landings],audit[:thresholds]]==[250,250,[],[],[]] &&
               $player.autosave_steps==250 && $game_system.save_count==audit[:save_count] &&
               $player.party.empty? && Dir.empty?(SaveData::SAVE_DIR),
               "Rota, callback de passos, equipe ou saves divergiram")
    rows=[initial,west,*checks,*circuits,east,O.position,steps,[audit[:steps]],
          [*@kurt_results.map { |v| v ? 1 : 0 },*@entrance_results.map { |v| v ? 1 : 0 },
           @denials,flags.key?("slowpoke_well_cleared") ? 1 : 0,
           $player.badges==native_badges ? 1 : 0]]
    File.binwrite(result,(["JOHTO_SLOWPOKE_WELL_STORY_RESULT_V1",input[1]]+
                          rows.map { |x| x.join(",") }).join("\n")+"\n")
  ensure
    @active=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end

module JohtoAzaleaApproachNativeCheck
  def self.run(config,result)
    JohtoWellGateNativeCheck.run(config,result)
  end
end
