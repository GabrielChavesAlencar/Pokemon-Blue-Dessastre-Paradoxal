# Exact Silver variant 0 through the native graphical fight; no B1F or beasts.
module JohtoBurnedRivalNativeCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  ECR="Data/blue-johto-r36-r37-ecruteak.rb".freeze
  LF=10.chr.freeze
  TYPE=:BLUE_JOHTO_BURNED_TOWER_RIVAL
  WIN="burned_tower_rival_defeated".freeze
  COMMON=[[:GASTLY,20,[:LICK,:CONFUSERAY,:MEANLOOK,:CURSE]],
          [:MAGNEMITE,18,[:THUNDERWAVE,:THUNDERSHOCK,:SUPERSONIC,:SONICBOOM]],
          [:ZUBAT,20,[:ASTONISH,:SUPERSONIC,:BITE,:WINGATTACK]]].freeze
  TEAMS=[[:QUILAVA,22,[:FLAMEWHEEL,:SMOKESCREEN,:EMBER,:QUICKATTACK]],
         [:CROCONAW,22,[:SCARYFACE,:ICEFANG,:WATERGUN,:BITE]],
         [:BAYLEEF,22,[:SYNTHESIS,:REFLECT,:MAGICALLEAF,:POISONPOWDER]]].map { |x| COMMON+[x] }.freeze

  def self.need(ok,msg); O.require!(ok,"Burned Tower Silver QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end
  def self.active?; @active==true; end
  def self.armed?; @armed==true; end
  def self.results; @results; end
  def self.messages; @messages; end
  def self.battles; @battles; end

  module StoryWitness
    def tower_rival
      q=JohtoBurnedRivalNativeCheck
      answer=super
      q.results << [answer,progress[WIN]==true] if q.active?
      answer
    end
    def pbMessage(text,*args)
      q=JohtoBurnedRivalNativeCheck
      return super unless q.active?
      q.need(args.empty?,"Diálogo original virou menu")
      q.messages << text
      nil
    end
  end

  module Picker
    def create_battle_scene
      scene=super
      q=JohtoBurnedRivalNativeCheck
      return scene unless q.active?
      q.need(q.armed? && scene.is_a?(Battle::Scene) && scene.respond_to?(:pbUpdateSubstituteSprite,true) &&
             scene.respond_to?(:pbForceEndSpeech,true),"Não é cena gráfica nativa/DBK ou iniciou cedo")
      scene.extend(Controls)
      scene
    end
  end

  module Controls
    def pbStartBattle(battle)
      super
      q=JohtoBurnedRivalNativeCheck
      q.phase("BURNED_RIVAL_NATIVE_START")
      tr=Array(battle.opponent).first
      @qa_foes=battle.pbParty(1).compact
      @qa_inputs=0
      ally=battle.pbParty(0).compact
      q.need(tr && battle.singleBattle? && Array(battle.opponent).length==1 &&
             [tr.trainer_type,tr.name,tr.version]==[TYPE,"Rival",0] && tr.items.empty? &&
             @qa_foes.map { |p| [p.species,p.level,p.moves.map(&:id)] }==TEAMS[0] &&
             @qa_foes.all? { |p| p.hp==p.totalhp && !p.item_id } &&
             ally.map { |p| [p.species,p.level,p.ability_id,p.moves.map(&:id)] }==
              [[:HAXORUS,100,:MOLDBREAKER,[:DRAGONCLAW]]] && battle.decision==0 &&
             !BlueJohtoEcruteak.progress.key?(WIN),"Motor não iniciou exatamente Silver v0 sem vitória prévia")
    end
    def pbCommandMenu(*); 0; end
    def pbFightMenu(idx,*)
      q=JohtoBurnedRivalNativeCheck
      q.phase("BURNED_RIVAL_NATIVE_MOVES")
      move=@battle.battlers.fetch(idx).moves.index { |m| m && m.id==:DRAGONCLAW }
      q.need(idx==0 && @qa_inputs<10 && move && (yield move),"Motor não aceitou ataque real")
      @qa_inputs+=1
    end
    def pbDisplayPausedMessage(text,&animation)
      pbDisplayMessage(text,true,&animation)
    end
    def pbDisplayConfirmMessage(text,*)
      JohtoBurnedRivalNativeCheck.need(text.include?("Will you switch your Pokémon?"),"Confirmação inesperada")
      false
    end
    def pbEndBattle(result)
      q=JohtoBurnedRivalNativeCheck
      q.phase("BURNED_RIVAL_NATIVE_OUTCOME")
      q.need(!BlueJohtoEcruteak.progress.key?(WIN),"Roteiro escreveu vitória antes do motor")
      q.battles << [result,@battle.decision,*@qa_foes.map(&:hp),@qa_inputs]
      super
    end
  end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=240 && lines.length==4 && lines[0]=="JOHTO_BURNED_RIVAL_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(lines[2],2)
    need(ids.uniq.length==2 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora da fixture")
    [lines[1],ids]
  end

  def self.talk(scene,stance,rising)
    ev=$game_map.events.fetch(3)
    need(O.position==stance && [ev.x,ev.y]==[23,14] && ev.trigger==0 && !ev.through &&
         ev.character_name=="NPC_HGSS_Silver" && ev.list.map(&:code)==[355,0] &&
         ev.list.first.parameters==["BlueJohtoEcruteak.tower_rival"] && !ev.starting && !pbMapInterpreter.running?,
         "Ação não é ator Silver físico e original")
    count=@results.size
    @messages.clear
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"A não selecionou Silver")
    deadline=System.uptime+(rising ? 45 : 5)
    loop do
      Graphics.update
      Input.update
      scene.update
      break unless ev.starting || pbMapInterpreter.running?
      need(System.uptime<deadline && !$game_temp.player_transferring,"Interação não encerrou")
    end
    need(O.position==stance && @results.size==count+1 && !ev.starting && !pbMapInterpreter.running?,
         "Interação não chamou exatamente um callback")
  end

  def self.roster_fixture(flags)
    profiles=[:CHIKORITA,:CYNDAQUIL,:TOTODILE]
    result=profiles.map.with_index do |starter,i|
      flags["starter"]=starter.to_s
      ver=BlueJohtoPilot.rival_version
      tr=GameData::Trainer.get(TYPE,"Rival",ver)
      need(ver==i && [tr.trainer_type,tr.version]==[TYPE,i] && tr.items.empty? &&
           tr.pokemon.map { |p| p.values_at(:species,:level,:moves) }==TEAMS[i],"Compilou equipe ou versão errada")
      ver
    end
    flags.delete("starter")
    result
  end

  def self.run(cfg,result)
    token,(city,room)=decode_config(File.binread(cfg,241))
    home=[room,15,23]; stance=[room,23,15]
    phase("BURNED_RIVAL_PHYSICAL_STANCE")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !$DEBUG,"Spawn/roteiro fora da prova")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load ECR
    story=BlueJohtoEcruteak
    callback=story.method(:tower_rival)
    need(File.realpath(callback.source_location.first)==File.realpath(ECR),"Não é callback original")
    story.singleton_class.prepend(StoryWitness)
    need(story.method(:tower_rival).super_method==callback,"Testemunha não delegou ao original")
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Música opcional fora da revisão")
    BattleCreationHelperMethods.singleton_class.prepend(Picker)
    @active=true; @armed=false; @results=[]; @messages=[]; @battles=[]
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && Dir.empty?(SaveData::SAVE_DIR) &&
         $player.party.empty? && ($player.autosave_steps||0)==0 && !$game_switches[96] && !$game_switches[97] &&
         !Input.press?(Input::CTRL) && story.trainers_ready? &&
         $game_map.events.keys.sort==[1,2,3] && [$game_map.width,$game_map.height]==[27,28] &&
         $map_factory.maps.compact.map(&:map_id)==[room],"Fixture não isolada, incompleta ou bypass ativo")
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=story.progress
    need(flags.empty?,"Perfil iniciou com progresso")
    # Only earlier native V26 intro facts; no source guard or battle is seeded.
    flags.merge!("ecruteak_visited"=>true,"burned_tower_entered"=>true)
    versions=roster_fixture(flags)
    preflags=flags.dup
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches)
    badges=$player.badges.dup; cash=$player.money
    distance=$stats.distance_walked; wins=$stats.trainer_battles_won
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    legs=[O.dry_walk(stance)]
    $game_player.update
    need(!$game_player.instance_variable_get(:@moved_this_frame),"Passo antigo ainda presente")

    phase("BURNED_RIVAL_PLAIN_REQUIRED")
    flags["starter"]="CHIKORITA"
    talk(scene,stance,false)
    need(@results==[[false,false]] && @messages.empty? && @battles.empty? &&
         flags==preflags.merge("starter"=>"CHIKORITA"),"Sem Plain, houve luta ou estado incorreto")

    phase("BURNED_RIVAL_STARTER_REQUIRED")
    flags.delete("starter")
    need(BlueRegions.award(state,"JOHTO","PLAIN"),"Plain fixture não foi criada")
    talk(scene,stance,false)
    need(@results.last==[false,false] && @messages==["O combate do rival ainda nao esta instalado no piloto."] &&
         @battles.empty? && flags==preflags,"Sem inicial, a luta ainda iniciou")

    phase("BURNED_RIVAL_NATIVE_V0_BATTLE")
    flags["starter"]="CHIKORITA" # Native rival_version chooses the exact HGSS match.
    ally=Pokemon.new(:HAXORUS,100)
    ally.ability_index=6 # Decades: hidden slot 4 + 2
    ally.moves.clear
    ally.learn_move(:DRAGONCLAW)
    $player.party.replace([ally])
    need(BlueJohtoPilot.rival_version==0 && ally.ability_id==:MOLDBREAKER && ally.hp==ally.totalhp &&
         $player.able_pokemon_count==1 && !BattleCreationHelperMethods.skip_battle?,"Time sintético não pode lutar")
    @armed=true
    talk(scene,stance,true)
    @armed=false
    battle=@battles.fetch(0)
    expected=preflags.merge("starter"=>"CHIKORITA",WIN=>true)
    need(@battles.length==1 && battle[0,6]==[1,1,0,0,0,0] && (4..10).cover?(battle[6]) &&
         $stats.trainer_battles_won==wins+1 && pbGet(1)==1 && @results.last==[true,true] &&
         @messages==["Rival: essa torre guarda algo especial. Vou continuar treinando."] &&
         flags==expected,"Vitória real ou quatro KOs ausentes")

    phase("BURNED_RIVAL_NO_DUPLICATE")
    talk(scene,stance,false)
    need(@results==[[false,false],[false,false],[true,true],[false,true]] &&
         @battles.length==1 && @messages==["Rival: ainda vou superar voce."] && flags==expected &&
         !story.fog_earned? && !$game_player.passable?(23,14,8),"Repetiu/completou outra fase da torre")

    phase("BURNED_RIVAL_NATIVE_EXIT")
    ev=$game_map.events.fetch(1)
    need(ev.list.map(&:code)==[201,0] && ev.list.first.parameters==[0,city,25,33,2,0],"Retorno original mudou")
    out=O.cross(scene,{"source"=>room,"event"=>1,"threshold"=>[15,26],"destination"=>city,"arrival"=>[25,33]},dry:true)
    legs<<out["steps"]
    audit=O.autosave_audit
    need(O.position==[city,25,33] && $game_map.events.keys==[1] && $map_factory.maps.compact.map(&:map_id)==[city] &&
         legs==[16,19] && [audit[:steps],audit[:walk],$stats.distance_walked-distance,$player.autosave_steps]==[35]*4 &&
         [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]],"Saída, fábrica ou passos divergentes")
    need(flags==expected && !story.fog_earned? && Marshal.dump($game_switches)==switches && Marshal.dump($bag)==bag &&
         $player.badges==badges && $player.money>=cash && $stats.trainer_battles_won==wins+1 &&
         Dir.empty?(SaveData::SAVE_DIR) && $game_system.save_count==audit[:save_count],"Rival alterou prêmio ou outro estado")
    bits=@results.flatten.map { |x| x ? 1 : 0 }
    data=[home,legs,stance,versions,bits,battle,[*out["touched"],*out["arrived"]],
          [audit[:steps],audit[:walk],@battles.length,0,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_BURNED_RIVAL_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    @active=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
