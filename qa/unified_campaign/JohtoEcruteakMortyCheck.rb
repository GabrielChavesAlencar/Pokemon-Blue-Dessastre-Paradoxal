# Scoped native Morty stage. Do not use this isolated fixture in production.
load "Data/blue-johto-ecruteak-previous-martha.rb"
module JohtoEcruteakMortyCheck
  O=JohtoOpeningNativeCheck
  H=JohtoEcruteakBurnedVestibuleCheck
  TYPE=:BLUE_JOHTO_MORTY
  NAME="Morty".freeze
  ECR="Data/blue-johto-r36-r37-ecruteak.rb".freeze
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  LF=10.chr.freeze
  CALL="JohtoEcruteakMortyCheck.challenge".freeze
  WIN="ecruteak_morty_defeated".freeze
  AWARD_MSG="Morty: parabens! Aqui esta a Fog Badge de Johto.".freeze
  REPEAT_MSG="Morty: voce ja conquistou a Fog Badge!".freeze
  TEAM=[[:GASTLY,21,nil,[:LICK,:SPITE,:MEANLOOK,:CURSE]],
        [:HAUNTER,21,nil,[:HYPNOSIS,:DREAMEATER,:CURSE,:NIGHTMARE]],
        [:GENGAR,25,:SITRUSBERRY,[:HYPNOSIS,:SHADOWBALL,:MEANLOOK,:SUCKERPUNCH]],
        [:HAUNTER,23,nil,[:CURSE,:MEANLOOK,:SUCKERPUNCH,:NIGHTSHADE]]].freeze
  ITEMS=[:HYPERPOTION,:HYPERPOTION].freeze

  def self.need(ok,msg); O.require!(ok,"Morty QA: #{msg}"); end
  def self.phase(msg); File.binwrite(PHASE,msg); end
  def self.armed?; @armed==true; end
  def self.note_scene; @scenes+=1; end
  def self.outcomes; @outcomes; end
  def self.results; @results; end
  def self.messages; @messages; end

  def self.switches
    (4..7).select { |id| $game_self_switches[[@room,id,"A"]] }
  end

  def self.challenge
    @visits+=1
    return false unless O.position==[@room,10,9] && switches==(4..7).to_a
    return false if $player.able_pokemon_count==0 || BattleCreationHelperMethods.skip_battle?
    BlueJohtoEcruteak.morty
  end

  module StoryWitness
    def morty
      observed=super
      JohtoEcruteakMortyCheck.results << [observed,fog_earned?,progress[WIN]==true]
      observed
    end
    def pbMessage(text,*args)
      q=JohtoEcruteakMortyCheck
      q.need(args.empty? && [AWARD_MSG,REPEAT_MSG].include?(text),"Diálogo não é o roteiro Fog")
      q.messages << text
      nil
    end
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(raw.bytesize<=240 && ls.size==4 && ls[0]=="JOHTO_ECR_MORTY_CONFIG_V1" &&
         ls[3]=="" && ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],3)
    need(ids.uniq.size==3 && ids.all? { |i| (800...1000).cover?(i) },"IDs fora da fixture")
    [ls[1],ids]
  end

  def self.confirm(scene,ev,stance,combat)
    need(O.position==stance && !ev.starting && !pbMapInterpreter.running?,"Interpretador ocupado")
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"A não iniciou Morty")
    n=@visits
    deadline=System.uptime+(combat ? 60 : 5)
    loop do
      Graphics.update
      Input.update
      scene.update
      break unless ev.starting || pbMapInterpreter.running?
      need(System.uptime<deadline && !$game_temp.player_transferring,"Interação não encerrou")
    end
    need(@visits==n+1 && O.position==stance && !$game_temp.player_transferring,"Não acionou exatamente o evento")
  end

  def self.run(cfg,result)
    token,(city,_tower,room)=decode(File.binread(cfg,241))
    home=[room,11,20]; stance=[room,10,9]; foyer=[room,16,50]; street=[city,25,56]
    phase("ECRUTEAK_MORTY_NATIVE_APPROACH")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !$DEBUG,"Spawn fora da revisão")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load ECR
    story=BlueJohtoEcruteak
    original=story.method(:morty)
    real_award=BlueRegions.method(:award)
    need(File.realpath(original.source_location.first)==File.realpath(ECR),"Roteiro não é o original")
    story.singleton_class.prepend(StoryWitness)
    need(story.method(:morty).super_method==original,"Testemunha substituiu o roteiro")
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Música fora da revisão")
    BattleCreationHelperMethods.singleton_class.prepend(Picker)
    @room=room; @visits=0; @outcomes=[]; @scenes=0; @messages=[]; @results=[]; @armed=false
    priors=[JohtoEcruteakMediumCheck,JohtoEcruteakGraceCheck,JohtoEcruteakEdithCheck,JohtoEcruteakMarthaCheck]
    priors.each { |m| m.instance_variable_set(:@room,room); m.instance_variable_set(:@calls,0) }
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
         ($player.autosave_steps||0)==0 && !$game_switches[96] && !$game_switches[97] &&
         !Input.press?(Input::CTRL) && Dir.empty?(SaveData::SAVE_DIR) && story.trainers_ready? &&
         !File.exist?(story::SURF_REWARD_FILE) && $game_map.events.keys.sort==(1..8).to_a &&
         [$game_map.width,$game_map.height]==[22,55] && $map_factory.maps.compact.map(&:map_id)==[room] &&
         $game_self_switches.instance_variable_get(:@data)=={},"Fixture não está isolada ou sem bypass")
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=story.progress
    need(flags.empty? && BlueRegions.award(state,"JOHTO","PLAIN"),"Contexto regional incompatível")
    flags.merge!("ecruteak_visited"=>true,"burned_tower_entered"=>true,"burned_tower_rival_defeated"=>true,
                 "burned_tower_beasts_awakened"=>true)
    base=flags.dup
    badge=$player.badges.dup
    awards=BlueRegions.local_achievements(state,"JOHTO").dup
    need(awards==["PLAIN"] && !story.fog_earned?,"Fog já presente")
    bag=Marshal.dump($bag); global=Marshal.dump($game_switches)
    cash=$player.money; distance=$stats.distance_walked; wins=$stats.trainer_battles_won
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    legs=[O.dry_walk(stance)]
    $game_player.update
    need(!$game_player.instance_variable_get(:@moved_this_frame) &&
         [2,6,8].none? { |d| $game_player.passable?(10,9,d) },"Recorte abriu outra ala")
    e=$game_map.events.fetch(8)
    need([e.x,e.y,e.trigger]==[10,8,0] && !e.through && e.character_name=="NPC_HGSS_Morty" &&
         e.list.map(&:code)==[355,0] && e.list[0].parameters==[CALL],"Ator ou chamada de Morty diverge")
    gfx=AnimatedBitmap.new("Graphics/Characters/NPC_HGSS_Morty")
    need([gfx.width,gfx.height]==[256,256],"Arte Morty não carregou")
    gfx.dispose
    candles=(4..7).map { |id| $game_map.events.fetch(id) }
    need(candles.zip(priors).all? { |ev,m| ev.character_name=="NPC_HGSS_Medium_Candles" &&
         ev.list.first.parameters==[12,m::CALL] },"Candidato alterou velas anteriores")
    ally=Pokemon.new(:HAXORUS,100)
    ally.ability_index=6
    ally.moves.clear
    ally.learn_move(:DRAGONCLAW)
    $player.party.replace([ally])
    need(ally.ability_id==:MOLDBREAKER && ally.hp==ally.totalhp && $player.able_pokemon_count==1 &&
         !BattleCreationHelperMethods.skip_battle?,"Time sintético não pode lutar")
    denied=[]
    [0,3].each do |n|
      phase(n==0 ? "ECRUTEAK_MORTY_REFUSES_WITHOUT_CANDLES" : "ECRUTEAK_MORTY_REFUSES_WITH_THREE_CANDLES")
      (4..(3+n)).each { |id| $game_self_switches[[room,id,"A"]]=true } # V32–34 exact receipts.
      $game_map.refresh
      confirm(scene,e,stance,false)
      need(switches.size==n && @results.empty? && @messages.empty? && @scenes==0 &&
           $stats.trainer_battles_won==wins && flags==base && !story.fog_earned?,
           "Acessou roteiro, batalha ou insígnia antes das quatro velas")
      denied<<[*O.position,n,@scenes,(@results.empty? ? 0 : 1)]
    end

    phase("ECRUTEAK_MORTY_NATIVE_BATTLE")
    $game_self_switches[[room,7,"A"]]=true # Exact V35 Martha result.
    $game_map.refresh
    need(switches==(4..7).to_a && candles.all? { |ev| ev.character_name=="NPC_HGSS_Medium" &&
         ev.list.map(&:code)==[0] },"As quatro velas anteriores não estão preservadas")
    @armed=true
    confirm(scene,e,stance,true)
    @armed=false
    actual_awards=BlueRegions.local_achievements(state,"JOHTO")
    stats_delta=$stats.trainer_battles_won-wins
    native_var=pbGet(1)
    expected_flags=flags==base.merge(WIN=>true)
    fog=story.fog_earned?
    diag="engine=#{@outcomes.inspect} scenes=#{@scenes} returned=#{@results.inspect} " \
         "messages=#{@messages.inspect} wins_delta=#{stats_delta.inspect} var1=#{native_var.inspect} " \
         "flags_exact=#{expected_flags} fog=#{fog.inspect} region=#{actual_awards.inspect}"
    need(@outcomes.size==1 && @scenes==1,"Esperado um combate nativo: #{diag}")
    b=@outcomes.fetch(0)
    need(b.take(6)==[1,1,0,0,0,0] && (4..9).cover?(b[6]),"Decisão, HP ou ataques divergiram: #{diag}")
    need(@results==[[true,true,true]] && @messages==[AWARD_MSG],"Roteiro Morty não entregou a única mensagem Fog: #{diag}")
    need(stats_delta==1 && native_var==1,"Estatística ou variável de vitória nativa divergiu: #{diag}")
    need(expected_flags && fog && actual_awards==awards+["FOG"],"Prêmio/registro regional divergiu: #{diag}")
    success=[*O.position,switches.size,@scenes,1]

    phase("ECRUTEAK_MORTY_FOG_ONCE_AND_RETURN")
    confirm(scene,e,stance,false)
    need(@visits==4 && @results==[[true,true,true],[false,true,true]] && @messages==[AWARD_MSG,REPEAT_MSG] &&
         @scenes==1 && @outcomes.size==1 && BlueRegions.local_achievements(state,"JOHTO")==awards+["FOG"] &&
         priors.all? { |m| m.instance_variable_get(:@calls)==0 },"Repetiu batalha ou duplicou Fog")
    repetition=[*O.position,@results.size,@outcomes.size,1]
    legs<<O.dry_walk(foyer)
    legs<<H.step_check(2,[room,16,51])
    H.interpret_without_transfer($game_map.events.fetch(2))
    out=O.cross(scene,{"source"=>room,"event"=>1,"threshold"=>[16,53],"destination"=>city,"arrival"=>[25,56]},dry:true)
    legs<<out["steps"]
    audit=O.autosave_audit
    need(O.position==street && legs==[16,49,1,2] &&
         [audit[:steps],audit[:walk],$stats.distance_walked-distance,$player.autosave_steps]==[68]*4 &&
         [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]],"Retorno ou passos divergiram")
    need(flags==base.merge(WIN=>true) && $player.badges==badge && $player.money>=cash &&
         Marshal.dump($bag)==bag && Marshal.dump($game_switches)==global &&
         $game_self_switches.instance_variable_get(:@data)==(4..7).to_h { |i| [[room,i,"A"],true] } &&
         BlueRegions.method(:award)==real_award && Dir.empty?(SaveData::SAVE_DIR) &&
         $game_system.save_count==audit[:save_count],"Mudou badge global, item, estado ou save")
    data=[home,legs,*denied,b,success,repetition,[*out["touched"],*out["arrived"]],
          [audit[:steps],audit[:walk],@outcomes.length,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_ECR_MORTY_RESULT_V1",token]+data.map { |p| p.join(",") }).join(LF)+LF)
  ensure
    @armed=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
load "Data/blue-johto-ecruteak-morty-battle-input.rb"
