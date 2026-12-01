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
        JohtoIlexRoute34Check.need(audit.empty? && args[0].is_a?(String) && args[0].length>0,
           "Prompt nativo de ensino não foi único")
        audit << args[0].length
        return true
      end
      super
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
    need($bag.quantity(:HM01)==1 && GameData::Item.get(:HM01).move==:CUT &&
      pokemon.compatible_with_move?(:CUT) && !pokemon.hasMove?(:CUT) && pokemon.numMoves<4,
      "Item, candidato nativo ou versão da HM não corresponde")
    method=Object.instance_method(:pbUseItemOnPokemon)
    @teaching=true
    taught=pbUseItemOnPokemon(:HM01,pokemon,scene)
    need(taught==true && pokemon.hasMove?(:CUT) && $bag.quantity(:HM01)==1 &&
      @traces[:teaching_prompts].length==1 && Object.instance_method(:pbUseItemOnPokemon)==method,
      "A rotina nativa não ensinou Cut ou consumiu a HM")
  ensure
    @teaching=false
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
    @active=true
    @traces={entry:[],birds:[],rewards:[],exits:[],items:[],teaching_prompts:[]}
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
