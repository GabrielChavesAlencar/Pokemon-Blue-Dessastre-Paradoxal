# Real stock Battle::Scene, controlled player choices only.
module JohtoR36SudowoodoNativeCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  ORIGINAL="Data/blue-johto-ilex-goldenrod.rb".freeze
  ADAPTER="Data/blue-johto-r36-sudowoodo-adapter.rb".freeze
  LF=10.chr.freeze
  ITEM=:SQUIRTBOTTLE
  FLAG="route36_sudowoodo_cleared".freeze
  SPRITE="Followers/SUDOWOODO".freeze
  RULES={run:[:MACHAMP,80,:BRICKBREAK],loss:[:ACCELGOR,80,:FINALGAMBIT],
         ko:[:MACHAMP,80,:BRICKBREAK]}.freeze

  def self.need(ok,msg); O.require!(ok,"Sudowoodo native QA: #{msg}"); end
  def self.phase(s); File.binwrite(PHASE,s); end
  def self.active?; @active==true; end
  def self.mode; @mode; end
  def self.battles; @battles; end
  def self.results; @results; end
  def self.messages; @messages; end

  module StoryWitness
    def sudowoodo
      q=JohtoR36SudowoodoNativeCheck
      result=super
      q.results << [result,progress[FLAG]==true] if q.active?
      result
    end
    def pbMessage(text,*args)
      q=JohtoR36SudowoodoNativeCheck
      return super unless q.active?
      q.need(args.empty?,"Menu regional inesperado")
      q.messages << text.to_s
      nil
    end
  end

  module Picker
    def create_battle_scene
      scene=super
      q=JohtoR36SudowoodoNativeCheck
      return scene unless q.active?
      q.need(q.mode && scene.is_a?(Battle::Scene) && scene.respond_to?(:pbUpdateSubstituteSprite,true) &&
             scene.respond_to?(:pbForceEndSpeech,true),"Cena fora do encontro Sudowoodo/DBK pinado")
      scene.extend(Controls)
      scene
    end
  end

  module Controls
    def pbStartBattle(battle)
      super
      q=JohtoR36SudowoodoNativeCheck
      q.phase("R36_SUDOWOODO_NATIVE_STOCK_SCENE")
      @qa_foe=battle.pbParty(1).compact.fetch(0)
      @qa_ally=battle.pbParty(0).compact.fetch(0)
      @qa_choices=0
      @qa_moves=0
      s,l,m=RULES.fetch(q.mode)
      q.need(battle.wildBattle? && battle.singleBattle? && Array(battle.opponent).empty? &&
             battle.pbParty(1).compact.size==1 && battle.pbParty(0).compact.size==1 &&
             [@qa_foe.species,@qa_foe.level,@qa_foe.hp]==[:SUDOWOODO,20,@qa_foe.totalhp] &&
             [@qa_ally.species,@qa_ally.level,@qa_ally.moves.map(&:id)]==[s,l,[m]] &&
             @qa_ally.hp==(q.mode==:loss ? 1 : @qa_ally.totalhp) &&
             battle.decision==0 && !BlueJohtoGoldenrod.progress.key?(FLAG),"Combate nativo não tem equipes/HP esperados")
    end
    def pbCommandMenu(*)
      q=JohtoR36SudowoodoNativeCheck
      q.phase("R36_SUDOWOODO_NATIVE_STOCK_COMMAND")
      @qa_choices+=1
      q.need(@qa_choices<=10,"Motor não resolveu escolhas de entrada")
      q.mode==:run ? 3 : 0
    end
    def pbFightMenu(index,*)
      q=JohtoR36SudowoodoNativeCheck
      move=@battle.battlers.fetch(index).moves.index { |m| m && m.id==RULES.fetch(q.mode)[2] }
      q.need(index==0 && q.mode!=:run && move && (yield move),"Motor não aceitou golpe real selecionado")
      @qa_moves+=1
    end
    def pbDisplayPausedMessage(text,&animation)
      pbDisplayMessage(text,true,&animation)
    end
    def pbDisplayConfirmMessage(text,*)
      JohtoR36SudowoodoNativeCheck.need(false,"Caixa de confirmação inesperada: #{text}")
    end
    def pbEndBattle(result)
      q=JohtoR36SudowoodoNativeCheck
      q.phase("R36_SUDOWOODO_NATIVE_STOCK_OUTCOME")
      q.need(!BlueJohtoGoldenrod.progress.key?(FLAG),"Marcador apareceu antes da decisão nativa")
      q.battles << [result,@battle.decision,@qa_foe.hp,@qa_ally.hp,@qa_choices,@qa_moves]
      super
    end
  end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=240 && lines.length==4 && lines[0]=="JOHTO_R36_SUDOWOODO_NATIVE_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,"Wire inválido")
    id=O.integers(lines[2],1).first
    need((800...1000).cover?(id),"ID fora do fixture")
    [lines[1],id]
  end

  def self.mark(rel,value)
    mode=File::WRONLY|File::CREAT|File::EXCL|File::BINARY
    File.open(rel,mode,0600) { |f| f.write(value) }
  end

  def self.open?(r36)
    $game_self_switches[[r36,1,"A"]]==true
  end

  def self.touch(scene,at,expected)
    map=at[0]
    ev=$game_map.events.fetch(1)
    need(O.position==at && [ev.x,ev.y]==[36,9] && ev.trigger==0 && !ev.through && !open?(map) &&
         ev.character_name==SPRITE && ev.list.map(&:code)==[111,123,0,412,0] &&
         ev.list[0].parameters==[12,"BlueJohtoGoldenrod.sudowoodo"] && ev.list[1].parameters==["A",0] &&
         !ev.starting && !pbMapInterpreter.running? && !$game_player.passable?(35,9,6),"Árvore já liberada ou bind incorreto")
    @messages.clear
    n=@results.length
    $game_player.turn_generic(6)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"Botão não selecionou ator")
    deadline=System.uptime+32
    loop do
      Graphics.update
      Input.update
      scene.update
      break unless ev.starting || pbMapInterpreter.running?
      need(System.uptime<deadline && !$game_temp.player_transferring,"Evento não concluiu")
    end
    scene.updateMaps
    need(O.position==at && @results.length==n+1 && @results.last==[expected,expected] &&
         open?(map)==expected && $game_player.passable?(35,9,6)==expected &&
         !pbMapInterpreter.running? && !$game_temp.player_transferring,"Resultado/colisão não reflete o callback exato")
  end

  # Deliberate steps: the generic door planner excludes all event coordinates,
  # including the now blank through page in the middle of this lane.
  def self.walk_open_lane(map,dir)
    xs={6=>[35,36,37],4=>[37,36,35]}.fetch(dir)
    xs.each_cons(2) do |from,to|
      O.on_foot!
      need(O.position==[map,from,9] && $game_player.passable?(from,9,dir),"Faixa sul bloqueada em #{from},9")
      O.step(dir)
      need(O.position==[map,to,9],"Motor não caminhou pela faixa sul, esperado #{to},9")
    end
    O.on_foot!
    2
  end

  def self.party_for(mode)
    s,l,m=RULES.fetch(mode)
    p=Pokemon.new(s,l)
    p.moves.clear
    p.learn_move(m)
    p.hp=1 if mode==:loss  # synthetic starting HP; native battle must exhaust it.
    need(p.moves.map(&:id)==[m] && p.hp>0,"Fixture de equipe inválida")
    [p]
  end

  def self.run(cfg,result)
    token,r36=decode_config(File.binread(cfg,241))
    home=[r36,18,9]; stance=[r36,35,9]; far=[r36,37,9]
    phase("R36_SUDOWOODO_NATIVE_NEAR_TREE")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
        !defined?(BlueRegions) && !defined?(BlueJohtoGoldenrod) && !$DEBUG,"Base regional divergente")
    %w[registry regions pilot].each { |f| load "Data/blue-johto-well-#{f}.rb" }
    load ORIGINAL
    load ADAPTER
    b=BlueJohtoGoldenrod
    original=b.method(:sudowoodo)
    need(File.realpath(original.source_location.first)==File.realpath(ORIGINAL) &&
         !b.respond_to?(:pbWildBattle,true) && !Object.private_method_defined?(:pbWildBattle),
         "Origem do callback ou API legada mudou")
    stock=WildBattle.method(:start_core)
    need(BlueJohtoR36SudowoodoNative.install!(b) && b.respond_to?(:pbWildBattle,true) &&
         !Object.private_method_defined?(:pbWildBattle) && WildBattle.method(:start_core)==stock,
         "Compatibilidade não está isolada ao receptor de Johto")
    b.singleton_class.prepend(StoryWitness)
    need(b.method(:sudowoodo).super_method==original,"Callback original contornado")
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Música opcional fora da revisão")
    BattleCreationHelperMethods.singleton_class.prepend(Picker)
    @active=true; @mode=nil; @results=[]; @messages=[]; @battles=[]
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && Dir.empty?(SaveData::SAVE_DIR) &&
         $map_factory.maps.compact.map(&:map_id)==[r36] && $game_map.events.size==2 &&
         ($player.autosave_steps||0)==0 && $player.party.empty? && !$bag.has?(ITEM) &&
         !open?(r36) && !$game_switches[96] && !$game_switches[97] && !Input.press?(Input::CTRL) &&
         $game_temp.battle_rules.empty?,"Perfil ou regras de teste não estão limpos")
    original_skip=$game_switches[97]
    original_rules=$game_temp.battle_rules.dup
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=b.progress
    badges=$player.badges.dup
    money=$player.money
    pen=$game_switches[Settings::NO_MONEY_LOSS] ? 0 : [money,8*RULES[:loss][1]].min
    spent=$stats.battle_money_lost
    need($player.badge_count==0,"Badges nativas inesperadas no ensaio de perda")
    distance=$stats.distance_walked
    blackouts=$stats.blacked_out_count
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    legs=[O.dry_walk(stance)]
    $game_player.update
    need(!$game_player.instance_variable_get(:@moved_this_frame),"Frame anterior pendente")
    touch(scene,stance,false) # No Plain or bottle: original guard is still in place.
    need(flags.empty? && @messages.empty?,"Pré-requisito original foi contornado")
    need(BlueRegions.award(state,"JOHTO","PLAIN") && b.plain_earned?,"Plain fixture inválida")
    mark(b::FLOWER_READY,b::FLOWER_READY_VALUE)
    need(b.flower_shop && $bag.quantity(ITEM)==1,"Recebimento original da garrafa falhou")
    File.unlink(b::FLOWER_READY)
    preflags=flags.dup
    bag=Marshal.dump($bag)
    touch(scene,stance,false)
    need(flags==preflags && @battles.empty? && @messages.size==1,"Marcador ausente deixou iniciar")
    mark(b::SUDOWOODO_READY,b::SUDOWOODO_READY_VALUE)
    pre=-> { [@battles.size,flags.key?(FLAG) ? 1 : 0,open?(r36) ? 1 : 0,pbGet(1)] }

    phase("R36_SUDOWOODO_NATIVE_NO_PARTY")
    need(BattleCreationHelperMethods.skip_battle?,"Partida vazia não é guardada pelo motor")
    touch(scene,stance,false)
    noparty=pre.call
    need(noparty==[0,0,0,0],"Partida vazia deu vitória falsa")

    phase("R36_SUDOWOODO_NATIVE_SKIP_OFF")
    $player.party.replace(party_for(:run))
    begin
      $game_switches[97]=true
      need(BattleCreationHelperMethods.skip_battle?,"Switch skip não produz condição nativa esperada")
      touch(scene,stance,false)
      skip=pre.call
      need(skip==[0,0,0,0],"Switch bypass deu vitória falsa")
    ensure
      $game_switches[97]=original_skip
    end
    need(!BattleCreationHelperMethods.skip_battle?,"Switch skip de QA não foi restaurado")

    phase("R36_SUDOWOODO_NATIVE_RUN")
    @mode=:run
    touch(scene,stance,false)
    fled=observe(0,3,1,0)
    need(flags==preflags && @messages.empty? && !open?(r36),"Fuga abriu estrada")

    phase("R36_SUDOWOODO_NATIVE_LOSS")
    @mode=:loss
    $player.party.replace(party_for(:loss))
    # QA-only no-blackout setting preserves the isolated map after a real KO.
    need($game_temp.battle_rules.empty?,"Batalha anterior vazou regras")
    setBattleRule("canlose")
    touch(scene,stance,false)
    lost=observe(1,2,1,1)
    need(flags==preflags && @messages.empty? && !open?(r36) && $game_temp.battle_rules.empty? &&
         $stats.blacked_out_count==blackouts && $player.money==money-pen &&
         $stats.battle_money_lost==spent+pen,"Derrota abriu estrada ou vazou regra/multa")

    phase("R36_SUDOWOODO_NATIVE_KO")
    @mode=:ko
    $player.party.replace(party_for(:ko))
    touch(scene,stance,true)
    won=observe(2,1,nil,nil)
    @mode=nil
    need(@battles.size==3 && flags==preflags.merge(FLAG=>true) &&
         @messages==["A passagem da Rota 36 foi liberada!"] && open?(r36),"KO não liberou exclusivamente via callback")
    flags_per_call=@results.map { |pair| pair[1] ? 1 : 0 }

    phase("R36_SUDOWOODO_NATIVE_SOUTH_LANE_WALK_AND_RETURN")
    tree,fence=$game_map.events.values_at(1,2)
    need(tree.through && tree.character_name.empty? && tree.tile_id==0 && tree.list.map(&:code)==[0] &&
         !fence.through && fence.tile_id==1019 && !$game_player.passable?(35,8,6),"Páginas/colisões divergem após o KO")
    legs << walk_open_lane(r36,6)
    need(O.position==far,"Marco a leste da árvore não alcançado")
    crossed=[*O.position,open?(r36) ? 1 : 0,flags[FLAG] ? 1 : 0]
    legs << walk_open_lane(r36,4)
    legs << O.dry_walk(home)
    audit=O.autosave_audit
    need(legs==[25,2,2,25] && [audit[:steps],audit[:walk],$stats.distance_walked-distance]==[54,54,54] &&
         audit[:thresholds].empty? && audit[:landings].empty? && audit[:bumps].empty? &&
         $game_switches[97]==original_skip && $game_temp.battle_rules==original_rules &&
         $player.badges==badges && $player.money==money-pen && $stats.battle_money_lost==spent+pen &&
         Marshal.dump($bag)==bag &&
         $bag.quantity(ITEM)==1 && O.position==home && open?(r36) && Dir.empty?(SaveData::SAVE_DIR) &&
         $game_system.save_count==audit[:save_count] && !$game_temp.player_transferring &&
         !Object.private_method_defined?(:pbWildBattle) && WildBattle.method(:start_core)==stock,"Efeito fora do recorte regional")
    data=[home,legs,noparty,skip,fled,lost,won,flags_per_call.drop(2),crossed,
          [*O.position,audit[:steps],audit[:walk],Dir.children(SaveData::SAVE_DIR).size,$bag.quantity(ITEM)]]
    File.binwrite(result,(["JOHTO_R36_SUDOWOODO_NATIVE_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    @active=false
    $game_switches[97]=original_skip unless original_skip.nil?
    if original_rules
      $game_temp.clear_battle_rules
      $game_temp.battle_rules.merge!(original_rules)
    end
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end

  def self.observe(i,decision,choices,moves)
    result,native,foe_hp,ally_hp,n,m=@battles.fetch(i)
    need(@battles.size==i+1 && [result,native,pbGet(1)]==[decision]*3 &&
         (foe_hp==0)==(decision==1) && (ally_hp==0)==(decision==2) &&
         (choices ? n==choices : (1..10).cover?(n)) &&
         (moves ? m==moves : m==n),"Decisão nativa divergiu: #{[result,native,foe_hp,ally_hp,n,m,pbGet(1)].inspect}")
    [result,native,foe_hp==0 ? 1 : 0,ally_hp==0 ? 1 : 0]
  end
end
