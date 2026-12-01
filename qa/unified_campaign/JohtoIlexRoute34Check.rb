# Real bag HM, native teaching, source-backed dry exit proposal; no cuttable tree.
module JohtoIlexRoute34Check
  O=JohtoOpeningNativeCheck
  G=JohtoWellGateNativeCheck
  I=JohtoIlexCutCheck
  R=JohtoWellRocket0Check
  LF=10.chr.freeze
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  # Ilex candidate-only proof: obtain and learn the HM. Keep MUI's global
  # compatibility-based field skills intact and use actual learned moves here.
  LEARNED_CUT='$player.pokemon_party.any? { |pkmn| pkmn.hasMove?(:CUT) }'.freeze
  CONDITION=('BlueJohtoGoldenrod.progress.fetch("ilex_cut_rewarded", false) == true && ' +
      "BlueJohtoAzalea.cut_allowed?(#{LEARNED_CUT})").freeze
  EXIT_CALL="BlueJohtoGoldenrod.forest_exit(#{LEARNED_CUT})".freeze


  def self.need(ok,msg); O.require!(ok,"Ilex R34 QA: #{msg}"); end
  def self.active?; @active==true; end
  def self.teaching?; @teaching==true; end
  def self.teaching_target; @teaching_target; end
  def self.teaching_prompt_limit; @teaching_prompt_limit; end
  def self.traces; @traces; end

  module StoryWitness
    def ilex_entrance
      v=super
      JohtoIlexRoute34Check.traces[:entry] << v
      v
    end
    def farfetchd(id)
      v=super
      JohtoIlexRoute34Check.traces[:birds] << [id,v]
      v
    end
    def cut_reward
      v=super
      JohtoIlexRoute34Check.traces[:rewards] << v
      v
    end
    def forest_exit(ready=false)
      v=super
      JohtoIlexRoute34Check.traces[:exits] << [ready,v]
      v
    end
    def pbReceiveItem(item,quantity=1)
      count=$bag.quantity(item)
      v=super
      JohtoIlexRoute34Check.traces[:items] << [item,quantity,count,$bag.quantity(item),v]
      v
    end
    def pbMessage(text,*args)
      return if JohtoIlexRoute34Check.active?
      super
    end
  end

  module TeachingInput
    def pbMessage(*args,&block)
      return if JohtoIlexRoute34Check.teaching?
      super
    end
    def pbConfirmMessage(*args,&block)
      if JohtoIlexRoute34Check.teaching?
        audit=JohtoIlexRoute34Check.traces[:teaching_prompts]
        JohtoIlexRoute34Check.need(audit.length < JohtoIlexRoute34Check.teaching_prompt_limit &&
           args[0].is_a?(String) && !args[0].empty?,"Prompt de HM/replace inesperado")
        audit << args[0].length
        return true
      end
      super
    end
  end

  # Use the original summary screen and legacy PB forget wrapper. This is
  # the same selection its initial slot would get from a single Use press.
  module ForgetChoiceInput
    def pbChooseMoveToForget(move_to_learn)
      return super unless JohtoIlexRoute34Check.teaching?
      selections=JohtoIlexRoute34Check.traces[:forget_selections]
      pok=JohtoIlexRoute34Check.teaching_target
      JohtoIlexRoute34Check.need(pok && @pokemon.equal?(pok) && move_to_learn==:CUT &&
        pok.numMoves==Pokemon::MAX_MOVES && selections.empty? && pok.moves[0].id!=:CUT,
        "Tela nativa de troca retornou outro Pokémon/golpe/capacidade")
      selections << [0,pok.moves[0].id]
      0
    end
  end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=400 && lines.length==4 && lines[0]=="JOHTO_ILEX_ROUTE34_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,
         "Wire regional inválido")
    ids=O.integers(lines[2],6)
    need(ids.uniq.length==6 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora do fixture regional")
    [lines[1],ids]
  end

  def self.check_exit(ev,gate)
    ops=ev.list
    need(ev.trigger==1 && [ev.x,ev.y]==[21,22] && ops.map(&:code)==[111,355,201,0,411,355,0,412,0] &&
      ops.map(&:indent)==[0,1,1,1,0,1,1,0,0] && ops[0].parameters==[12,CONDITION] &&
      ops[1].parameters==[EXIT_CALL] && ops[2].parameters==[0,gate,5,11,8,0] && ops[5].parameters==[EXIT_CALL],
      "A porta não verifica a HM e a ferramenta de verdade")
  end

  def self.learned_cut_user
    $player.pokemon_party.find { |pokemon| pokemon.hasMove?(:CUT) }
  end

  def self.cut_state(pokemon)
    holder=$player.get_pokemon_with_move(:CUT)
    "species=#{pokemon.species}, moves=#{pokemon.moves.map(&:id).join(',')}, " +
      "compatible=#{pokemon.compatible_with_move?(:CUT)}, " +
      "stock_field_skill=#{holder ? holder.species : 'none'}, " +
      "learned=#{pokemon.hasMove?(:CUT)}"
  end

  def self.teach(pokemon,scene)
    count=$bag.quantity(:HM01)
    need(count==1,"Quantidade HM01 antes de ensinar: #{count.inspect}, esperada 1")
    hm=GameData::Item.try_get(:HM01)
    need(hm && hm.id==:HM01,"Catálogo nativo não resolve HM01")
    need(hm.move==:CUT && GameData::Move.try_get(:CUT),
      "Golpe da HM01: #{hm.move.inspect}, esperado :CUT")
    need(hm.is_HM? && hm.is_machine? && !hm.consumed_after_use?,
      "Tipo/reuso nativo de HM01 divergiu: field_use=#{hm.field_use.inspect}, consumível=#{hm.consumed_after_use?}")
    if hm.respond_to?(:is_tera_shard?)
      need(!hm.is_tera_shard?,"HM01 foi classificada incorretamente como Tera Shard")
    end
    need($player.pokemon_party.any? { |p| p.equal?(pokemon) },
      "Alvo de ensino não é membro real da equipe")
    need(pokemon.compatible_with_move?(:CUT),"Alvo não é compatível: #{cut_state(pokemon)}")
    need(!pokemon.hasMove?(:CUT),"Alvo já conhece Cut: #{cut_state(pokemon)}")
    need(pbCheckUseOnPokemon(:HM01,pokemon,scene) && !pokemon.shadowPokemon?,
      "Seleção nativa da HM recusou o alvo: egg=#{pokemon.egg?}, shadow=#{pokemon.shadowPokemon?}, hyper=#{pokemon.hyper_mode}")
    before=pokemon.moves.map(&:id)
    need(pokemon.numMoves==before.length && before.length.between?(0,Pokemon::MAX_MOVES),
      "Slots reais do alvo incoerentes: #{cut_state(pokemon)}, numMoves=#{pokemon.numMoves}")
    replacing=(before.length==Pokemon::MAX_MOVES)
    @teaching_target=pokemon
    @teaching_prompt_limit=replacing ? 2 : 1
    @teaching=true
    methods=[:pbUseItemOnPokemon,:pbLearnMove,:pbForgetMove].map { |name| Object.instance_method(name) }
    taught=pbUseItemOnPokemon(:HM01,pokemon,scene)
    after=pokemon.moves.map(&:id)
    expected=replacing ? [:CUT,*before.drop(1)] : [*before,:CUT]
    chosen=replacing ? [[0,before[0]]] : []
    need(taught==true && pokemon.hasMove?(:CUT) && after==expected,
      "O ensino nativo não selecionou/inseriu Cut corretamente: antes=#{before.inspect}; depois=#{after.inspect}; resultado=#{taught.inspect}")
    need($bag.quantity(:HM01)==1,"O ensino nativo consumiu ou duplicou a HM01")
    need(@traces[:teaching_prompts].length==@teaching_prompt_limit &&
      @traces[:forget_selections]==chosen &&
      [:pbUseItemOnPokemon,:pbLearnMove,:pbForgetMove].map { |name| Object.instance_method(name) }==methods,
      "A interação real de ensino não preservou o fluxo de máquina: replace=#{replacing}, slots=#{before.length}, escolhas=#{@traces[:forget_selections].inspect}, prompts=#{@traces[:teaching_prompts].length}")
  ensure
    @teaching=false
    @teaching_target=nil
    @teaching_prompt_limit=nil
  end


  def self.run(cfg,result)
    token,ids=decode_config(File.binread(cfg,401))
    _,_,f,south,route,gate=ids
    start=[south,9,7]
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==start &&
      !defined?(BlueRegions) && !defined?(BlueJohtoGoldenrod),"Start fora do fixture")
    %w[registry regions pilot azalea].each { |name| load "Data/blue-johto-well-#{name}.rb" }
    load "Data/blue-johto-ilex-goldenrod.rb"
    R.keep_stock_battle_audio
    BlueJohtoGoldenrod.singleton_class.prepend(StoryWitness)
    Object.prepend(TeachingInput)
    PokemonSummary_Scene.prepend(ForgetChoiceInput)
    @active=true
    @traces={entry:[],birds:[],rewards:[],exits:[],items:[],teaching_prompts:[],forget_selections:[]}
    O.start_new
    need(O.position==start && $PokemonGlobal.blue_regions.nil? && Dir.empty?(SaveData::SAVE_DIR) &&
      ($player.autosave_steps||0)==0 && !$DEBUG && $bag.quantity(:HM01)==0 &&
      $player.party.empty?,"Novo jogo não está isolado")
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=BlueJohtoPilot.progress
    need(flags.empty? && BlueRegions.award(state,"JOHTO","HIVE"),"Hive anterior fixture inválida")
    # Azalea rival not covered by this regional proof.
    flags["azalea_rival_defeated"]=true
    learner=Pokemon.new(:BULBASAUR,5)
    $player.party.replace([learner])
    # Reproduce the exact distinction that blocked previous V9: Decades'
    # MUI skill lookup sees compatibility BEFORE a battle move is taught.
    need(learner.compatible_with_move?(:CUT) && learner.species_data.has_skill?(:CUT) &&
      $player.get_pokemon_with_move(:CUT).equal?(learner) && !learned_cut_user,
      "Compatibilidade nativa não equivale a Cut aprendido: #{cut_state(learner)}")
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    File.binwrite(PHASE,"R34_REAL_HM_REWARD")
    I.check_gate($game_map.events.fetch(1),f)
    entrance=O.cross(scene,{"source"=>south,"event"=>1,"threshold"=>[1,7],
      "destination"=>f,"arrival"=>[24,70]},dry:true)
    need(entrance["steps"]==8 && @traces[:entry]==[true],"Entrada do sul não foi física")
    wood,f0,f1=[f,24,71],[f,26,59],[f,44,62]
    need(O.dry_walk(wood)==1,"Lenhador não alcançável")
    I.interact(scene,2,wood,6,I::WOOD,"trainer_HIKER",[25,71])
    need(O.dry_walk(f0)==24,"Rota Farfetch'd 0 divergente")
    I.interact(scene,3,f0,6,"BlueJohtoGoldenrod.farfetchd(0)","JH_QA_FARFETCHD",[27,59])
    need(O.dry_walk(f1)==21,"Rota Farfetch'd 1 divergente")
    I.interact(scene,4,f1,8,"BlueJohtoGoldenrod.farfetchd(1)","JH_QA_FARFETCHD",[44,61])
    need(O.dry_walk(wood)==41 && @traces[:birds]==[[0,true],[1,true]] &&
      flags["ilex_farfetchd"]==[0,1] && !flags.key?("ilex_cut_rewarded"),"Missão não veio dos atores nativos")
    mode=File::WRONLY|File::CREAT|File::EXCL|File::BINARY
    File.open(BlueJohtoGoldenrod::CUT_REWARD_READY,mode,0600) { |file| file.write(BlueJohtoGoldenrod::CUT_REWARD_READY_VALUE) }
    I.interact(scene,2,wood,6,I::WOOD,"trainer_HIKER",[25,71])
    need(@traces[:rewards]==[false,true] && @traces[:items]==[[:HM01,1,0,1,true]] &&
      flags["ilex_cut_rewarded"]==true && $bag.quantity(:HM01)==1,"HM01 não foi entregue pela bolsa nativa")

    File.binwrite(PHASE,"R34_NATIVE_REFUSAL_WITHOUT_LEARNED_CUT")
    ev=$game_map.events.fetch(5)
    check_exit(ev,gate)
    denied=O.path_to([21,22],dry:true)
    need(denied.length==190,"Não existe caminho seco original para saída norte")
    denied.each { |d| O.step(d); O.on_foot! }
    need(ev.starting && O.position==[f,21,22],"A saída não iniciou o evento nativo")
    G.finish_event(scene,ev,[f,21,22])
    need(@traces[:exits]==[[false,false]] && !flags.key?("ilex_passed") && !learned_cut_user &&
      $player.get_pokemon_with_move(:CUT).equal?(learner) &&
      BlueRegions.field_access(state,"JOHTO","CUT",!!learned_cut_user)==:tool,
      "HM/compatibilidade sem Cut aprendido abriu a porta QA: #{cut_state(learner)}")
    refused=[*O.position,$bag.quantity(:HM01),0]
    need(O.dry_walk([f,21,23])==1,"Reaproximação do posto norte divergiu")

    File.binwrite(PHASE,"R34_NATIVELY_TEACH_CUT")
    teach(learner,scene)
    need(learned_cut_user.equal?(learner) && $player.get_pokemon_with_move(:CUT).equal?(learner) &&
      BlueJohtoAzalea.cut_allowed?(!!learned_cut_user) && !flags.key?("ilex_passed"),
      "Aprender Cut não foi observado: #{cut_state(learner)}")
    learned=[*O.position,1,1,1]
    File.binwrite(PHASE,"R34_PHYSICAL_GATE_AND_RETURN")
    check_exit($game_map.events.fetch(5),gate)
    touch=O.cross(scene,{"source"=>f,"event"=>5,"threshold"=>[21,22],
      "destination"=>gate,"arrival"=>[5,11]},dry:true)
    need(touch["steps"]==1 && @traces[:exits]==[[false,false],[true,true]] &&
      flags["ilex_passed"]==true && $game_player.direction==8,"Saída real não respeitou Cut aprendido")
    north=[f,5,*touch["touched"][1,2],*touch["arrived"],8,1]
    r34=G.cross_native(scene,gate,1,[5,2],route,[34,28],8,9)
    mark=[route,33,28]
    need(O.dry_walk(mark)==1 && O.position==mark,"O marco no pátio da Rota 34 não foi alcançado a pé")
    back=G.cross_native(scene,route,1,[34,29],gate,[5,3],2,2)
    forest=G.cross_native(scene,gate,2,[5,12],f,[21,23],2,9)
    audit=O.autosave_audit
    need(O.position==[f,21,23] && flags["ilex_passed"]==true &&
      [audit[:steps],audit[:walk],audit[:bumps],audit[:landings],audit[:thresholds]]==[308,308,[],[],[[300,gate]]] &&
      $player.autosave_steps==8 && $game_system.save_count==audit[:save_count]+1 &&
      Dir.children(SaveData::SAVE_DIR)==["Auto 1.rxdata"],"Rota/limiar único de autosave nativo divergente")
    saved=SaveData.read_from_file(O.require_synthetic_file(O.safe_slot_path("Auto 1")))
    need(saved.is_a?(Hash) && saved[:map_factory]&.map&.map_id==gate &&
      saved[:player]&.autosave_steps==0 && saved[:game_system]&.save_count==audit[:save_count]+1,
      "Slot sintético não pertence ao limiar observado")
    data=[start,[0,1],refused,learned,north,r34,mark,back,forest,O.position,[308,300,gate,8]]
    File.binwrite(result,(["JOHTO_ILEX_ROUTE34_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    @active=false
    @teaching=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
