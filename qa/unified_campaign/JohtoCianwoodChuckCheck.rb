# Native battle QA; input only.
load "Data/blue-johto-lighthouse-2f-v57-verified.rb"
module JohtoCianwoodChuckCheck
  Q=JohtoOlivineLighthouse2FCleanCheck
  O=Q::O
  LF=Q::LF
  TYPE=:BLUE_JOHTO_CHUCK
  NAME="Chuck".freeze
  SOURCE="Data/blue-johto-cianwood-chuck-qa.rb".freeze
  CALL="JohtoCianwoodChuckCheck.challenge".freeze
  WATER=[[13,8],[13,9]].freeze
  WFLAG="cianwood_chuck_waterfall_off".freeze
  WIN="cianwood_chuck_defeated".freeze
  TEAM=[[:PRIMEAPE,29,nil,[:LEER,:DOUBLETEAM,:FOCUSPUNCH,:ROCKSLIDE]],
        [:POLIWRATH,31,:SITRUSBERRY,[:HYPNOSIS,:SURF,:FOCUSPUNCH,:BODYSLAM]]].freeze
  ITEMS=[:HYPERPOTION,:HYPERPOTION].freeze
  MSG=["Chuck: encontre o Ginasio de Cianwood e interrompa a queda d'agua.",
       "Chuck: parabens! Voce conquistou a Storm Badge de Johto.",
       "Chuck: voce ja conquistou a Storm Badge!"].freeze
  def self.need(ok,msg); O.require!(ok,"Chuck nativo QA: #{msg}"); end
  def self.phase(msg); Q.phase(msg); end
  def self.armed?; @fighting==true; end
  def self.note_scene; @scenes+=1; end
  def self.messages; @messages; end
  def self.outcomes; @outcomes; end
  def self.before_win?
    !@story.storm_earned? && !@flags.key?(WIN) && @messages==MSG.take(1)
  end
  module StoryUI
    def pbMessage(msg,*args)
      q=JohtoCianwoodChuckCheck
      q.need(args.empty? && msg==q::MSG[q.messages.size],"Diálogo fora de ordem")
      q.messages<<msg
      nil
    end
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_CIANWOOD_CHUCK_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],2)
    need(ids.uniq.size==2 && ids.all? { |n| (800...1000).cover?(n) },"Mapas fora de QA")
    [ls[1],ids]
  end

  def self.map(id,inside,factory)
    m=$game_map
    name=inside ? "Cianwood Gym Waterfall Clean-Room QA" : "Cianwood Original Dock Regional QA"
    need([m.map_id,m.name,[m.width,m.height],m.events.keys.sort,m.metadata.outdoor_map]==
         [id,name,inside ? [25,21] : [42,66],inside ? [1,2,3] : [1],!inside] &&
         (!inside || m.tileset_id==26) && $map_factory.equal?(factory) &&
         factory.maps.compact.map(&:map_id)==[id] && !$game_temp.player_transferring &&
         !pbMapInterpreter.running?,"Mapa QA")
    O.on_foot!
  end

  def self.challenge
    interp=pbMapInterpreter
    need(@armed==2 && O.position==@stand && $game_player.direction==8 &&
         interp.running? && interp.instance_variable_get(:@event_id)==2,"A não nativo")
    idx=@decisions.size
    need((0..2).cover?(idx) && !BattleCreationHelperMethods.skip_battle?,"Macro/extra")
    out=@chuck.call
    expected=idx==1
    need(out==expected && @messages==MSG.take(idx+1),"Roteiro divergiu")
    @decisions<<(out ? 1 : 0)
  end

  def self.talk(scene,id,where,actor,combat=false)
    ev=$game_map.events.fetch(id)
    need(O.position==where && [ev.x,ev.y]==actor && !ev.starting && !pbMapInterpreter.running?,
         "Ação sem passo")
    $game_player.turn_generic(8)
    need($map_factory.getFacingTile(8,$game_player)==[where[0],*actor] &&
         $game_player.check_event_trigger_there([0]) && ev.starting,"A falhou")
    interp=pbMapInterpreter; interp.setup_starting_event
    need(interp.running? && interp.instance_variable_get(:@event_id)==id,"Evento errado")
    @armed=id
    deadline=System.uptime+(combat ? 60 : 5)
    while interp.running?
      interp.update
      need(System.uptime<deadline && !$game_temp.player_transferring,"Ação pendente")
      Graphics.update
    end
    scene.updateMaps; scene.updateSpritesets; Graphics.update
    need(O.position==where && !ev.starting,"Ação moveu")
  ensure
    @armed=nil
  end

  def self.run(cfg,out)
    token,(c,r)=decode(File.binread(cfg,221)); home=[r,13,18]; @stand=[r,13,11]
    phase("CIANWOOD_CHUCK_NATIVE_PRE_WINCH_DENIAL")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,"Início fora de QA")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load SOURCE
    @story=BlueJohtoOlivineCianwood
    @chuck=@story.method(:chuck)
    award=BlueRegions.method(:award)
    need(@chuck.owner==@story.singleton_class && @chuck.receiver.equal?(@story) &&
         @chuck.parameters.empty? && File.realpath(@chuck.source_location.first)==File.realpath(SOURCE) &&
         @story.const_get(:CHUCK_TRAINER,false)==TYPE,"Fonte divergente")
    @story.singleton_class.prepend(StoryUI)
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
      !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Música divergente")
    BattleCreationHelperMethods.singleton_class.prepend(Picker)
    @messages=[]; @outcomes=[]; @decisions=[]; @scenes=0; @fighting=false
    O.start_new
    factory=$map_factory; map(r,true,factory)
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
         ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) &&
         !$game_switches[96] && !$game_switches[97] && !Input.press?(Input::CTRL) && @story.trainers_ready?,
         "QA sem backend")
    type=GameData::TrainerType.get(TYPE)
    native=GameData::TrainerType.get(:JOHTOIAN_HGSS_CHUCK)
    need(type.base_money==native.base_money && type.base_money==30 && type.skill_level==native.skill_level &&
         type.skill_level==100 && type.gender==native.gender,"Alias divergente")
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    @flags=@story.progress; @flags["cianwood_visited"]=true
    need(BlueRegions.award(state,"JOHTO","FOG") && !@story.storm_earned?,"Sem Fog")
    expect=Marshal.load(Marshal.dump(state))
    expect["johto_pilot"].merge!({WFLAG=>true,WIN=>true})
    cash=$player.money; gains=$stats.battle_money_gained; wins=$stats.trainer_battles_won
    badge=$player.badges.dup; bag=Marshal.dump($bag); switches=Marshal.dump($game_switches)
    d=$stats.distance_walked; b=$stats.bump_count
    actor=$game_map.events.fetch(2)
    need([actor.x,actor.y,actor.character_name]==[13,10,"NPC_HGSS_Chuck"] &&
         actor.trigger==0 && !actor.through && actor.list.map(&:code)==[355,0] &&
         actor.list.first.parameters==[CALL],"Ator inválido")
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0); O.begin_autosave_audit(0)
    legs=[O.dry_walk(@stand)]
    waterfall=WATER.map { |p| $game_map.data[*p,2] }
    need(waterfall==[96,96] && !@flags.key?(WFLAG),"Guincho off")
    ally=Pokemon.new(:HAXORUS,100)
    ally.ability_index=6
    ally.moves.clear
    ally.learn_move(:DRAGONCLAW)
    $player.party.replace([ally])
    need(ally.ability_id==:MOLDBREAKER && ally.hp==ally.totalhp && $player.able_pokemon_count==1 &&
         !BattleCreationHelperMethods.skip_battle?,"Aliado inapto")
    talk(scene,2,@stand,[13,10])
    need(@decisions==[0] && @scenes==0 && @outcomes.empty? && @flags=={"cianwood_visited"=>true} &&
         $stats.trainer_battles_won==wins && $player.money==cash,"Abriu cedo")
    @flags[WFLAG]=true # V67.
    WATER.each { |x,y| $game_map.data[x,y,2]=0 }

    phase("CIANWOOD_CHUCK_NATIVE_BATTLE")
    @fighting=true
    talk(scene,2,@stand,[13,10],true)
    @fighting=false
    result=@outcomes.first
    earned=BlueRegions.local_achievements(state,"JOHTO")
    pay=$player.money-cash; earned_cash=$stats.battle_money_gained-gains
    native_win=$stats.trainer_battles_won-wins
    need(@decisions==[0,1] && @scenes==1 && @outcomes.size==1 && result.take(4)==[1,1,0,0] &&
         (2..8).cover?(result[4]) && native_win==1 && pbGet(1)==1 &&
         pay==930 && earned_cash==930 && @flags==expect.fetch("johto_pilot") &&
         @story.storm_earned? && earned==["FOG","STORM"],
         "Batalha/Storm/pay divergiu: #{@outcomes.inspect} #{pay}/#{earned_cash} #{earned.inspect}")
    after=Marshal.dump(state)
    phase("CIANWOOD_CHUCK_STORM_SINGLE_AWARD_AND_RETURN")
    talk(scene,2,@stand,[13,10])
    need(@decisions==[0,1,0] && @outcomes.size==1 && @scenes==1 && @messages==MSG &&
         $player.money-cash==930 && $stats.battle_money_gained-gains==930 &&
         $stats.trainer_battles_won-wins==1 && Marshal.dump(state)==after,"Duplicou")
    leave=Q.cross(scene,r,1,[13,19],c,[15,36],2); map(c,false,factory)
    legs<<leave["steps"]
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[7,8] && stats==[15,15,0,0,0] && O.position==[c,15,36] &&
      $player.autosave_steps==15 && $stats.distance_walked-d==15 && $stats.bump_count==b && audit[:landings].empty? &&
      Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches && $player.badges==badge &&
      $game_system.save_count==audit[:save_count] && BlueRegions.method(:award)==award &&
      Marshal.dump(state)==after && !defined?(BlueJohtoJasmine),"Alterou estado")
    bits=[@flags[WFLAG],@flags[WIN],@flags["cianwood_fly_rewarded"],@flags["olivine_gym_entered"],
          @flags["olivine_jasmine_defeated"]].map { |v| v==true ? 1 : 0 }
    data=[home,legs,[*@stand,8,13,10],@decisions,result,[@scenes,pay,earned_cash,native_win,pbGet(1),@messages.size],
          leave["touched"]+leave["arrived"],stats,bits]
    File.binwrite(out,(["JOHTO_CIANWOOD_CHUCK_RESULT_V1",token]+data.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    @armed=nil; @fighting=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
  module Picker
    def create_battle_scene
      scene=super
      q=JohtoCianwoodChuckCheck
      q.note_scene
      q.need(q.armed? && scene.is_a?(Battle::Scene) && scene.respond_to?(:pbUpdateSubstituteSprite,true) &&
             scene.respond_to?(:pbForceEndSpeech,true),"Cena não nativa")
      scene.extend(Controls)
      scene
    end
  end

  module Controls
    def pbStartBattle(battle)
      super
      q=JohtoCianwoodChuckCheck
      tr=Array(battle.opponent).first
      @qa_foes=battle.pbParty(1).compact
      @qa_inputs=0
      ally=battle.pbParty(0).compact
      q.need(tr && battle.singleBattle? && Array(battle.opponent).length==1 &&
        [tr.trainer_type,tr.name,tr.version]==[TYPE,NAME,0] && tr.items==ITEMS &&
        @qa_foes.map { |p| [p.species,p.level,p.item_id,p.moves.map(&:id)] }==TEAM &&
        @qa_foes.all? { |p| p.hp==p.totalhp } &&
        ally.map { |p| [p.species,p.level,p.ability_id,p.moves.map(&:id)] }==[[:HAXORUS,100,:MOLDBREAKER,[:DRAGONCLAW]]] &&
        battle.decision==0 && q.before_win?,
        "Equipe não coincide")
    end
    def pbCommandMenu(*); 0; end
    def pbFightMenu(idx,*)
      q=JohtoCianwoodChuckCheck
      q.phase("CIANWOOD_CHUCK_NATIVE_MOVES")
      i=@battle.battlers.fetch(idx).moves.index { |m| m && m.id==:DRAGONCLAW }
      q.need(idx==0 && @qa_inputs<8 && i && (yield i),"Ataque recusado")
      @qa_inputs+=1
    end
    def pbDisplayPausedMessage(text,&animation)
      pbDisplayMessage(text,true,&animation)
    end
    def pbDisplayConfirmMessage(text,*)
      JohtoCianwoodChuckCheck.need(text.include?("Will you switch your Pokémon?"),"Prompt extra")
      false
    end
    def pbEndBattle(result)
      q=JohtoCianwoodChuckCheck
      q.phase("CIANWOOD_CHUCK_NATIVE_OUTCOME")
      q.need(q.before_win?,"Storm antecipada")
      q.outcomes << [result,@battle.decision,*@qa_foes.map(&:hp),@qa_inputs]
      super
    end
  end
end
