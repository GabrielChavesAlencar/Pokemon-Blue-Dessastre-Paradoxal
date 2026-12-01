# Checked source map paths and exact native HM01 reward; not a chase puzzle.
module JohtoIlexCutCheck
  O=JohtoOpeningNativeCheck
  G=JohtoWellGateNativeCheck
  R=JohtoWellRocket0Check
  LF=10.chr.freeze
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  CONDITION="BlueJohtoGoldenrod.intro_complete? == true".freeze
  ENTRY="BlueJohtoGoldenrod.ilex_entrance".freeze
  WOOD="BlueJohtoGoldenrod.woodcutter; BlueJohtoGoldenrod.cut_reward".freeze

  def self.need(ok,msg); O.require!(ok,"Ilex Cut QA: #{msg}"); end
  def self.active?; @active==true; end
  def self.entries; @entries; end
  def self.birds; @birds; end
  def self.wood; @wood; end
  def self.rewards; @rewards; end
  def self.items; @items; end

  module StoryWitness
    def ilex_entrance
      v=super
      JohtoIlexCutCheck.entries << v
      v
    end
    def woodcutter
      v=super
      JohtoIlexCutCheck.wood << v
      v
    end
    def farfetchd(number)
      v=super
      JohtoIlexCutCheck.birds << [number,v]
      v
    end
    def cut_reward
      v=super
      JohtoIlexCutCheck.rewards << v
      v
    end
    def pbReceiveItem(item,quantity=1)
      was=$bag.quantity(item)
      v=super
      JohtoIlexCutCheck.items << [item,quantity,was,$bag.quantity(item),v]
      v
    end
    def pbMessage(text,*args)
      return if JohtoIlexCutCheck.active?
      super
    end
  end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=400 && lines.length==4 && lines[0]=="JOHTO_ILEX_CUT_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,
         "Wire regional inválido")
    ids=O.integers(lines[2],4)
    need(ids.uniq.length==4 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora do fixture regional")
    [lines[1],ids]
  end

  def self.interact(scene,id,at,facing,script,sprite,point)
    ev=$game_map.events.fetch(id)
    need(O.position==at && [ev.x,ev.y]==point && ev.trigger==0 &&
      ev.character_name==sprite && ev.list.map(&:code)==[355,0] &&
      ev.list.first.parameters==[script] && !ev.starting && !pbMapInterpreter.running?,
      "Ator, posição ou vínculo de Ilex divergente")
    $game_player.turn_generic(facing)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"Botão não iniciou ator de Ilex")
    G.finish_event(scene,ev,at)
  end

  def self.check_gate(ev,forest)
    ops=ev.list
    need(ev.trigger==1 && [ev.x,ev.y]==[1,7] && ops.map(&:code)==[111,355,201,0,411,355,0,412,0] &&
      ops.map(&:indent)==[0,1,1,1,0,1,1,0,0] && ops[0].parameters==[12,CONDITION] &&
      ops[1].parameters==[ENTRY] && ops[2].parameters==[0,forest,24,70,4,0] && ops[5].parameters==[ENTRY],
      "Porta não separa acesso repetível e callback real de primeira visita")
  end

  def self.denial(scene,gate,forest,steps)
    ev=$game_map.events.fetch(1)
    check_gate(ev,forest)
    path=O.path_to([1,7],dry:true)
    need(path.length==steps && !BlueJohtoGoldenrod.intro_complete?,"Prova negativa fora da pré-condição")
    path.each { |d| O.step(d); O.on_foot! }
    need(ev.starting && O.position==[gate,1,7],"A soleira não iniciou a porta nativa")
    G.finish_event(scene,ev,[gate,1,7])
  end

  def self.run(cfg,result)
    token,ids=decode_config(File.binread(cfg,401))
    _,a,f,gate=ids
    home=[a,24,20]
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoPilot) && !defined?(BlueJohtoGoldenrod),
      "Configuração fora da base isolada")
    %w[registry regions pilot azalea].each { |name| load "Data/blue-johto-well-#{name}.rb" }
    load "Data/blue-johto-ilex-goldenrod.rb"
    R.keep_stock_battle_audio
    BlueJohtoGoldenrod.singleton_class.prepend(StoryWitness)
    @active=true; @entries=[]; @birds=[]; @wood=[]; @rewards=[]; @items=[]
    O.start_new
    hm=GameData::Item.get(:HM01)
    stock_receipt=Object.instance_method(:pbReceiveItem)
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && Dir.empty?(SaveData::SAVE_DIR) &&
      !$DEBUG && hm.move==:CUT && hm.is_HM? && $bag.quantity(:HM01)==0 && $player.party.empty?,
      "HM01 ou estado inicial não veio da base original")
    need(!File.exist?(BlueJohtoGoldenrod::CUT_REWARD_READY) &&
      !File.symlink?(BlueJohtoGoldenrod::CUT_REWARD_READY),"Marcador inicial indevido")
    saves=$game_system.save_count
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=BlueJohtoPilot.progress
    need(flags.empty?,"Estado regional previamente semeado")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    File.binwrite(PHASE,"ILEX_GATE_WITHOUT_HIVE_OR_RIVAL")
    front=G.cross_native(scene,a,1,[18,22],gate,[9,7],4,8)
    denial(scene,gate,f,8)
    need(@entries==[false] && flags.empty?,"Porta negativa iniciou progresso")
    zero=[*O.position,0,0]
    need(O.dry_walk([gate,2,7])==1 && BlueRegions.award(state,"JOHTO","HIVE"),"Hive anterior fixture inválida")
    File.binwrite(PHASE,"ILEX_GATE_WITH_HIVE_BUT_NO_RIVAL")
    denial(scene,gate,f,1)
    need(@entries==[false,false] && flags.empty? && $bag.quantity(:HM01)==0 &&
      BlueRegions.local_achievements(state,"JOHTO")==["HIVE"],"Hive isolada não deve abrir Ilex")
    badge=[*O.position,1,0]
    need(O.dry_walk([gate,2,7])==1,"Reaproximação da soleira falhou")
    # Declared fixture only: this lane has NOT yet verified the Azalea rival
    # battle; no claim of full route story is made by this quest QA.
    flags["azalea_rival_defeated"]=true
    check_gate($game_map.events.fetch(1),f)
    row={"source"=>gate,"event"=>1,"threshold"=>[1,7],"destination"=>f,"arrival"=>[24,70]}
    transfer=O.cross(scene,row,dry:true)
    need(transfer["steps"]==1 && transfer["touched"]==[gate,1,7] &&
      $game_player.direction==4 && @entries==[false,false,true] &&
      flags=={"azalea_rival_defeated"=>true,"ilex_entered"=>true},"Entrada física ou roteiro de Ilex divergiu")
    inside=[gate,1,*transfer["touched"][1,2],*transfer["arrived"],4,1]
    File.binwrite(PHASE,"ILEX_REAL_STORY_ACTORS")
    wood,f0,f1=[f,24,71],[f,26,59],[f,44,62]
    need(O.dry_walk(wood)==1,"Lenhador não é acessível na aproximação sul")
    interact(scene,2,wood,6,WOOD,"trainer_HIKER",[25,71])
    need(@wood==[true] && @rewards==[false] && @items.empty? &&
      flags["ilex_woodcutter_met"]==true,"Lenhador deu HM antes das duas aves")
    wood_pos=O.position
    need(O.dry_walk(f1)==41,"Trilha ao segundo Farfetch'd mudou")
    interact(scene,4,f1,8,"BlueJohtoGoldenrod.farfetchd(1)","JH_QA_FARFETCHD",[44,61])
    need(@birds==[[1,false]] && !flags.key?("ilex_farfetchd"),"Segunda ave permitiu pular a primeira")
    need(O.dry_walk(f0)==21,"Trilha à primeira ave mudou")
    interact(scene,3,f0,6,"BlueJohtoGoldenrod.farfetchd(0)","JH_QA_FARFETCHD",[27,59])
    need(flags["ilex_farfetchd"]==[0],"Primeira ave não veio da interação autêntica")
    need(O.dry_walk(f1)==21,"Retorno à segunda ave mudou")
    interact(scene,4,f1,8,"BlueJohtoGoldenrod.farfetchd(1)","JH_QA_FARFETCHD",[44,61])
    need(@birds==[[1,false],[0,true],[1,true]] && flags["ilex_farfetchd"]==[0,1] &&
      BlueJohtoGoldenrod.forest_puzzle_complete?,"As duas interações reais não registraram a sequência")
    File.binwrite(PHASE,"ILEX_NATIVE_HM01_RECEIPT")
    need(O.dry_walk(wood)==41,"Regresso ao lenhador mudou")
    interact(scene,2,wood,6,WOOD,"trainer_HIKER",[25,71])
    need(@rewards==[false,false] && @items.empty? && $bag.quantity(:HM01)==0 &&
      !flags.key?("ilex_cut_rewarded"),"Item foi entregue sem marcador validado")
    mode=File::WRONLY|File::CREAT|File::EXCL|File::BINARY
    File.open(BlueJohtoGoldenrod::CUT_REWARD_READY,mode,0600) do |file|
      file.write(BlueJohtoGoldenrod::CUT_REWARD_READY_VALUE)
    end
    interact(scene,2,wood,6,WOOD,"trainer_HIKER",[25,71])
    interact(scene,2,wood,6,WOOD,"trainer_HIKER",[25,71])
    tool_ready=!!$player.get_pokemon_with_move(:CUT)
    need(@wood==[true,false,false,false] && @rewards==[false,false,true,false] &&
      @items==[[:HM01,1,0,1,true]] && $bag.quantity(:HM01)==1 && flags["ilex_cut_rewarded"]==true &&
      !tool_ready && !BlueJohtoAzalea.cut_allowed?(tool_ready) &&
      BlueRegions.field_access(state,"JOHTO","CUT",tool_ready)==:tool &&
      !BlueJohtoGoldenrod.forest_exit(tool_ready) && !flags.key?("ilex_passed") &&
      Object.instance_method(:pbReceiveItem)==stock_receipt,
      "HM01 nativa não entrou uma vez ou posse foi confundida com ferramenta aprendida")
    File.binwrite(PHASE,"ILEX_PHYSICAL_RETURN_AZALEA")
    ret=G.cross_native(scene,f,1,[25,70],gate,[2,7],6,2)
    exit_gate=G.cross_native(scene,gate,2,[10,7],a,[19,22],6,8)
    need(O.position==[a,19,22] && ($player.autosave_steps||0).between?(140,299) &&
      $game_system.save_count==saves && Dir.empty?(SaveData::SAVE_DIR) && $bag.quantity(:HM01)==1,
      "Retorno, recompensa ou saves fugiram do escopo")
    data=[home,front,zero,badge,inside,wood_pos,[1,0,0,1,1,1],[0,0,1,0],[0,1,0,0],
          ret,exit_gate,O.position,[$player.autosave_steps]]
    File.binwrite(result,(["JOHTO_ILEX_CUT_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    @active=false
    scene.dispose if scene
  end
end
