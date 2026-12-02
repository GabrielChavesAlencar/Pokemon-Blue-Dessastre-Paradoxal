# Genuine first Jasmine battle: native geometry, original callback and input-only control.
load "Data/blue-johto-lighthouse-2f-v57-verified.rb"
module JohtoOlivineJasmineBattleCheck
  Q=JohtoOlivineLighthouse2FCleanCheck
  O=Q::O
  LF=Q::LF
  SCRIPT="Data/blue-johto-olivine-jasmine-qa.rb".freeze
  CALL="JohtoOlivineJasmineBattleCheck.native_gate".freeze
  ACTION="JohtoOlivineJasmineBattleCheck.native_jasmine".freeze
  CURE="olivine_ampharos_healed".freeze
  ENTERED="olivine_gym_entered".freeze
  OPEN="Ginasio de Olivine: Jasmine esta pronta para batalhar.".freeze
  WIN="olivine_jasmine_defeated".freeze
  TYPE=:BLUE_JOHTO_JASMINE
  STOCK=:JOHTOIAN_HGSS_JASMINE
  NAME="Jasmine".freeze
  PRE="Jasmine: precisamos terminar o tratamento de Ampharos primeiro.".freeze
  AWARD="Jasmine: parabens! Voce conquistou a Mineral Badge de Johto.".freeze
  REPEAT="Jasmine: voce ja recebeu a Mineral Badge de Johto!".freeze
  MSG=[PRE,OPEN,AWARD,REPEAT].freeze
  def self.need(ok,msg); O.require!(ok,"Jasmine nativa QA: #{msg}"); end
  def self.messages; @messages; end
  module StoryUI
    def pbMessage(msg,*args)
      q=JohtoOlivineJasmineBattleCheck
      q.need(args.empty? && msg==q::MSG[q.messages.size],"Mensagem não vem da fonte original")
      q.messages<<msg
      nil
    end
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_OLIVINE_JASMINE_BATTLE_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],2)
    need(ids.uniq.size==2 && ids.all? { |i| (800...1000).cover?(i) },"Mapas fora de QA")
    [ls[1],ids]
  end

  def self.native_gate
    i=pbMapInterpreter
    need(O.position==[@city,12,12] && i.running? && i.instance_variable_get(:@event_id)==1 &&
         @checks==[0] && @messages==[PRE],"Entrada fora da soleira nativa")
    need(@j.ampharos_healed? && @j.earned?("STORM") && !@j.progress.key?(ENTERED),
         "Pré-condições não vêm das provas anteriores")
    result=@original.call
    need(result==true && @j.progress=={CURE=>true,ENTERED=>true} && @messages==[PRE,OPEN],
         "Guarda original não abriu a primeira entrada")
    @checks<<1
    result
  end

  def self.armed?; @armed && @fighting; end
  def self.note_scene; @scenes+=1; end
  def self.outcomes; @outcomes; end
  def self.phase(name); Q.phase(name); end
  def self.before_win?
    @checks==[0,1] && @messages==[PRE,OPEN] && !@j.mineral_earned? && !@j.progress.key?(WIN)
  end

  def self.native_jasmine
    i=pbMapInterpreter
    need(@armed && O.position==@stand && $game_player.direction==8 && i.running? &&
         i.instance_variable_get(:@event_id)==2 && @j.ampharos_healed? && @j.earned?("STORM") &&
         @j.progress[ENTERED]==true && @j.trainers_ready? &&
         !BattleCreationHelperMethods.skip_battle?,"Jasmine fora da ação/estado")
    first=@checks==[0,1]
    need(first ? before_win? && @fighting : @checks==[0,1,1] && @j.mineral_earned? && !@fighting,
         "Combate ou repetição fora de ordem")
    result=@challenge.call
    need(result==first && @messages==MSG.take(first ? 3 : 4),"Roteiro original divergiu")
    @checks<<(result ? 1 : 0)
  end

  def self.run(cfg,out)
    token,(c,r)=decode(File.binread(cfg,221)); @city=c; home=[c,12,13]; @stand=[r,6,6]
    phase("OLIVINE_JASMINE_NATIVE_BOTH_PREREQUISITES_ENTRY")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoJasmine) && !$DEBUG,"Início fora de QA")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load SCRIPT
    @j=BlueJohtoJasmine
    @original=@j.method(:gym_entrance); @challenge=@j.method(:jasmine)
    award=BlueRegions.method(:award); start=TrainerBattle.method(:start)
    ready=@j.const_get(:TRAINERS_READY,false); ready_value=@j.const_get(:TRAINERS_READY_VALUE,false)
    need([@original,@challenge].all? { |m| m.owner==@j.singleton_class && m.receiver.equal?(@j) &&
      m.parameters.empty? && File.realpath(m.source_location.first)==File.realpath(SCRIPT) } &&
      ready=="Data/blue-johto-jasmine-ready.txt" && !File.symlink?(ready) && File.binread(ready)==ready_value &&
      @j.const_get(:GYM_TRAINER,false)==TYPE && @j.trainers_ready?,"Fonte ou backend divergente")
    @j.singleton_class.prepend(StoryUI)
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
      !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Música divergente")
    BattleCreationHelperMethods.singleton_class.prepend(Picker)
    @messages=[]; @checks=[]; @outcomes=[]; @scenes=0; @fighting=false; @armed=false
    native_starts=0; awards=0
    hook=TracePoint.new(:call) do |p|
      if p.self.equal?(TrainerBattle) && p.method_id==:start
        need(armed? && before_win? && native_starts==0,"Combate adiantado/duplicado")
        native_starts+=1
      elsif p.self.equal?(BlueRegions) && p.method_id==:award
        need(armed? && before_win? && native_starts==1 && @outcomes.size==1 &&
             @outcomes[0].take(5)==[1,1,0,0,0] && awards==0,"Insígnia não veio dos três KOs nativos")
        awards+=1
      end
    end
    O.start_new
    factory=$map_factory; check_map(c,false,factory)
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
      ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) &&
      !$game_switches[96] && !$game_switches[97] && !Input.press?(Input::CTRL),"Novo jogo não isolado")
    type=GameData::TrainerType.get(TYPE); native=GameData::TrainerType.get(STOCK)
    need([type.base_money,type.skill_level,type.gender]==[30,100,1] &&
         [native.base_money,native.skill_level,native.gender]==[30,100,1],"Alias de Jasmine divergiu")
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    flags=@j.progress
    need(flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Estado frio inválido")
    flags[CURE]=true # Certified V66 output only.
    need(BlueRegions.award(state,"JOHTO","STORM") && @j.ampharos_healed? &&
      !flags.key?(ENTERED) && !@j.mineral_earned?,"Ausência dos dois recibos anteriores")
    native_badge=$player.badges.dup; bag=Marshal.dump($bag); switches=Marshal.dump($game_switches)
    cash=$player.money; gains=$stats.battle_money_gained; wins=$stats.trainer_battles_won
    dist=$stats.distance_walked; bumps=$stats.bump_count; surf=$stats.surf_count; wet=$stats.distance_surfed
    ally=Pokemon.new(:HAXORUS,100)
    ally.ability_index=6; ally.moves.clear; ally.learn_move(:EARTHQUAKE)
    $player.party.replace([ally])
    need(ally.ability_id==:MOLDBREAKER && ally.hp==ally.totalhp && ally.moves.map(&:id)==[:EARTHQUAKE] &&
         ally.attack>=210 && $player.able_pokemon_count==1 && !BattleCreationHelperMethods.skip_battle?,
         "Aliado nativo inapto para o teste")
    hook.enable
    pre=Marshal.dump(state)
    need(@challenge.call==false && @messages==[PRE] && Marshal.dump(state)==pre &&
         native_starts==0 && awards==0,"Callback permitiu combate antes de entrar")
    @checks<<0
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    enter_row=enter(scene,c,r); legs=[enter_row["steps"]]; check_map(r,true,factory)
    need(flags=={CURE=>true,ENTERED=>true} && @checks==[0,1] && @messages==[PRE,OPEN],
         "Primeira entrada original não foi confirmada")

    phase("OLIVINE_JASMINE_NATIVE_CENTRAL_AISLE")
    legs<<O.dry_walk([r,6,23]); first=O.position
    legs<<O.dry_walk([r,6,15]); second=O.position
    legs<<O.dry_walk(@stand)
    actor=$game_map.events.fetch(2)
    need([actor.x,actor.y,actor.trigger,actor.character_name]==[6,5,0,"NPC_HGSS_Jasmine"] &&
         !actor.through && actor.list.map(&:code)==[355,0] && actor.list.first.parameters==[ACTION] &&
         before_win? && native_starts==0 && awards==0,"Ator ou corredor mudou")
    art=AnimatedBitmap.new("Graphics/Trainers/BLUE_JOHTO_JASMINE")
    need([art.width,art.height]==[160,160],"Retrato stock não carregou")
    art.dispose

    phase("OLIVINE_JASMINE_NATIVE_HGSS33_BATTLE")
    @fighting=true
    talk(actor)
    @fighting=false
    result=@outcomes[0]; pay=$player.money-cash; gained=$stats.battle_money_gained-gains
    count=$stats.trainer_battles_won-wins
    expected={CURE=>true,ENTERED=>true,WIN=>true}
    got=BlueRegions.local_achievements(state,"JOHTO").sort
    need(@scenes==1 && @outcomes.size==1 && result.take(5)==[1,1,0,0,0] &&
         (3..8).cover?(result[5]) && native_starts==1 && count==1 && pbGet(1)==1 &&
         pay==1050 && gained==1050,"Batalha nativa/pagamento: #{@outcomes.inspect}; #{pay}/#{gained}")
    need(@checks==[0,1,1] && awards==1 && @j.mineral_earned? && flags==expected &&
         got==["MINERAL","STORM"],"Insígnia/flags: #{awards} #{got.inspect} #{flags.keys.inspect}")
    phase("OLIVINE_JASMINE_NATIVE_MINERAL_ONCE_AND_RETURN")
    after=Marshal.dump(state)
    talk(actor)
    need(@checks==[0,1,1,0] && @messages==MSG && native_starts==1 && awards==1 &&
         Marshal.dump(state)==after && @outcomes.size==1 && @scenes==1 &&
         $stats.trainer_battles_won-wins==1 && $player.money-cash==1050,"Repetição duplicou etapa")
    leave=Q.cross(scene,r,1,[6,27],c,[12,13],2); legs<<leave["steps"]; check_map(c,false,factory)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[1,3,8,9,21] && stats==[42,42,0,0,0] && O.position==home &&
      $PokemonGlobal.blue_regions.equal?(state) && Marshal.dump(state)==after &&
      $player.autosave_steps==42 && $stats.distance_walked-dist==42 && $stats.bump_count==bumps &&
      $stats.surf_count==surf && $stats.distance_surfed==wet && audit[:landings].empty? &&
      $player.badges==native_badge && Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
      $game_system.save_count==audit[:save_count] && BlueRegions.method(:award)==award &&
      TrainerBattle.method(:start)==start && File.binread(ready)==ready_value && !$game_temp.player_transferring,
      "Retorno ou escopo divergente")
    rows=[home,legs,enter_row["touched"]+enter_row["arrived"],first+second,[*@stand,8,6,5],
          @checks,result,[@scenes,native_starts,pay,gained,count,awards,@messages.size],
          [1,1,1,1,1,0],leave["touched"]+leave["arrived"],stats]
    File.binwrite(out,(["JOHTO_OLIVINE_JASMINE_BATTLE_RESULT_V1",token]+rows.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    hook.disable if hook && hook.enabled?
    @armed=false; @fighting=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
load "Data/blue-johto-olivine-jasmine-battle-scene.rb"
